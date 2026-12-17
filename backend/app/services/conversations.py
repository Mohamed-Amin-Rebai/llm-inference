from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pymongo import MongoClient, ReturnDocument

from app.core.config import get_settings


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ConversationStore:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.database_url:
            raise RuntimeError("DATABASE_URL is not configured")
        self.client = MongoClient(settings.database_url)
        self.database = self.client.get_default_database()
        self.conversations = self.database["Conversation"]
        self.messages = self.database["ChatMessage"]
        self.users = self.database["User"]
        self.conversations.create_index([("userId", 1), ("updatedAt", -1)])
        self.messages.create_index([("userId", 1), ("conversationId", 1), ("createdAt", 1)])
        self.users.create_index([("email", 1)])

    def list(self, user_id: str) -> list[dict[str, Any]]:
        return [self._conversation(document) for document in self.conversations.find({"userId": user_id}).sort("updatedAt", -1)]

    def create(self, user_id: str, title: str) -> dict[str, Any]:
        document = {"_id": str(uuid4()), "userId": user_id, "title": title[:120] or "New conversation", "createdAt": _now(), "updatedAt": _now()}
        self.conversations.insert_one(document)
        return self._conversation(document)

    def update(self, user_id: str, conversation_id: str, title: str) -> dict[str, Any] | None:
        result = self.conversations.find_one_and_update({"_id": conversation_id, "userId": user_id}, {"$set": {"title": title[:120], "updatedAt": _now()}}, return_document=ReturnDocument.AFTER)
        return self._conversation(result) if result else None

    def delete(self, user_id: str, conversation_id: str) -> bool:
        result = self.conversations.delete_one({"_id": conversation_id, "userId": user_id})
        if result.deleted_count:
            self.messages.delete_many({"conversationId": conversation_id, "userId": user_id})
            return True
        return False

    def messages_for(self, user_id: str, conversation_id: str) -> list[dict[str, Any]]:
        self._owned(user_id, conversation_id)
        return [self._message(document) for document in self.messages.find({"conversationId": conversation_id, "userId": user_id}).sort("createdAt", 1)]

    def add_message(self, user_id: str, conversation_id: str, role: str, content: str) -> None:
        self._owned(user_id, conversation_id)
        now = _now()
        self.messages.insert_one({"_id": str(uuid4()), "conversationId": conversation_id, "userId": user_id, "role": role, "content": content, "createdAt": now})
        self.conversations.update_one({"_id": conversation_id, "userId": user_id}, {"$set": {"updatedAt": now}})

    def _owned(self, user_id: str, conversation_id: str) -> None:
        if not self.conversations.find_one({"_id": conversation_id, "userId": user_id}, {"_id": 1}):
            raise KeyError(conversation_id)

    def get_session_token(self, user_id: str, conversation_id: str) -> str | None:
        doc = self.conversations.find_one({"_id": conversation_id, "userId": user_id}, {"sessionToken": 1})
        return (doc or {}).get("sessionToken")

    def set_session_token(self, user_id: str, conversation_id: str, token: str) -> None:
        self.conversations.update_one({"_id": conversation_id, "userId": user_id}, {"$set": {"sessionToken": token}})

    def ensure_user(self, user_id: str) -> None:
        now = _now()
        self.users.update_one(
            {"_id": user_id},
            {"$setOnInsert": {"createdAt": now, "updatedAt": now}},
            upsert=True,
        )

    def upsert_user(self, data: dict[str, Any]) -> dict[str, Any]:
        user_id = data.get("id")
        if not isinstance(user_id, str) or not user_id:
            raise ValueError("Clerk user payload missing id")
        now = _now()
        update_fields = {
            "email": self._primary_email(data),
            "firstName": data.get("first_name"),
            "lastName": data.get("last_name"),
            "username": data.get("username"),
            "imageUrl": data.get("image_url"),
            "updatedAt": now,
        }
        document = self.users.find_one_and_update(
            {"_id": user_id},
            {"$set": update_fields, "$setOnInsert": {"createdAt": now}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return self._user(document)

    def delete_user(self, user_id: str) -> bool:
        result = self.users.delete_one({"_id": user_id})
        self.conversations.delete_many({"userId": user_id})
        self.messages.delete_many({"userId": user_id})
        return bool(result.deleted_count)

    @staticmethod
    def _primary_email(data: dict[str, Any]) -> str | None:
        emails = data.get("email_addresses")
        if not isinstance(emails, list) or not emails:
            return None
        primary_id = data.get("primary_email_address_id")
        for entry in emails:
            if isinstance(entry, dict) and entry.get("id") == primary_id:
                return entry.get("email_address")
        first = emails[0]
        return first.get("email_address") if isinstance(first, dict) else None

    @staticmethod
    def _user(document: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": document["_id"],
            "email": document.get("email"),
            "first_name": document.get("firstName"),
            "last_name": document.get("lastName"),
            "username": document.get("username"),
            "image_url": document.get("imageUrl"),
            "created_at": document.get("createdAt"),
            "updated_at": document.get("updatedAt"),
        }

    @staticmethod
    def _conversation(document: dict[str, Any]) -> dict[str, Any]:
        return {"id": document["_id"], "title": document["title"], "created_at": document["createdAt"], "updated_at": document["updatedAt"]}

    @staticmethod
    def _message(document: dict[str, Any]) -> dict[str, Any]:
        return {"id": document["_id"], "conversation_id": document["conversationId"], "role": document["role"], "content": document["content"], "created_at": document["createdAt"]}
