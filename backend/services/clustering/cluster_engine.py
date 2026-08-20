"""
Narrative Divergence Clustering Engine (Deterministic, Zero-LLM).

Given an anchor article, retrieves semantically related coverage of the same event,
clusters them using HDBSCAN into distinct editorial viewpoints/lenses, and extracts:
  - Distinguishing named entities and focal topics (spaCy NER)
  - Editorial stance and sentiment polarity (GDELT tone)
  - Media publishers representing that viewpoint
  - Original source articles with headlines, excerpts, and links
  - Mathematical divergence relative to the anchor story

Spec metric: Narrative Entropy H > 2.5 (pillar diversity).
"""
from __future__ import annotations

from collections import Counter
import logging
from dataclasses import dataclass

import numpy as np

from backend.config import get_settings
from backend.core.clients import get_qdrant

logger = logging.getLogger(__name__)


@dataclass
class PerspectiveArticle:
    id: str
    title: str
    source: str
    url: str
    published_at: str | None
    avg_tone: float | None
    excerpt: str


@dataclass
class NarrativePillar:
    cluster_id: int
    stance_label: str
    avg_tone: float | None
    tone_label: str
    top_entities: list[str]
    publishers: list[str]
    article_count: int
    divergence_score: float  # Distance from anchor article + tone delta
    articles: list[PerspectiveArticle]
    representative_urls: list[str]  # Backward-compatible list of URLs
    summary: str  # Backward-compatible summary string


@dataclass
class ClusterResult:
    article_id: str
    topic_query: str
    pillar_count: int
    noise_article_count: int
    pillars: list[NarrativePillar]


def _as_float(value: object) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalize_rows(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vectors / norms


def _payload_entities(payload: dict) -> list[str]:
    raw_entities = payload.get("entities")
    if not isinstance(raw_entities, list):
        return []

    entities: list[str] = []
    for entity in raw_entities:
        text = str(entity).strip()
        if text and len(text) >= 2:
            entities.append(text)
    return entities


def _classify_tone(avg_tone: float | None) -> tuple[str, str]:
    """Return (tone_label, default_stance_label) from GDELT tone value."""
    if avg_tone is None:
        return "Neutral / Analytical", "Factual Perspective"
    if avg_tone <= -3.0:
        return "Critical / Alarmed", "Critical & Reform Stance"
    if avg_tone >= 3.0:
        return "Favorable / Supportive", "Supportive & Growth Stance"
    return "Neutral / Analytical", "Analytical & Factual Stance"


async def get_narrative_clusters(article_id: str) -> ClusterResult:
    """
    Main entry point: returns narrative perspectives for a given anchor article.

    Steps:
      1. Fetch anchor article embedding vector and metadata from Qdrant.
      2. Retrieve top-N semantically related articles covering the event across all categories.
      3. Run HDBSCAN on L2-normalized embeddings to isolate natural editorial groupings.
      4. For each cluster, extract distinguishing entities, tone, publishers, and real articles.
      5. Compute divergence score relative to the anchor article.
    """
    settings = get_settings()
    qdrant = get_qdrant()

    # ── 1. Fetch target anchor article ─────────────────────────────────────────
    results = qdrant.retrieve(
        collection_name=settings.qdrant_collection,
        ids=[article_id],
        with_payload=True,
        with_vectors=True,
    )
    if not results:
        raise ValueError(f"Article {article_id} not found in Qdrant.")

    target = results[0]
    target_vector = np.array(target.vector, dtype="float32")
    target_norm = float(np.linalg.norm(target_vector)) or 1.0
    normalized_target = target_vector / target_norm

    target_payload = target.payload or {}
    topic_query = str(target_payload.get("title", ""))
    target_tone = _as_float(target_payload.get("avg_tone")) or 0.0

    # ── 2. Retrieve event coverage (Cross-category semantic neighborhood) ───────
    hits = qdrant.query_points(
        collection_name=settings.qdrant_collection,
        query=target_vector.tolist(),
        limit=settings.background_article_limit,
        with_payload=True,
        with_vectors=True,
    ).points

    valid_hits = [hit for hit in hits if hit.vector is not None]

    if len(valid_hits) < 3:
        return ClusterResult(
            article_id=article_id,
            topic_query=topic_query,
            pillar_count=0,
            noise_article_count=len(valid_hits),
            pillars=[],
        )

    # ── 3. HDBSCAN clustering on normalized embeddings ─────────────────────────
    try:
        import hdbscan  # type: ignore[import-untyped]
    except ImportError:
        raise RuntimeError("Install hdbscan: pip install hdbscan")

    hit_vectors = np.array([h.vector for h in valid_hits], dtype="float32")
    hit_payloads = [h.payload or {} for h in valid_hits]
    hit_ids = [str(h.id) for h in valid_hits]

    normalized_hits = _normalize_rows(hit_vectors)
    clusterer = hdbscan.HDBSCAN(
        min_cluster_size=3,
        metric="euclidean",
        cluster_selection_method="eom",
    )
    labels: np.ndarray = clusterer.fit_predict(normalized_hits)

    unique_labels = sorted(set(labels) - {-1})
    noise_count = int(np.sum(labels == -1))
    logger.info(
        "HDBSCAN: %d clusters, %d noise articles for anchor article %s",
        len(unique_labels), noise_count, article_id,
    )

    # ── 4. Build deterministic perspective pillars ─────────────────────────────
    pillars: list[NarrativePillar] = []

    for cluster_id in unique_labels:
        mask = labels == cluster_id
        cluster_vectors = hit_vectors[mask]
        cluster_payloads = [hit_payloads[i] for i, m in enumerate(mask) if m]
        cluster_hit_ids = [hit_ids[i] for i, m in enumerate(mask) if m]

        # 4a. Centroid & Semantic Divergence from Anchor
        normalized_cluster_vecs = _normalize_rows(cluster_vectors)
        centroid = normalized_cluster_vecs.mean(axis=0)
        centroid_norm = float(np.linalg.norm(centroid)) or 1.0
        centroid = centroid / centroid_norm

        # Cosine distance from this cluster's centroid to anchor article
        anchor_cosine_dist = max(0.0, 1.0 - float(np.dot(centroid, normalized_target)))

        # 4b. Tone Analysis & Stance
        tone_values = [
            tone for tone in (_as_float(p.get("avg_tone")) for p in cluster_payloads)
            if tone is not None
        ]
        mean_tone = float(np.mean(tone_values)) if tone_values else None
        tone_delta_norm = 0.0
        if mean_tone is not None:
            tone_delta_norm = min(1.0, abs(mean_tone - target_tone) / 15.0)

        # Composite divergence: 80% semantic shift from anchor + 20% emotional tone delta
        divergence_score = round(max(0.0, min(1.0, (anchor_cosine_dist * 0.8) + (tone_delta_norm * 0.2))), 4)
        tone_label, default_stance = _classify_tone(mean_tone)

        # 4c. Distinguishing Named Entities
        entity_counter: Counter[str] = Counter()
        for payload in cluster_payloads:
            entity_counter.update(_payload_entities(payload))
        top_entities = [entity for entity, _ in entity_counter.most_common(6)]

        # Refine stance label with top entities if available
        if top_entities:
            stance_label = f"{', '.join(top_entities[:2])} · {default_stance}"
        else:
            stance_label = default_stance

        # 4d. Media Publishers in this perspective
        publishers: list[str] = []
        for p in cluster_payloads:
            pub = str(p.get("source_name") or p.get("source") or "").strip()
            if pub and pub not in publishers:
                publishers.append(pub)
        top_publishers = publishers[:6]

        # 4e. Rank and curate original articles in this cluster
        distances_to_centroid = 1.0 - np.clip(normalized_cluster_vecs @ centroid, -1.0, 1.0)
        ranked_indices = np.argsort(distances_to_centroid)

        articles_in_cluster: list[PerspectiveArticle] = []
        rep_urls: list[str] = []

        for idx in ranked_indices[:5]:
            p = cluster_payloads[idx]
            art_url = str(p.get("url") or p.get("source") or "").strip()
            art_title = str(p.get("title") or "Untitled Coverage").strip()
            art_source = str(p.get("source_name") or p.get("source") or "Independent Source").strip()
            raw_content = str(p.get("content") or "")
            art_excerpt = raw_content[:260].strip() + ("..." if len(raw_content) > 260 else "")

            if art_url and art_url not in rep_urls:
                rep_urls.append(art_url)

            articles_in_cluster.append(PerspectiveArticle(
                id=cluster_hit_ids[idx],
                title=art_title,
                source=art_source,
                url=art_url,
                published_at=p.get("timestamp"),
                avg_tone=_as_float(p.get("avg_tone")),
                excerpt=art_excerpt,
            ))

        # Backward-compatible summary line
        pub_summary = ", ".join(top_publishers[:3]) if top_publishers else "Multiple outlets"
        ent_summary = ", ".join(top_entities[:3]) if top_entities else "Core event topics"
        summary_text = f"Perspective emphasized by {pub_summary}. Key focus: {ent_summary}."

        pillars.append(NarrativePillar(
            cluster_id=int(cluster_id),
            stance_label=stance_label,
            avg_tone=round(mean_tone, 2) if mean_tone is not None else None,
            tone_label=tone_label,
            top_entities=top_entities,
            publishers=top_publishers,
            article_count=int(mask.sum()),
            divergence_score=divergence_score,
            articles=articles_in_cluster,
            representative_urls=rep_urls[:3],
            summary=summary_text,
        ))

    return ClusterResult(
        article_id=article_id,
        topic_query=topic_query,
        pillar_count=len(pillars),
        noise_article_count=noise_count,
        pillars=pillars,
    )
