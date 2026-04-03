"""
Free AI text summarization using local Hugging Face models
"""

import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM, pipeline
import logging
from typing import List, Dict, Any
import re
from collections import Counter

logger = logging.getLogger(__name__)


class FreeAITextSummarizer:
    """Free AI-powered text summarizer using local models"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if FreeAITextSummarizer._initialized:
            return
        
        FreeAITextSummarizer._initialized = True
        self.summarizer = None
        self._model_loaded = False
        # Don't load model immediately - lazy loading
    
    def _load_model(self):
        """Load free local summarization model (lazy loading)"""
        if self._model_loaded:
            return
        
        try:
            # Use a free, small model that works for text generation
            model_name = "facebook/bart-large-cnn"  # Free, good for summarization
            logger.info(f"Loading free summarization model: {model_name}")
            
            # Try to load as text2text model instead
            from transformers import AutoModelForSeq2SeqLM
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
            self.model.eval()
            
            self._model_loaded = True
            logger.info("✅ Free AI summarizer loaded successfully")
        except Exception as e:
            logger.warning(f"Failed to load AI summarizer, falling back to rule-based: {e}")
            self.summarizer = None
            self.model = None
            self.tokenizer = None
            self._model_loaded = False  # Explicitly set to False
    
    def is_loaded(self) -> bool:
        """Check if AI model is loaded"""
        return self._model_loaded and self.model is not None
    
    def summarize(self, text: str, max_length: int = 100, min_length: int = 20) -> str:
        """Summarize text using free AI models"""
        try:
            if not isinstance(text, str):
                return "❌ Invalid input for summarization"
            
            if len(text.strip()) < min_length:
                return text.strip()
            
            # Limit input size for performance
            if len(text) > 1024:
                text = text[:1024] + "..."
            
            # Try AI summarization first - load model only when needed
            self._load_model()  # Lazy loading
            if self.model and self.tokenizer:
                ai_summary = self._ai_summarize(text, max_length, min_length)
                if ai_summary and len(ai_summary) > 10:
                    return ai_summary
            
            # Fallback to rule-based summarization
            return self._rule_based_summarize(text, max_length)
            
        except Exception as e:
            logger.error(f"Error summarizing text: {e}")
            return text[:max_length]
    
    def _ai_summarize(self, text: str, max_length: int, min_length: int) -> str:
        """Summarize using AI model"""
        try:
            # Prepare input
            inputs = self.tokenizer(
                text,
                max_length=1024,
                truncation=True,
                return_tensors="pt"
            )
            
            # Generate summary
            with torch.no_grad():
                outputs = self.model.generate(
                    inputs["input_ids"],
                    max_length=max_length,
                    min_length=min_length,
                    do_sample=False,
                    num_beams=2,
                    early_stopping=True
                )
            
            # Decode result
            summary = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            return summary
            
        except Exception as e:
            logger.debug(f"AI summarization failed: {e}")
            return ""
    
    def _rule_based_summarize(self, text: str, max_length: int) -> str:
        """Fallback rule-based summarization"""
        try:
            # Clean text
            cleaned_text = re.sub(r'\s+', ' ', text)
            
            # Extract sentences
            sentences = re.split(r'[.!?]+', cleaned_text)
            sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
            
            if not sentences:
                return text[:max_length]
            
            # Score sentences
            sentence_scores = self._score_sentences(sentences)
            
            # Select best sentences
            selected = self._select_sentences(sentences, sentence_scores, max_length)
            
            summary = '. '.join(selected)
            
            # Ensure length constraint
            if len(summary) > max_length:
                summary = summary[:max_length].rsplit(' ', 1)[0] + '...'
            
            return summary
            
        except Exception as e:
            logger.debug(f"Rule-based summarization failed: {e}")
            return text[:max_length]
    
    def _score_sentences(self, sentences: List[str]) -> Dict[int, float]:
        """Score sentences based on importance"""
        scores = {}
        
        # Calculate word frequencies
        all_words = []
        for sentence in sentences:
            words = self._extract_words(sentence.lower())
            all_words.extend(words)
        
        word_freq = Counter(all_words)
        total_words = len(all_words)
        
        # Score each sentence
        for i, sentence in enumerate(sentences):
            words = self._extract_words(sentence.lower())
            
            # Position score
            position_score = 1.0 / (i + 1)
            
            # Length score
            length = len(words)
            if 5 <= length <= 20:
                length_score = 1.0
            elif length < 5:
                length_score = 0.5
            else:
                length_score = max(0.3, 1.0 - (length - 20) * 0.05)
            
            # Word frequency score
            word_score = 0.0
            for word in words:
                if word in word_freq:
                    word_score += word_freq[word] / total_words
            
            # Keyword bonus
            keyword_bonus = self._get_keyword_bonus(words)
            
            # Combined score
            final_score = (
                position_score * 0.3 +
                length_score * 0.2 +
                word_score * 0.3 +
                keyword_bonus * 0.2
            )
            
            scores[i] = final_score
        
        return scores
    
    def _extract_words(self, text: str) -> List[str]:
        """Extract words from text"""
        words = re.findall(r'\b\w+\b', text.lower())
        
        # Filter stop words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
            'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this',
            'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they'
        }
        
        return [word for word in words if word not in stop_words and len(word) > 2]
    
    def _get_keyword_bonus(self, words: List[str]) -> float:
        """Get bonus for important keywords"""
        technical_keywords = {
            'fix', 'bug', 'error', 'issue', 'problem', 'solution', 'implement',
            'add', 'update', 'remove', 'delete', 'create', 'modify', 'change',
            'improve', 'optimize', 'refactor', 'test', 'validate', 'check',
            'function', 'method', 'class', 'variable', 'parameter', 'return',
            'import', 'export', 'api', 'database', 'user', 'system', 'feature'
        }
        
        action_keywords = {
            'fixes', 'adds', 'removes', 'updates', 'implements', 'creates',
            'modifies', 'improves', 'optimizes', 'refactors', 'tests', 'validates'
        }
        
        keyword_count = sum(1 for word in words if word in technical_keywords or word in action_keywords)
        
        return min(1.0, keyword_count / len(words) * 5)
    
    def _select_sentences(self, sentences: List[str], scores: Dict[int, float], max_length: int) -> List[str]:
        """Select best sentences for summary"""
        if not sentences:
            return []
        
        # Sort by score
        sorted_sentences = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        
        # Select until max length
        selected = []
        current_length = 0
        
        for idx, score in sorted_sentences:
            if current_length + len(sentences[idx]) <= max_length:
                selected.append(sentences[idx])
                current_length += len(sentences[idx])
            else:
                break
        
        # Return in original order
        selected_indices = [idx for idx, _ in sorted_sentences if sentences[idx] in selected]
        selected_indices.sort()
        
        return [sentences[idx] for idx in selected_indices]
    
    @classmethod
    def is_loaded(cls) -> bool:
        """Check if the summarizer is ready"""
        return cls._initialized
    
    @classmethod
    def cleanup(cls):
        """Cleanup resources"""
        if cls._instance:
            if hasattr(cls._instance, 'summarizer') and cls._instance.summarizer:
                del cls._instance.summarizer
            cls._instance = None
            cls._initialized = False
            logger.info("🧹 Free AI Summarizer cleaned up")


# Alias for backward compatibility
DiffSummarizer = FreeAITextSummarizer

# Global instance
_summarizer_instance = None

def get_summarizer() -> FreeAITextSummarizer:
    """Get the singleton summarizer instance"""
    global _summarizer_instance
    if _summarizer_instance is None:
        _summarizer_instance = FreeAITextSummarizer()
    return _summarizer_instance

def summarize_diff(diff_text: str) -> str:
    """Convenience function to summarize diff text"""
    summarizer = get_summarizer()
    return summarizer.summarize(diff_text)
