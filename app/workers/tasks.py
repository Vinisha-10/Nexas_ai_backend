import os
from celery import Celery
from app.core.config import settings
from app.core.database import SessionLocal
from app.models.models import Document, Report
from app.services.rag import index_document_content
from app.services.reports import generate_pdf_report, generate_docx_report, generate_pptx_report

# Initialize Celery app
celery_app = Celery(
    "tasks",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_always_eager=True  # Force synchronous fallback for easy local runs without running Celery command
)

@celery_app.task(name="tasks.index_document")
def index_document_task(document_id: int) -> bool:
    db = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            return False
            
        success = index_document_content(db, document_id, doc.file_path, doc.file_type)
        return success
    finally:
        db.close()

@celery_app.task(name="tasks.generate_report")
def generate_report_task(report_id: int, title: str, report_format: str, content: str) -> bool:
    db = SessionLocal()
    try:
        report = db.query(Report).filter(Report.id == report_id).first()
        if not report:
            return False
            
        file_name = f"report_{report_id}.{report_format.lower()}"
        # Store in reports folder inside workspace directory
        file_path = os.path.abspath(os.path.join("./storage/reports", file_name))
        
        success = False
        if report_format.lower() == "pdf":
            success = generate_pdf_report(title, content, file_path)
        elif report_format.lower() == "docx":
            success = generate_docx_report(title, content, file_path)
        elif report_format.lower() == "pptx":
            success = generate_pptx_report(title, content, file_path)
            
        if success:
            report.status = "completed"
            report.file_path = file_path
        else:
            report.status = "failed"
            
        db.add(report)
        db.commit()
        return success
    except Exception:
        db.rollback()
        report = db.query(Report).filter(Report.id == report_id).first()
        if report:
            report.status = "failed"
            db.add(report)
            db.commit()
        return False
    finally:
        db.close()
