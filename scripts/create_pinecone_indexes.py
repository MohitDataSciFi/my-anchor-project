"""
Create Pinecone Indexes for Anchor
Run once: python scripts/create_pinecone_indexes.py
"""

import httpx
import os
import sys

# Load env
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))
from core.config import get_settings

settings = get_settings()

INDEXES = [
    {
        "name": "anchor-notes",
        "dimension": 768,  # Gemini text-embedding-004 output dimension
        "metric": "cosine",
    },
]


def create_indexes():
    keys = settings.get_keys("pinecone")
    if not keys:
        print("❌ No Pinecone API keys configured in .env")
        return

    api_key = keys[0]
    headers = {"Api-Key": api_key, "Content-Type": "application/json"}

    # List existing indexes
    resp = httpx.get("https://api.pinecone.io/indexes", headers=headers)
    resp.raise_for_status()
    existing = [idx["name"] for idx in resp.json().get("indexes", [])]

    for idx in INDEXES:
        if idx["name"] in existing:
            print(f"✅ Index '{idx['name']}' already exists")
            continue

        print(f"Creating index '{idx['name']}'...")
        resp = httpx.post(
            "https://api.pinecone.io/indexes",
            headers=headers,
            json={
                "name": idx["name"],
                "dimension": idx["dimension"],
                "metric": idx["metric"],
                "spec": {
                    "serverless": {
                        "cloud": "aws",
                        "region": settings.PINECONE_ENV,
                    }
                },
            },
        )
        if resp.status_code == 201:
            print(f"✅ Created index '{idx['name']}'")
        elif resp.status_code == 409:
            print(f"✅ Index '{idx['name']}' already exists")
        else:
            print(f"❌ Failed to create '{idx['name']}': {resp.status_code} — {resp.text}")


if __name__ == "__main__":
    create_indexes()
