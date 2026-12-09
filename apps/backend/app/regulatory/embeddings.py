"""Embedding provider with OpenAI support and deterministic local vector fallback."""

from __future__ import annotations

import hashlib
import math
import re

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger("biznavigator.regulatory.embeddings")
_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")


def deterministic_hash_embedding(text: str, *, dimensions: int = 1536) -> list[float]:
    """Build an L2-normalized deterministic bag-of-tokens + trigram vector in fixed dimensions."""
    vec = [0.0] * dimensions
    normalized = (text or "").lower().strip()
    if not normalized:
        vec[0] = 1.0
        return vec

    tokens = _TOKEN_RE.findall(normalized)
    features: list[str] = list(tokens)
    for tok in tokens:
        if len(tok) >= 3:
            for i in range(len(tok) - 2):
                features.append(f"3g:{tok[i : i + 3]}")
    for i in range(len(tokens) - 1):
        features.append(f"2w:{tokens[i]}_{tokens[i + 1]}")

    if not features:
        features = [normalized]

    for feat in features:
        digest = hashlib.sha256(feat.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % dimensions
        sign = 1.0 if (digest[4] % 2 == 0) else -1.0
        weight = 2.0 if feat.startswith("2w:") else (1.5 if not feat.startswith("3g:") else 0.75)
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        vec[0] = 1.0
        return vec
    return [v / norm for v in vec]


async def generate_embeddings_batch(
    texts: list[str],
    *,
    settings: Settings | None = None,
    dimensions: int = 1536,
) -> list[list[float]]:
    """Generate semantic embeddings via OpenAI when configured, else deterministic fallback."""
    if not texts:
        return []
    if settings is not None:
        api_key = settings.OPENAI_API_KEY.get_secret_value().strip()
        if api_key and not settings.is_testing:
            try:
                from langchain_openai import OpenAIEmbeddings

                embedder = OpenAIEmbeddings(
                    model=settings.EMBEDDING_MODEL,
                    openai_api_key=settings.OPENAI_API_KEY,
                    openai_api_base=settings.OPENAI_BASE_URL,
                    dimensions=dimensions,
                )
                vectors = await embedder.aembed_documents(texts)
                if len(vectors) == len(texts):
                    return vectors
            except Exception as exc:
                # Fall back to deterministic local embeddings when remote provider fails
                logger.warning("embedding_provider_fallback", error=type(exc).__name__)

    return [deterministic_hash_embedding(t, dimensions=dimensions) for t in texts]


async def generate_embedding(
    text: str,
    *,
    settings: Settings | None = None,
    dimensions: int = 1536,
) -> list[float]:
    """Generate a single vector embedding aligned cleanly with `RegulatoryDocumentChunk`."""
    batch = await generate_embeddings_batch([text], settings=settings, dimensions=dimensions)
    return batch[0]
