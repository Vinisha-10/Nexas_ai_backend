from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.models import User, Agent, Workspace
from app.schemas.schemas import AgentCreate, AgentResponse

router = APIRouter(prefix="/agents", tags=["agents"])

# Default specialized agents to seed the marketplace if empty
DEFAULT_AGENTS = [
    {
        "name": "Data Analyst Agent",
        "description": "Performs aggregations, SQL queries, and generates charts using DuckDB and Pandas.",
        "system_prompt": "You are a senior data analyst agent. You write code using Pandas, DuckDB, and NumPy to query data and output structured configurations for visualizations.",
        "model_name": "Groq",
        "tools": ["python_sandbox", "sql_query"],
        "memory_config": {"scope": "conversation"}
    },
    {
        "name": "Research Agent",
        "description": "Performs deep web searches, compiles academic briefs, and lists citation links.",
        "system_prompt": "You are a research agent. Search public documents and web references to compile summaries with source links.",
        "model_name": "Gemini 1.5 Pro",
        "tools": ["web_search", "rag_retrieval"],
        "memory_config": {"scope": "global"}
    },
    {
        "name": "Coding Agent",
        "description": "Generates clean, optimal backend and frontend scripts and explains syntax details.",
        "system_prompt": "You are an expert coding assistant. Solve algorithm problems, review syntax, and generate deployment scripts.",
        "model_name": "Groq",
        "tools": ["code_executor"],
        "memory_config": {"scope": "conversation"}
    },
    {
        "name": "Resume Reviewer Agent",
        "description": "Parses resumes, checks qualifications against requirements, and gives suggestions.",
        "system_prompt": "You are an HR agent. Analyze candidate profiles, highlight strengths, and recommend improvements.",
        "model_name": "Gemini 1.5 Pro",
        "tools": ["rag_retrieval"],
        "memory_config": {"scope": "conversation"}
    },
    {
        "name": "Business Analyst Agent",
        "description": "Builds business cases, performs SWOT analysis, and outlines operations plans.",
        "system_prompt": "You are a business consultant. Prepare executive summaries, competitor sheets, and KPIs.",
        "model_name": "Gemini 1.5 Flash",
        "tools": ["web_search"],
        "memory_config": {"scope": "global"}
    }
]

@router.get("/", response_model=List[AgentResponse])
def list_marketplace_agents(
    workspace_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    agents = db.query(Agent)
    if workspace_id:
        agents = agents.filter(Agent.workspace_id == workspace_id)
    db_agents = agents.order_by(Agent.created_at.desc()).all()
    
    # If no agents exist in database, seed default ones and return
    if not db_agents:
        seeded_agents = []
        for a in DEFAULT_AGENTS:
            db_agent = Agent(
                workspace_id=workspace_id,
                name=a["name"],
                description=a["description"],
                system_prompt=a["system_prompt"],
                model_name=a["model_name"],
                tools=a["tools"],
                memory_config=a["memory_config"]
            )
            db.add(db_agent)
            seeded_agents.append(db_agent)
        db.commit()
        for sa in seeded_agents:
            db.refresh(sa)
        return seeded_agents
        
    return db_agents


@router.post("/", response_model=AgentResponse)
def instantiate_agent(
    agent_in: AgentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if agent_in.workspace_id:
        workspace = db.query(Workspace).filter(Workspace.id == agent_in.workspace_id).first()
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
            
    db_agent = Agent(
        workspace_id=agent_in.workspace_id,
        name=agent_in.name,
        description=agent_in.description,
        system_prompt=agent_in.system_prompt,
        model_name=agent_in.model_name,
        tools=agent_in.tools,
        memory_config=agent_in.memory_config
    )
    db.add(db_agent)
    db.commit()
    db.refresh(db_agent)
    return db_agent
