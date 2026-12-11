from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.config import settings

client: AsyncIOMotorClient | None = None
db: AsyncIOMotorDatabase | None = None


async def connect_to_mongo() -> None:
    global client, db
    client = AsyncIOMotorClient(settings.MONGODB_URI)
    db = client[settings.MONGODB_DB]
    await db.users.create_index("email", unique=True)
    await db.conversations.create_index([("user_id", 1), ("updated_at", -1)])
    await db.user_memories.create_index([("user_id", 1), ("active", 1), ("importance", -1)])
    await db.projects.create_index([("user_id", 1), ("project_id", 1)])
    # Auto-delete non-important RAG documents & chunks after 24 hours (86400s)
    await db.knowledge_documents.create_index(
        "created_at",
        expireAfterSeconds=86400,
        partialFilterExpression={"important": False},
    )
    await db.knowledge_chunks.create_index(
        "created_at",
        expireAfterSeconds=86400,
        partialFilterExpression={"important": False},
    )


async def close_mongo_connection() -> None:
    global client
    if client is not None:
        client.close()


def get_db() -> AsyncIOMotorDatabase:
    if db is None:
        raise RuntimeError("MongoDB is not initialized")
    return db
