"""Knowledge base document endpoints with size/type validation and ownership."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from backend.core.config import BackendSettings, get_backend_settings
from backend.core.exceptions import AppException, ForbiddenError, NotFoundError
from backend.core.security import get_current_token_payload
from backend.db.session import get_db
from backend.models.entities import Document
from backend.repositories.base import DocumentRepository
from backend.schemas.dtos import DocumentDTO, PaginatedResponse
from backend.services.ai_bridge import get_ai_engine

router = APIRouter(prefix="/api/documents", tags=["Knowledge Base"])


@router.post("", response_model=DocumentDTO, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(default=""),
    payload: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
    settings: BackendSettings = Depends(get_backend_settings),
) -> DocumentDTO:
    filename = file.filename or "document.txt"
    if not (filename.lower().endswith(".txt") or filename.lower().endswith(".pdf")):
        raise AppException("Only .txt and .pdf files are supported.", status_code=400)

    raw_bytes = await file.read(settings.max_upload_size_bytes + 1)
    if len(raw_bytes) > settings.max_upload_size_bytes:
        raise AppException("Uploaded file exceeds maximum allowed size.", status_code=413)

    owner_id = payload["sub"]
    try:
        if filename.lower().endswith(".pdf"):
            from io import BytesIO
            from pypdf import PdfReader
            text = "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(raw_bytes)).pages)
        else:
            text = raw_bytes.decode("utf-8-sig")
        if not text.strip():
            raise ValueError("No extractable text.")
    except Exception:
        raise AppException("Unable to extract readable text from this file.", status_code=400)
    engine = get_ai_engine()
    meta = engine.ingest_document(
        content_or_path=text,
        title=title or filename,
        owner_id=owner_id,
        is_file=False,
    )

    doc = DocumentRepository(db).create(
        Document(
            owner_id=UUID(owner_id),
            title=meta.title,
            source_type="pdf" if filename.lower().endswith(".pdf") else "txt",
            ai_document_id=meta.document_id,
        )
    )
    return DocumentDTO.model_validate(doc)


@router.get("", response_model=PaginatedResponse[DocumentDTO])
def list_documents(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    payload: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> PaginatedResponse[DocumentDTO]:
    owner_filter = UUID(payload["sub"]) if payload["role"] == "customer" else None
    items, total = DocumentRepository(db).list_by_owner(owner_id=owner_filter, page=page, size=size)
    return PaginatedResponse(
        items=[DocumentDTO.model_validate(d) for d in items],
        total=total,
        page=page,
        size=size,
    )


@router.get("/search")
def search_documents(
    query: str = Query(..., min_length=1),
    top_k: int = Query(5, ge=1, le=20),
    payload: dict[str, Any] = Depends(get_current_token_payload),
) -> list[dict[str, Any]]:
    citations = get_ai_engine().search_documents(
        query=query,
        owner_id=payload["sub"],
        top_k=top_k,
    )
    return [c.model_dump() for c in citations]


@router.delete("/{doc_id}", status_code=204)
def delete_document(
    doc_id: UUID,
    payload: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> None:
    repo = DocumentRepository(db)
    doc = repo.get_by_id(doc_id)
    if doc is None:
        raise NotFoundError("Document not found.")
    if payload["role"] == "customer" and str(doc.owner_id) != payload["sub"]:
        raise ForbiddenError("You do not have permission to delete this document.")
    get_ai_engine().delete_document(doc.ai_document_id, owner_id=str(doc.owner_id))
    repo.delete(doc)
