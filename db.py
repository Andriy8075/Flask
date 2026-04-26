from __future__ import annotations

import os

from flask import g
from pymongo import MongoClient
from pymongo.database import Database

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "charity")
# Do not use PyMongo default 30s server selection: it matches gunicorn's 30s worker
# timeout and can cause WORKER TIMEOUT. Fail fast, then the view can return 500.
_MONGO_SRV_TTL_MS = int(os.getenv("MONGODB_SERVER_SELECTION_TIMEOUT_MS", "10000"))


_client: MongoClient | None = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(
            MONGODB_URI,
            serverSelectionTimeoutMS=_MONGO_SRV_TTL_MS,
            connectTimeoutMS=_MONGO_SRV_TTL_MS,
        )
    return _client


def get_db() -> Database:
    if "db" not in g:
        g.db = get_client()[MONGODB_DB]
    return g.db
