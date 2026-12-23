import os
import httpx
from sqlalchemy.future import select
from pgvector.sqlalchemy import Vector
from backend.memory.db import AsyncSessionLocal, Conversation, Memory

# Fallback basic embedding generator using local models or Gemini API
async def generate_embedding(text: str) -> list[float] | None:
    """Generate a 768-dim embedding via Gemini API using header auth. Returns None on failure."""
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        model = os.getenv("GEMINI_EMBEDDING_MODEL", "text-embedding-004")
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent",
                    headers={"x-goog-api-key": gemini_key, "Content-Type": "application/json"},
                    json={"model": f"models/{model}", "content": {"parts": [{"text": text}]}}
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data["embedding"]["values"]
            except Exception as e:
                print(f"Embedding generation error: {e}")
    return None

async def save_conversation(session_id: str, role: str, content: str):
    embedding = await generate_embedding(content)
    if embedding is None:
        return
    async with AsyncSessionLocal() as session:
        msg = Conversation(
            session_id=session_id,
            role=role,
            content=content,
            embedding=embedding,
            token_count=len(content.split())
        )
        session.add(msg)
        await session.commit()

async def semantic_search_memory(query: str, limit: int = 5):
    query_embedding = await generate_embedding(query)
    if query_embedding is None:
        return []
    async with AsyncSessionLocal() as session:
        stmt = select(Conversation).order_by(Conversation.embedding.cosine_distance(query_embedding)).limit(limit)
        result = await session.execute(stmt)
        return result.scalars().all()
