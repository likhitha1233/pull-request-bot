import nltk
import logging
from textblob import TextBlob

# Configure logging
logger = logging.getLogger(__name__)

def ensure_nltk_data():
    """Ensure required NLTK data is available with proper error handling"""
    required_data = ["tokenizers/punkt", "corpora/stopwords"]
    
    for data_path in required_data:
        try:
            nltk.data.find(data_path)
            logger.debug(f"NLTK data found: {data_path}")
        except LookupError:
            try:
                logger.info(f"Downloading NLTK data: {data_path}")
                data_name = data_path.split('/')[-1]
                nltk.download(data_name, quiet=True, raise_on_error=True)
                logger.info(f"Successfully downloaded NLTK data: {data_path}")
            except Exception as e:
                logger.error(f"Failed to download NLTK data {data_path}: {e}")
                # Continue without NLTK data - will use fallback
                return False
    return True

# Initialize NLTK data on module import
_nltk_available = ensure_nltk_data()

def analyze_text_quality(text):
    """
    Analyze text quality using NLTK and TextBlob with fallback mechanisms
    
    Args:
        text (str): Text to analyze
        
    Returns:
        str: Analysis feedback
    """
    if not text or not text.strip():
        return "⚠️ No content to analyze."
    
    # Fallback analysis if NLTK/TextBlob unavailable
    if not _nltk_available:
        return _fallback_analysis(text)
    
    try:
        blob = TextBlob(text)
        polarity = blob.sentiment.polarity
        subjectivity = blob.sentiment.subjectivity
        word_count = len(blob.words)
        
        feedback = []
        
        if word_count < 5:
            feedback.append("🟠 Very short. Please provide more context.")
        else:
            if subjectivity > 0.6:
                feedback.append("🟡 The text is too subjective. Consider being more factual.")
            else:
                feedback.append("✅ Tone is objective.")
            
            if polarity < -0.2:
                feedback.append("🟥 The tone seems negative.")
            elif polarity > 0.5:
                feedback.append("🟢 The tone is very positive.")
            else:
                feedback.append("🟡 The tone is neutral.")
        
        return "\n".join(feedback)
        
    except Exception as e:
        logger.warning(f"TextBlob analysis failed, using fallback: {e}")
        return _fallback_analysis(text)

def _fallback_analysis(text):
    """Fallback analysis when NLTK/TextBlob is unavailable"""
    try:
        word_count = len(text.split())
        char_count = len(text)
        
        feedback = []
        
        if word_count < 5:
            feedback.append("🟠 Very short. Please provide more context.")
        elif word_count < 10:
            feedback.append("🟡 Short description. Consider adding more details.")
        else:
            feedback.append("✅ Good length.")
        
        if char_count < 50:
            feedback.append("🟡 Brief description. Could be more detailed.")
        elif char_count > 500:
            feedback.append("🟡 Very long description. Consider being more concise.")
        else:
            feedback.append("✅ Appropriate length.")
        
        # Basic keyword analysis
        text_lower = text.lower()
        technical_keywords = ["fix", "bug", "feature", "update", "add", "remove", "improve", "implement"]
        found_keywords = [kw for kw in technical_keywords if kw in text_lower]
        
        if found_keywords:
            feedback.append(f"✅ Contains technical keywords: {', '.join(found_keywords[:3])}")
        else:
            feedback.append("🟡 Consider adding technical context about changes.")
        
        return "\n".join(feedback)
        
    except Exception as e:
        logger.error(f"Fallback analysis failed: {e}")
        return "⚠️ Unable to analyze text quality due to technical issues."
