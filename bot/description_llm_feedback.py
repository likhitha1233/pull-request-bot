"""
Free AI embeddings using sentence-transformers (local models)
"""

import torch
import numpy as np
from sentence_transformers import SentenceTransformer
import logging
from typing import List, Dict, Any, Optional
import re

logger = logging.getLogger(__name__)


class FreeEmbeddings:
    """Free sentence embeddings using local models"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if FreeEmbeddings._initialized:
            return
        
        FreeEmbeddings._initialized = True
        self.model = None
        self._model_loaded = False
        # Don't load model immediately - lazy loading
    
    def _load_model(self):
        """Load free sentence transformer model (lazy loading)"""
        if self._model_loaded:
            return
        
        try:
            # Use a free, efficient model
            model_name = "all-MiniLM-L6-v2"  # Free, fast, good quality
            logger.info(f"Loading free embeddings model: {model_name}")
            
            self.model = SentenceTransformer(model_name)
            self._model_loaded = True
            
            logger.info("✅ Free embeddings model loaded successfully")
        except Exception as e:
            logger.warning(f"Failed to load embeddings model: {e}")
            self.model = None
            self._model_loaded = False  # Explicitly set to False
    
    def is_loaded(self) -> bool:
        """Check if model is loaded"""
        return self._model_loaded and self.model is not None
    
    def encode(self, texts: List[str]) -> np.ndarray:
        """Encode texts to embeddings"""
        try:
            # Load model only when needed
            self._load_model()  # Lazy loading
            if not self.model:
                return self._fallback_encode(texts)
            
            # Limit batch size for performance
            batch_size = 8
            all_embeddings = []
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                embeddings = self.model.encode(
                    batch,
                    convert_to_tensor=True,
                    show_progress_bar=False
                )
                all_embeddings.append(embeddings.cpu().numpy())
            
            return np.vstack(all_embeddings) if all_embeddings else np.array([])
            
        except Exception as e:
            logger.error(f"Error encoding texts: {e}")
            return self._fallback_encode(texts)
    
    def _fallback_encode(self, texts: List[str]) -> np.ndarray:
        """Fallback encoding using simple methods"""
        try:
            # Simple TF-IDF like encoding
            from sklearn.feature_extraction.text import TfidfVectorizer
            vectorizer = TfidfVectorizer(max_features=100, stop_words='english')
            embeddings = vectorizer.fit_transform(texts).toarray()
            
            return embeddings
            
        except Exception as e:
            logger.debug(f"Fallback encoding failed: {e}")
            # Return random embeddings as last resort
            return np.random.rand(len(texts), 50)
    
    def similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two texts"""
        try:
            embeddings = self.encode([text1, text2])
            if embeddings.shape[0] < 2:
                return 0.0
            
            # Cosine similarity
            emb1, emb2 = embeddings[0], embeddings[1]
            similarity = np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))
            
            return float(similarity)
            
        except Exception as e:
            logger.error(f"Error calculating similarity: {e}")
            return 0.0
    
    @classmethod
    def is_loaded(cls) -> bool:
        """Check if the embeddings model is ready"""
        return cls._initialized and cls._instance and cls._instance.model is not None
    
    @classmethod
    def cleanup(cls):
        """Cleanup resources"""
        if cls._instance:
            if hasattr(cls._instance, 'model') and cls._instance.model:
                del cls._instance.model
            cls._instance = None
            cls._initialized = False
            logger.info("🧹 Free Embeddings cleaned up")


class FreeAILLMFeedback:
    """Free AI-powered LLM feedback using local models"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if FreeAILLMFeedback._initialized:
            return
        
        FreeAILLMFeedback._initialized = True
        self.embeddings = FreeEmbeddings()
        logger.info("✅ Free AI LLM Feedback initialized")
    
    def generate_feedback(self, description: str) -> str:
        """Generate feedback using AI analysis"""
        try:
            if not isinstance(description, str):
                return "⚠️ Invalid description format"
            
            if len(description) < 20:
                return "⚠️ Description too short to provide meaningful feedback"
            
            if len(description) > 1000:
                description = description[:1000]
            
            # AI-powered analysis
            feedback = self._ai_analyze_description(description)
            
            return feedback
            
        except Exception as e:
            logger.error(f"Error generating feedback: {e}")
            return "❌ Error analyzing description"
    
    def _ai_analyze_description(self, description: str) -> str:
        """Analyze description using AI techniques"""
        feedback_parts = []
        
        # Length analysis
        length_score = self._analyze_length(description)
        feedback_parts.append(length_score)
        
        # Technical content analysis
        tech_score = self._analyze_technical_content(description)
        feedback_parts.append(tech_score)
        
        # Action analysis
        action_score = self._analyze_action_content(description)
        feedback_parts.append(action_score)
        
        # Clarity analysis using embeddings
        if self.embeddings.is_loaded():
            clarity_score = self._analyze_clarity(description)
            feedback_parts.append(clarity_score)
        
        # Overall assessment
        overall = self._overall_assessment(description, feedback_parts)
        feedback_parts.append(overall)
        
        return "🧠 **AI Feedback:** " + " | ".join(feedback_parts)
    
    def _analyze_length(self, description: str) -> str:
        """Analyze description length"""
        length = len(description)
        
        if length < 50:
            return "📝 Consider adding more detail"
        elif length > 500:
            return "📝 Good detailed description"
        else:
            return "✅ Appropriate length"
    
    def _analyze_technical_content(self, description: str) -> str:
        """Analyze technical content"""
        tech_terms = [
            'api', 'function', 'method', 'class', 'database', 'system', 'feature',
            'bug', 'error', 'fix', 'update', 'implement', 'code', 'test', 'deploy',
            'module', 'component', 'service', 'interface', 'algorithm', 'logic'
        ]
        
        tech_count = sum(1 for term in tech_terms if term in description.lower())
        
        if tech_count >= 3:
            return "✅ Rich technical context"
        elif tech_count >= 1:
            return "💡 Add more technical details"
        else:
            return "📋 Include technical terms"
    
    def _analyze_action_content(self, description: str) -> str:
        """Analyze action content"""
        action_words = [
            'fix', 'add', 'update', 'remove', 'create', 'implement', 'modify',
            'improve', 'optimize', 'refactor', 'test', 'validate', 'deploy',
            'integrate', 'migrate', 'upgrade', 'enhance', 'extend'
        ]
        
        action_count = sum(1 for word in action_words if word in description.lower())
        
        if action_count >= 2:
            return "✅ Clear action items"
        elif action_count >= 1:
            return "💡 Specify more actions"
        else:
            return "📋 Add action words"
    
    def _analyze_clarity(self, description: str) -> str:
        """Analyze clarity using embeddings"""
        try:
            # Compare with good examples
            good_examples = [
                "This PR fixes the authentication bug by updating the token validation logic",
                "Add new user registration feature with email verification",
                "Refactor the payment processing module to handle edge cases"
            ]
            
            similarities = []
            for example in good_examples:
                similarity = self.embeddings.similarity(description, example)
                similarities.append(similarity)
            
            avg_similarity = np.mean(similarities)
            
            if avg_similarity > 0.7:
                return "✅ Very clear description"
            elif avg_similarity > 0.5:
                return "👍 Clear description"
            elif avg_similarity > 0.3:
                return "💡 Could be clearer"
            else:
                return "📋 Needs improvement"
                
        except Exception as e:
            logger.debug(f"Clarity analysis failed: {e}")
            return "📋 Standard clarity"
    
    def _overall_assessment(self, description: str, feedback_parts: List[str]) -> str:
        """Provide overall assessment"""
        # Count positive indicators
        positive_count = sum(1 for part in feedback_parts if '✅' in part or '👍' in part)
        
        if positive_count >= 3:
            return "🎉 Excellent description!"
        elif positive_count >= 2:
            return "👍 Good description"
        elif positive_count >= 1:
            return "📋 Acceptable description"
        else:
            return "⚠️ Needs improvement"
    
    @classmethod
    def is_loaded(cls) -> bool:
        """Check if the feedback generator is ready"""
        return cls._initialized
    
    @classmethod
    def cleanup(cls):
        """Cleanup resources"""
        if cls._instance:
            if hasattr(cls._instance, 'embeddings'):
                cls._instance.embeddings.cleanup()
            cls._instance = None
            cls._initialized = False
            logger.info("🧹 Free AI LLM Feedback cleaned up")


# Global instance
_llm_feedback_instance = None

def get_llm_feedback_generator() -> FreeAILLMFeedback:
    """Get the singleton LLM feedback generator instance"""
    global _llm_feedback_instance
    if _llm_feedback_instance is None:
        _llm_feedback_instance = FreeAILLMFeedback()
    return _llm_feedback_instance

def get_smart_description_feedback(description: str) -> str:
    """Convenience function to get description feedback"""
    generator = get_llm_feedback_generator()
    return generator.generate_feedback(description)


# Alias for backward compatibility
LLMFeedbackGenerator = FreeAILLMFeedback


