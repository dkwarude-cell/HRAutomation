"""Sentence embeddings for matching candidates to roles.

Uses all-MiniLM-L6-v2 (384 dimensions) through fastembed (ONNX Runtime). It produces
the same vectors as the sentence-transformers version (cosine 1.0) without PyTorch,
so the server needs a fraction of the memory and the image is much smaller.
The model is downloaded at image build time into FASTEMBED_CACHE_PATH.
"""
import os

import numpy as np

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class EmbeddingService:
    _model = None

    @classmethod
    def get_model(cls):
        if cls._model is None:
            from fastembed import TextEmbedding
            cls._model = TextEmbedding(MODEL_NAME, cache_dir=os.environ.get("FASTEMBED_CACHE_PATH") or None)
        return cls._model

    @staticmethod
    def _normalise(vectors) -> list[list[float]]:
        out = []
        for v in vectors:
            v = np.asarray(v, dtype=np.float32)
            n = float(np.linalg.norm(v)) or 1.0
            out.append((v / n).tolist())
        return out

    @classmethod
    def encode(cls, text: str) -> list[float]:
        return cls._normalise(cls.get_model().embed([text or ""]))[0]

    @classmethod
    def encode_batch(cls, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return cls._normalise(cls.get_model().embed([t or "" for t in texts], batch_size=32))


embedding_service = EmbeddingService()
