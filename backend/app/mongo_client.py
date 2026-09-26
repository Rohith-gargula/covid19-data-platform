"""
Task 3: supplementary semi-structured data (user comments / annotations on
data points) stored in MongoDB. See docs/mongo_schema.md for the schema.

Falls back to an in-memory list when MONGO_URI isn't set, so annotations
still work in demo mode (they just don't persist across restarts).
"""
import datetime
from . import config

_memory_store: list[dict] = []
_mongo_collection = None


def _get_collection():
    global _mongo_collection
    if _mongo_collection is not None:
        return _mongo_collection

    from pymongo import MongoClient  # imported lazily

    client = MongoClient(config.MONGO_URI)
    db = client[config.MONGO_DB]
    _mongo_collection = db["annotations"]
    return _mongo_collection


def add_annotation(region: str, date: str, author: str, text: str, tags: list[str] | None = None) -> dict:
    doc = {
        "region": region,
        "date": date,
        "author": author,
        "text": text,
        "tags": tags or [],
        "created_at": datetime.datetime.utcnow().isoformat(),
    }
    if config.USE_DEMO_MONGO:
        doc["_id"] = str(len(_memory_store) + 1)
        _memory_store.append(doc)
        return doc

    col = _get_collection()
    result = col.insert_one(doc)
    doc["_id"] = str(result.inserted_id)
    return doc


def get_annotations(region: str | None = None) -> list[dict]:
    if config.USE_DEMO_MONGO:
        if region:
            return [d for d in _memory_store if d["region"] == region]
        return list(_memory_store)

    col = _get_collection()
    query = {"region": region} if region else {}
    docs = list(col.find(query))
    for d in docs:
        d["_id"] = str(d["_id"])
    return docs
