from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from auth import get_current_user
from config import settings
from database import get_db
from models import Document, DocumentChecklist, LoanApplication, Notification, User
from schemas import DocumentChecklistOut, DocumentOut, GenericMessage


router = APIRouter(prefix="/documents", tags=["Documents"])


def ensure_upload_dir() -> Path:
    upload_dir = Path(__file__).resolve().parents[1] / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


@router.post("/upload/{app_id}", response_model=DocumentOut)
async def upload_document(
    app_id: int,
    document_type: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentOut:
    application = db.query(LoanApplication).filter(LoanApplication.id == app_id, LoanApplication.user_id == current_user.id).first()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    if application.application_status not in {"docs_pending", "docs_review", "final_approved"}:
        raise HTTPException(status_code=400, detail="Documents can only be uploaded after admin approval")

    allowed = {ext.strip().lower() for ext in settings.allowed_extensions.split(",")}
    extension = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if extension not in allowed:
        raise HTTPException(status_code=400, detail="Invalid file type")

    content = await file.read()
    if len(content) > settings.max_file_size:
        raise HTTPException(status_code=400, detail="File exceeds maximum size")

    destination = ensure_upload_dir() / f"{uuid4().hex}_{file.filename}"
    destination.write_bytes(content)

    document = Document(
        application_id=application.id,
        user_id=current_user.id,
        document_type=document_type,
        document_name=file.filename,
        file_path=str(destination),
        file_size=len(content),
        status="uploaded",
    )
    db.add(document)
    checklist = db.query(DocumentChecklist).filter(DocumentChecklist.application_id == application.id).first()
    if checklist:
        checklist.uploaded_count += 1
    application.application_status = "docs_review"
    db.add(Notification(user_id=current_user.id, title="Document uploaded", message=f"{file.filename} uploaded successfully.", type="info"))
    db.commit()
    db.refresh(document)
    return document


@router.get("/{app_id}", response_model=dict)
def list_documents(app_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    application = db.query(LoanApplication).filter(LoanApplication.id == app_id).first()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    if current_user.role not in {"admin", "loan_officer"} and application.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")
    checklist = db.query(DocumentChecklist).filter(DocumentChecklist.application_id == app_id).first()
    documents = db.query(Document).filter(Document.application_id == app_id).order_by(Document.upload_date.desc()).all()
    return {
        "checklist": DocumentChecklistOut.model_validate(checklist).model_dump() if checklist else None,
        "documents": [DocumentOut.model_validate(item).model_dump() for item in documents],
    }


@router.get("/{document_id}/download")
def download_document(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if current_user.role not in {"admin", "loan_officer"} and document.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")
    return FileResponse(document.file_path, filename=document.document_name)


@router.delete("/{document_id}", response_model=GenericMessage)
def delete_document(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> GenericMessage:
    document = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if Path(document.file_path).exists():
        Path(document.file_path).unlink()
    db.delete(document)
    db.commit()
    return GenericMessage(message="Document deleted successfully")
