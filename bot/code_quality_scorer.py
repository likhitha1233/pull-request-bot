"""
Free AI/ML code quality analysis using local Hugging Face models
"""

import torch
import numpy as np
from transformers import AutoTokenizer, AutoModel
import logging
from typing import List, Dict, Any, Optional
import re
import ast
from collections import defaultdict

logger = logging.getLogger(__name__)


class FreeAIQualityScorer:
    """Free AI-powered code quality scorer using local models"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if FreeAIQualityScorer._initialized:
            return
        
        FreeAIQualityScorer._initialized = True
        self.model = None
        self.tokenizer = None
        self._model_loaded = False
        # Don't load model immediately - lazy loading
    
    def _load_model(self):
        """Load free local model (lazy loading)"""
        if self._model_loaded:
            return
        
        try:
            # Use a small, free model that works well for code
            model_name = "distilbert-base-uncased"  # Free, small, effective
            logger.info(f"Loading free model: {model_name}")
            
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModel.from_pretrained(model_name)
            self.model.eval()
            
            self._model_loaded = True
            logger.info("✅ Free AI model loaded successfully")
        except Exception as e:
            logger.warning(f"Failed to load AI model, falling back to rule-based: {e}")
            self.model = None
            self.tokenizer = None
            self._model_loaded = False  # Explicitly set to False
    
    def is_loaded(self) -> bool:
        """Check if AI model is loaded"""
        return self._model_loaded and self.model is not None
    
    def score(self, code_diff: str) -> float:
        """Score code quality using free AI models"""
        try:
            if not isinstance(code_diff, str):
                return 0.0
            
            if len(code_diff.strip()) == 0:
                return 0.0
            
            if len(code_diff) > 100000:
                return 0.0
            
            # Try AI scoring first - load model only when needed
            self._load_model()  # Lazy loading
            if self.model and self.tokenizer:
                ai_score = self._ai_score(code_diff)
                if ai_score > 0:
                    return ai_score
            
            # Fallback to rule-based scoring
            return self._rule_based_score(code_diff)
            
        except Exception as e:
            logger.error(f"Error scoring code quality: {e}")
            return 50.0
    
    def _ai_score(self, code_diff: str) -> float:
        """Score using AI model embeddings"""
        try:
            # Extract code blocks from diff
            code_blocks = self._extract_code_from_diff(code_diff)
            if not code_blocks:
                return 50.0
            
            scores = []
            for block in code_blocks[:5]:  # Limit to 5 blocks for performance
                score = self._score_code_block(block)
                scores.append(score)
            
            return np.mean(scores) if scores else 50.0
            
        except Exception as e:
            logger.debug(f"AI scoring failed: {e}")
            return 0.0
    
    def _score_code_block(self, code: str) -> float:
        """Score a single code block with AI"""
        try:
            # Tokenize and get embeddings
            inputs = self.tokenizer(
                code[:512],  # Limit to 512 tokens
                return_tensors="pt",
                truncation=True,
                padding=True
            )
            
            with torch.no_grad():
                outputs = self.model(**inputs)
                
            # Use CLS token embedding
            cls_embedding = outputs.last_hidden_state[:, 0, :]
                
            # Calculate quality score based on embedding characteristics
            embedding_norm = torch.norm(cls_embedding).item()
                
            # Normalize to 0-100 scale
            score = min(100.0, max(0.0, embedding_norm * 10))
                
            return score
            
        except Exception as e:
            logger.debug(f"Block scoring failed: {e}")
            return 50.0
    
    def _extract_code_from_diff(self, diff_text: str) -> List[str]:
        """Extract actual code from git diff"""
        code_blocks = []
        lines = diff_text.split('\n')
        current_block = []
        in_code = False
        
        for line in lines:
            if line.startswith('@@'):
                if current_block:
                    code_blocks.append('\n'.join(current_block))
                    current_block = []
                in_code = True
                continue
            elif line.startswith(('---', '+++')):
                continue
            elif line.startswith((' ', '+', '-')):
                if in_code:
                    clean_line = line[1:] if line.startswith(('+', '-')) else line[1:]
                    current_block.append(clean_line)
            else:
                if current_block:
                    code_blocks.append('\n'.join(current_block))
                    current_block = []
                in_code = False
        
        if current_block:
            code_blocks.append('\n'.join(current_block))
        
        return [block for block in code_blocks if block.strip()]
    
    def _rule_based_score(self, code_diff: str) -> float:
        """Fallback rule-based scoring"""
        score = 50.0  # Base score
        
        try:
            # Extract code blocks
            code_blocks = self._extract_code_from_diff(code_diff)
            
            for block in code_blocks:
                block_score = self._analyze_code_block(block)
                score = (score + block_score) / 2
            
            return max(0.0, min(100.0, score))
            
        except Exception as e:
            logger.debug(f"Rule-based scoring failed: {e}")
            return 50.0
    
    def _analyze_code_block(self, code: str) -> float:
        """Analyze code block with rules"""
        score = 50.0
        
        try:
            # Parse as Python if possible
            try:
                tree = ast.parse(code)
                score += self._analyze_ast(tree)
            except SyntaxError:
                score -= 10
            
            # Text-based analysis
            score += self._analyze_code_structure(code)
            score += self._analyze_code_patterns(code)
            
        except Exception as e:
            logger.debug(f"Block analysis failed: {e}")
            score = 40.0
        
        return max(0.0, min(100.0, score))
    
    def _analyze_ast(self, tree: ast.AST) -> float:
        """Analyze AST for quality indicators"""
        score = 0.0
        
        node_counts = defaultdict(int)
        for node in ast.walk(tree):
            node_counts[type(node).__name__] += 1
        
        # Good indicators
        if node_counts.get('FunctionDef', 0) > 0:
            score += 5
        if node_counts.get('ClassDef', 0) > 0:
            score += 5
        
        # Bad indicators
        if node_counts.get('Try', 0) > 3:
            score -= 5
        if node_counts.get('Global', 0) > 2:
            score -= 10
        
        return score
    
    def _analyze_code_structure(self, code: str) -> float:
        """Analyze code structure"""
        score = 0.0
        lines = code.split('\n')
        
        # Line length analysis
        long_lines = sum(1 for line in lines if len(line) > 100)
        if long_lines == 0:
            score += 10
        elif long_lines <= 2:
            score += 5
        else:
            score -= min(10, long_lines - 2)
        
        return score
    
    def _analyze_code_patterns(self, code: str) -> float:
        """Analyze code patterns"""
        score = 0.0
        
        # Good patterns
        good_patterns = [
            (r'def \w+\([^)]*\):', 5),
            (r'class \w+\s*:', 5),
            (r'""".*"""', 3),
            (r'#.*', 2),
            (r'import \w+', 2),
        ]
        
        # Bad patterns
        bad_patterns = [
            (r'print\(', -3),
            (r'eval\(', -10),
            (r'except:', -5),
            (r'global \w+', -3),
        ]
        
        for pattern, points in good_patterns:
            matches = len(re.findall(pattern, code, re.MULTILINE))
            score += min(points, matches * points)
        
        for pattern, points in bad_patterns:
            matches = len(re.findall(pattern, code, re.MULTILINE))
            score += max(points, matches * points)
        
        return score
    
    @classmethod
    def is_loaded(cls) -> bool:
        """Check if the scorer is ready"""
        return cls._initialized
    
    @classmethod
    def cleanup(cls):
        """Cleanup resources"""
        if cls._instance:
            if hasattr(cls._instance, 'model') and cls._instance.model:
                del cls._instance.model
            if hasattr(cls._instance, 'tokenizer') and cls._instance.tokenizer:
                del cls._instance.tokenizer
            cls._instance = None
            cls._initialized = False
            logger.info("🧹 Free AI Quality Scorer cleaned up")


# Alias for backward compatibility
CodeQualityScorer = FreeAIQualityScorer
