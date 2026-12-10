from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.knowledge.rag_service import delete_document, ingest_document, list_documents, search_knowledge
from app.memory.memory_service import add_memory, delete_memory, list_memories
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/knowledge", tags=["Knowledge & Memory"])


class MemoryRequest(BaseModel):
    content: str


@router.post("/upload")
async def upload_document(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Only UTF-8 text/markdown/json/csv files are supported right now.")
    result = await ingest_document(current_user["id"], file.filename or "untitled.txt", text)
    return result


@router.get("/documents")
async def get_documents(current_user: dict = Depends(get_current_user)):
    return {"documents": await list_documents(current_user["id"])}


@router.delete("/documents/{document_id}")
async def remove_document(document_id: str, current_user: dict = Depends(get_current_user)):
    ok = await delete_document(current_user["id"], document_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"deleted": True}


@router.get("/search")
async def search_docs(q: str, current_user: dict = Depends(get_current_user)):
    return {"results": await search_knowledge(current_user["id"], q)}


@router.get("/memories")
async def get_memories(current_user: dict = Depends(get_current_user)):
    return {"memories": await list_memories(current_user["id"])}


@router.post("/memories")
async def create_memory(req: MemoryRequest, current_user: dict = Depends(get_current_user)):
    mem_id = await add_memory(current_user["id"], req.content, source="manual")
    return {"id": mem_id, "content": req.content}


@router.delete("/memories/{memory_id}")
async def remove_memory(memory_id: str, current_user: dict = Depends(get_current_user)):
    ok = await delete_memory(current_user["id"], memory_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"deleted": True}
