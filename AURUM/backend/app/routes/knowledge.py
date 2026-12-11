import io
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.knowledge.documents.document_reader import extract_text_from_bytes
from app.knowledge.rag_service import delete_document, ingest_document, list_documents, search_knowledge
from app.memory.memory_service import add_memory, delete_memory, list_memories
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/knowledge", tags=["Knowledge & Memory"])

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
TEXT_EXTS = {".txt", ".md", ".markdown", ".json", ".csv", ".log"}


def _extract_text(filename: str, raw: bytes) -> str:
    ext = Path(filename).suffix.lower()

    if ext in TEXT_EXTS or not ext:
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="Text file must be valid UTF-8.")

    if ext == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(raw))
            pages = [p.extract_text() or "" for p in reader.pages]
            text = "\n\n".join(pages).strip()
            if not text:
                raise HTTPException(status_code=400, detail="No extractable text found in PDF.")
            return text
        except ImportError:
            raise HTTPException(status_code=500, detail="pypdf is not installed. Run: pip install pypdf")

    if ext in {".docx", ".doc"}:
        try:
            import docx
            doc = docx.Document(io.BytesIO(raw))
            text = "\n".join(p.text for p in doc.paragraphs if p.text.strip()).strip()
            if not text:
                raise HTTPException(status_code=400, detail="No extractable text found in document.")
            return text
        except ImportError:
            raise HTTPException(status_code=500, detail="python-docx is not installed. Run: pip install python-docx")

    if ext in IMAGE_EXTS:
        extracted = ""
        try:
            from PIL import Image
            import pytesseract
            img = Image.open(io.BytesIO(raw))
            extracted = pytesseract.image_to_string(img).strip()
        except Exception:
            extracted = ""
        if extracted:
            return f"[Image: {filename}]\n{extracted}"
        return f"[Image uploaded: {filename}] (no OCR text detected)"

    raise HTTPException(
        status_code=400,
        detail=f"Unsupported file type '{ext}'. Supported: .pdf, .docx, .doc, .md, .txt, .json, .csv, .png, .jpg, .jpeg, .webp",
    )


class MemoryRequest(BaseModel):
    content: str


@router.post("/upload")
async def upload_document(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    raw = await file.read()
    filename = file.filename or "untitled.txt"
    text = _extract_text(filename, raw)
    result = await ingest_document(current_user["id"], filename, text)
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
