"""
ai_engine_bert.py
-----------------
BERT-based semantic similarity using sentence-transformers.
The model is loaded lazily (first call) to avoid crashing at startup
if the model files are not yet cached.
"""

import logging

logger = logging.getLogger(__name__)

# Lazy-loaded singleton
_model = None


def _get_model():
    """Load the SentenceTransformer model once, return None on failure."""
    global _model
    if _model is not None:
        return _model

    try:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer("all-MiniLM-L6-v2")
        logger.info("BERT model loaded successfully.")
    except Exception as e:
        logger.warning(f"BERT model could not be loaded: {e}. BERT similarity will return 0.0.")
        _model = None  # stays None — fallback to 0.0

    return _model


def compute_bert_similarity(text1: str, text2: str) -> float:
    """
    Compute semantic similarity between two texts using BERT embeddings.
    Returns a value between 0 and 1.
    Falls back to 0.0 if the model is unavailable.
    """
    if not text1 or not text2:
        return 0.0

    model = _get_model()
    if model is None:
        return 0.0

    try:
        from sklearn.metrics.pairwise import cosine_similarity
        embeddings = model.encode([text1, text2])
        similarity = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
        return float(similarity)
    except Exception as e:
        logger.warning(f"BERT similarity computation failed: {e}")
        return 0.0
