# verification_service/verifier.py

from typing import List, Dict, Any, Tuple
from .config import settings

def verify_chat_reply(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
    reply = (data.get("reply") or "").strip()
    issues: List[str] = []
    if not reply:
        issues.append("empty reply")
    if len(reply) < settings.MIN_REPLY_LENGTH:
        issues.append("too short")
    if len(reply) > settings.MAX_REPLY_LENGTH:
        issues.append("too long")
    return (len(issues) == 0), issues

def verify_suggest_response(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
    items = data.get("items") or []
    issues: List[str] = []
    if not isinstance(items, list):
        issues.append("items not a list")
        return False, issues
    if len(items) == 0:
        issues.append("no suggestions")
    for i, it in enumerate(items[:10]):
        if "city" not in it or "score" not in it or "top_spots" not in it:
            issues.append(f"item {i} missing fields")
        if len(it.get("top_spots", [])) > settings.MAX_TOP_SPOTS:
            issues.append(f"item {i} has too many top_spots")
    return (len(issues) == 0), issues
