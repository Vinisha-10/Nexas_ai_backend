from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.models import User, Workspace
from app.schemas.schemas import WorkspaceCreate, WorkspaceResponse

router = APIRouter(prefix="/workspaces", tags=["workspaces"])

@router.post("/", response_model=WorkspaceResponse)
def create_workspace(
    workspace_in: WorkspaceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    db_ws = Workspace(
        name=workspace_in.name,
        owner_id=current_user.id,
        members=[{"user_id": current_user.id, "role": "admin"}]
    )
    # Add any extra members if specified
    for m in workspace_in.members:
        if m.get("user_id") != current_user.id:
            db_ws.members.append({"user_id": m.get("user_id"), "role": m.get("role", "viewer")})
            
    db.add(db_ws)
    db.commit()
    db.refresh(db_ws)
    return db_ws


@router.get("/", response_model=List[WorkspaceResponse])
def list_workspaces(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Find workspaces where user is owner or member
    # (Since SQLite/Postgres JSON query differs, a simple fetch-all-and-filter is very portable for SQLite fallback)
    all_workspaces = db.query(Workspace).all()
    user_workspaces = []
    
    for ws in all_workspaces:
        if ws.owner_id == current_user.id:
            user_workspaces.append(ws)
            continue
        # Check members
        if ws.members:
            for member in ws.members:
                if member.get("user_id") == current_user.id:
                    user_workspaces.append(ws)
                    break
                    
    # Seed default workspace if user doesn't have any
    if not user_workspaces:
        default_ws = Workspace(
            name="Nexus Personal Space",
            owner_id=current_user.id,
            members=[{"user_id": current_user.id, "role": "admin"}]
        )
        db.add(default_ws)
        db.commit()
        db.refresh(default_ws)
        user_workspaces.append(default_ws)
        
    return user_workspaces
