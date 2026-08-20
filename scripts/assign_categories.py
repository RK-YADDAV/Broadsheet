import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.append(str(ROOT))

from backend.config import get_settings
from backend.core.clients import get_encoder, get_qdrant
from backend.core.db.postgres import Article, AsyncSessionLocal
from sentence_transformers import util
from sqlalchemy import select

CATEGORY_DEFS = {
    "Technology": "Technology Software AI Startups Gadgets Computing Engineering Internet",
    "Finance": "Finance Markets Economy Stocks Banking Crypto Business Investment",
    "Science": "Science Physics Biology Space Astronomy Research Chemistry",
    "Politics": "Politics Government Elections Policies Diplomacy Congress Law",
    "Health": "Health Medicine Wellness Healthcare Disease Fitness Diet",
    "Policy": "Policy Regulation Law Governance Legislation Public Affairs Rules",
}


async def main():
    encoder = get_encoder()
    qdrant = get_qdrant()
    settings = get_settings()

    cats = list(CATEGORY_DEFS.keys())
    cat_texts = list(CATEGORY_DEFS.values())

    print("Embedding categories...")
    cat_emb = encoder.encode(cat_texts, convert_to_tensor=True)

    print("Connecting to Postgres...")
    async with AsyncSessionLocal() as session:
        query = select(Article)
        result = await session.execute(query)
        articles = result.scalars().all()

        print(f"Found {len(articles)} articles. Assigning categories...")
        updated_count = 0
        qdrant_updates = []

        batch_size = 32
        for i in range(0, len(articles), batch_size):
            batch = articles[i:i + batch_size]

            texts = []
            for a in batch:
                title = a.title or ""
                content = (a.content or "")[:500]
                texts.append(f"{title}. {content}")

            art_emb = encoder.encode(texts, convert_to_tensor=True)
            sims = util.cos_sim(art_emb, cat_emb)

            for j, a in enumerate(batch):
                best_idx = sims[j].argmax().item()
                best_cat = cats[best_idx]

                if a.category != best_cat:
                    a.category = best_cat
                    updated_count += 1
                    qdrant_updates.append((a.id, best_cat))

        if updated_count > 0:
            print(f"Updating {updated_count} articles in DB...")
            await session.commit()
            print("Successfully updated database.")

            # Synchronize with Qdrant payloads
            print("Syncing updated categories to Qdrant...")
            for art_id, cat in qdrant_updates:
                try:
                    qdrant.set_payload(
                        collection_name=settings.qdrant_collection,
                        payload={"category": cat},
                        points=[art_id],
                    )
                except Exception as exc:
                    print(f"Warning: Failed to update Qdrant payload for {art_id}: {exc}")
            print("Successfully updated Qdrant.")
        else:
            print("No articles to update.")

if __name__ == "__main__":
    asyncio.run(main())
