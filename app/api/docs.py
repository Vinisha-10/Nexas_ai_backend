import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.models import User, Document, Workspace
from app.schemas.schemas import DocumentResponse
from app.workers.tasks import index_document_task

router = APIRouter(prefix="/docs", tags=["documents"])

UPLOAD_DIR = os.path.abspath("./storage/uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    workspace_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Validate workspace
    if workspace_id:
        workspace = db.query(Workspace).filter(Workspace.id == workspace_id).first()
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
            
    # Save file to disk
    file_ext = file.filename.split(".")[-1].lower() if "." in file.filename else "txt"
    file_name = file.filename
    
    unique_filename = f"{current_user.id}_{int(os.path.getmtime(UPLOAD_DIR) * 1000)}_{file_name}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Create DB entry
    db_doc = Document(
        user_id=current_user.id,
        workspace_id=workspace_id,
        file_name=file_name,
        file_type=file_ext,
        file_path=file_path,
        status="processing",
        metadata_info={"size": os.path.getsize(file_path)}
    )
    db.add(db_doc)
    db.commit()
    db.refresh(db_doc)
    
    # Trigger background indexing
    # We call it synchronously/async depending on eager configuration in workers
    index_document_task(db_doc.id)
    
    return db_doc


@router.get("/", response_model=List[DocumentResponse])
def list_documents(
    workspace_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Document).filter(Document.user_id == current_user.id)
    if workspace_id:
        query = query.filter(Document.workspace_id == workspace_id)
    return query.order_by(Document.created_at.desc()).all()


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    # Remove file from disk
    if os.path.exists(doc.file_path):
        try:
            os.remove(doc.file_path)
        except Exception:
            pass
            
    db.delete(doc)
    db.commit()
    return None
