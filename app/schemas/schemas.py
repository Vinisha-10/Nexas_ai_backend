from pydantic import BaseModel, EmailStr
from typing import List, Dict, Any, Optional
from datetime import datetime

# --- Token Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenPayload(BaseModel):
    sub: Optional[str] = None

# --- User Schemas ---
class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    role: Optional[str] = "viewer"

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class UserLogin(BaseModel):
    email: EmailStr
    password: str

# --- Workspace Schemas ---
class WorkspaceCreate(BaseModel):
    name: str
    members: Optional[List[Dict[str, Any]]] = []

class WorkspaceResponse(BaseModel):
    id: int
    name: str
    owner_id: int
    members: List[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True

# --- Message Schemas ---
class MessageCreate(BaseModel):
    content: str
    sender: str  # user, assistant
    citations: Optional[List[Dict[str, Any]]] = []

class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    sender: str
    content: str
    citations: List[Dict[str, Any]]
    token_count: int
    created_at: datetime

    class Config:
        from_attributes = True

# --- Conversation Schemas ---
class ConversationCreate(BaseModel):
    title: Optional[str] = "New Conversation"
    model_name: Optional[str] = "GPT-4"
    workspace_id: Optional[int] = None

class ConversationResponse(BaseModel):
    id: int
    user_id: int
    workspace_id: Optional[int] = None
    title: str
    model_name: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class ConversationWithMessages(ConversationResponse):
    messages: List[MessageResponse] = []

# --- Document Schemas ---
class DocumentResponse(BaseModel):
    id: int
    user_id: int
    workspace_id: Optional[int] = None
    file_name: str
    file_type: str
    file_path: str
    status: str
    metadata_info: Dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True

# --- Agent Schemas ---
class AgentCreate(BaseModel):
    name: str
    description: Optional[str] = None
    system_prompt: str
    model_name: Optional[str] = "GPT-4"
    tools: Optional[List[str]] = []
    memory_config: Optional[Dict[str, Any]] = {}
    workspace_id: Optional[int] = None

class AgentResponse(BaseModel):
    id: int
    workspace_id: Optional[int] = None
    name: str
    description: Optional[str]
    system_prompt: str
    model_name: str
    tools: List[str]
    memory_config: Dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True

# --- Workflow Schemas ---
class WorkflowCreate(BaseModel):
    name: str
    definition: Dict[str, Any]
    workspace_id: Optional[int] = None

class WorkflowResponse(BaseModel):
    id: int
    workspace_id: Optional[int] = None
    name: str
    definition: Dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True

# --- Report Schemas ---
class ReportCreate(BaseModel):
    title: str
    format: str  # pdf, docx, pptx

class ReportResponse(BaseModel):
    id: int
    user_id: int
    title: str
    format: str
    file_path: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

# --- Dashboard & Usage Schemas ---
class DashboardStats(BaseModel):
    total_tokens: int
    total_conversations: int
    total_documents: int
    active_agents: int
    storage_used_bytes: int
    recent_activity: List[Dict[str, Any]]
    monthly_usage_trends: List[Dict[str, Any]]
