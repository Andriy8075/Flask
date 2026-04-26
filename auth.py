from __future__ import annotations

from typing import Any, Optional

import bcrypt
from bson import ObjectId
from flask import abort, session

from db import get_db


def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if isinstance(hashed_password, str):
        hashed_password = hashed_password.encode("utf-8")
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password)


def get_current_user() -> dict[str, Any]:
    user_id: Optional[str] = session.get("user_id")
    if user_id is None:
        abort(401, description="Not authenticated")
    try:
        user = get_db().users.find_one({"_id": ObjectId(user_id)})
    except Exception:
        user = None
    if user is None:
        abort(401, description="User not found")
    user["id"] = str(user["_id"])
    return user


def require_admin() -> dict[str, Any]:
    user = get_current_user()
    if user.get("role") != "admin":
        abort(403, description="Admin access required")
    return user


def get_current_user_optional() -> Optional[dict[str, Any]]:
    user_id = session.get("user_id")
    if not user_id:
        return None
    try:
        user = get_db().users.find_one({"_id": ObjectId(user_id)})
    except Exception:
        return None
    if user is None:
        return None
    user["id"] = str(user["_id"])
    return user
