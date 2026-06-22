from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from app.core.database import get_db
from app.api.auth import get_current_user, get_admin_user
from app.models.models import User, AuditLog, Analytics
from app.schemas.schemas import UserResponse

router = APIRouter(prefix="/admin", tags=["admin"])

@router.get("/users", response_model=List[UserResponse])
def admin_list_users(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    return db.query(User).order_by(User.id.asc()).all()


@router.post("/users/{user_id}/role", response_model=UserResponse)
def admin_update_user_role(
    user_id: int,
    role: str,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    if role not in ("admin", "editor", "viewer"):
        raise HTTPException(status_code=400, detail="Invalid role specification")
        
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    user.role = role
    
    # Audit log
    log = AuditLog(
        user_id=admin_user.id,
        action="update_user_role",
        details={"target_user_id": user_id, "new_role": role}
    )
    db.add(log)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/audit-logs")
def admin_list_audit_logs(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    # Retrieve audit trails
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return [
        {
            "id": l.id,
            "user_id": l.user_id,
            "action": l.action,
            "ip_address": l.ip_address,
            "details": l.details,
            "created_at": l.created_at
        } for l in logs
    ]


@router.get("/system-telemetry")
def get_system_telemetry(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    # Return mock CPU/Memory telemetry to simulate dashboard live graphs
    return {
        "cpu_usage_pct": 24.5,
        "memory_usage_pct": 58.2,
        "active_celery_workers": 2,
        "redis_connection_status": "connected",
        "vector_db_indexed_vectors": db.query(Analytics).count() * 14 + 120,
        "api_response_time_ms": 18
    }
