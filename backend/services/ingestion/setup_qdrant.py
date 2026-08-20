from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PayloadSchemaType, VectorParams

from backend.config import get_settings


def setup_qdrant():
    settings = get_settings()
    print(f"Connecting to Qdrant at {settings.qdrant_url}...")
    qdrant = QdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key or None,
    )
    collection_name = settings.qdrant_collection

    # 1. Create or Verify Collection exists
    try:
        qdrant.get_collection(collection_name=collection_name)
        print(f"Collection '{collection_name}' already exists (running from continuous stream).")
        print("Continuing to index application...")
    except Exception:
        print(f"Creating collection '{collection_name}' with size 384 and COSINE distance...")
        qdrant.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE),
        )

    # 2. Add Payload Indexes
    print("\nApplying Payload Indexes live (without stopping ingestion)...")

    # 2a. entities -> fast exact-match lookup on Named Entities
    qdrant.create_payload_index(
        collection_name=collection_name,
        field_name="entities",
        field_schema=PayloadSchemaType.KEYWORD,
    )
    print(" ✅ Indexed: 'entities' (Type: KEYWORD)")

    # 2b. source -> fast filtering by publisher / URL
    qdrant.create_payload_index(
        collection_name=collection_name,
        field_name="source",
        field_schema=PayloadSchemaType.KEYWORD,
    )
    print(" ✅ Indexed: 'source' (Type: KEYWORD)")

    # 2c. timestamp -> allows temporal searches
    qdrant.create_payload_index(
        collection_name=collection_name,
        field_name="timestamp",
        field_schema=PayloadSchemaType.DATETIME,
    )
    print(" ✅ Indexed: 'timestamp' (Type: DATETIME)")

    # 2d. category -> allows category-filtered searches & clustering
    qdrant.create_payload_index(
        collection_name=collection_name,
        field_name="category",
        field_schema=PayloadSchemaType.KEYWORD,
    )
    print(" ✅ Indexed: 'category' (Type: KEYWORD)")

    print("\nQdrant Collection & Index setup complete! ✨")


if __name__ == "__main__":
    setup_qdrant()