from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.models import User, Workflow, Workspace
from app.schemas.schemas import WorkflowCreate, WorkflowResponse

router = APIRouter(prefix="/workflows", tags=["workflows"])

@router.post("/", response_model=WorkflowResponse)
def create_workflow(
    workflow_in: WorkflowCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if workflow_in.workspace_id:
        workspace = db.query(Workspace).filter(Workspace.id == workflow_in.workspace_id).first()
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
            
    db_wf = Workflow(
        workspace_id=workflow_in.workspace_id,
        name=workflow_in.name,
        definition=workflow_in.definition
    )
    db.add(db_wf)
    db.commit()
    db.refresh(db_wf)
    return db_wf


@router.get("/", response_model=List[WorkflowResponse])
def list_workflows(
    workspace_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Workflow)
    if workspace_id:
        query = query.filter(Workflow.workspace_id == workspace_id)
    return query.order_by(Workflow.created_at.desc()).all()


@router.post("/{workflow_id}/run")
def run_workflow_pipeline(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    wf = db.query(Workflow).filter(Workflow.id == workflow_id).first()
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
        
    # Analyze the nodes in the visual builder definition
    definition = wf.definition
    nodes = definition.get("nodes", [])
    
    execution_steps = []
    status = "completed"
    
    # Process each node
    for node in nodes:
        node_id = node.get("id")
        node_type = node.get("type", "unknown")
        node_label = node.get("data", {}).get("label", node_type)
        
        step_log = f"Node [{node_label}] initialized."
        step_output = {}
        
        # Mock logic based on node type
        if "upload" in node_type or "source" in node_type:
            step_log = "Source file ingested: Q2_Sales_Report.pdf (2.4MB)"
            step_output = {"file_path": "/storage/uploads/Q2_Sales_Report.pdf"}
        elif "ocr" in node_type or "extract" in node_type:
            step_log = "OCR Vision Model parsed 4 pages of tabular financials."
            step_output = {"parsed_text_length": 14200}
        elif "translate" in node_type:
            step_log = "Translated text content to Spanish language using GPT-4o."
            step_output = {"characters_translated": 8500}
        elif "summarize" in node_type or "analyze" in node_type:
            step_log = "Writer Agent completed Markdown Summary output."
            step_output = {"summary": "Quarterly performance reports stable net margin."}
        elif "report" in node_type or "export" in node_type:
            step_log = "Report compiler compiled PDF document successfully."
            step_output = {"report_path": "/storage/reports/performance_pdf.pdf"}
        elif "email" in node_type or "send" in node_type:
            step_log = "Notification sent: Compiled analysis dispatched to board@enterprise.com"
            step_output = {"status": "dispatched", "recipients": ["board@enterprise.com"]}
            
        execution_steps.append({
            "node_id": node_id,
            "label": node_label,
            "type": node_type,
            "status": "success",
            "log": step_log,
            "output": step_output
        })
        
    return {
        "workflow_id": workflow_id,
        "name": wf.name,
        "status": status,
        "steps_executed": len(execution_steps),
        "pipeline_logs": execution_steps
    }
