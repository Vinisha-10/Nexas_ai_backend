from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List
import json
import asyncio

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.models import User, Conversation, Message, Workspace
from app.schemas.schemas import ConversationCreate, ConversationResponse, ConversationWithMessages, MessageResponse
from app.services.ai import stream_openai_response, stream_claude_response, stream_gemini_response, stream_mock_response
from app.services.agents import AgentWorkspaceOrchestrator

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("/conversations", response_model=ConversationResponse)
def create_conversation(
    conv_in: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Ensure workspace exists if specified
    if conv_in.workspace_id:
        workspace = db.query(Workspace).filter(Workspace.id == conv_in.workspace_id).first()
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
            
    db_conv = Conversation(
        user_id=current_user.id,
        workspace_id=conv_in.workspace_id,
        title=conv_in.title,
        model_name=conv_in.model_name
    )
    db.add(db_conv)
    db.commit()
    db.refresh(db_conv)
    return db_conv


@router.get("/conversations", response_model=List[ConversationResponse])
def list_conversations(
    workspace_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Conversation).filter(Conversation.user_id == current_user.id)
    if workspace_id:
        query = query.filter(Conversation.workspace_id == workspace_id)
    return query.order_by(Conversation.created_at.desc()).all()


@router.get("/conversations/{conversation_id}", response_model=ConversationWithMessages)
def get_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(conv)
    db.commit()
    return None


@router.post("/conversations/{conversation_id}/chat-stream")
def stream_chat_response(
    conversation_id: int,
    user_message: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # 1. Save user's message to database
    db_msg_user = Message(
        conversation_id=conversation_id,
        sender="user",
        content=user_message,
        token_count=len(user_message.split())
    )
    db.add(db_msg_user)
    db.commit()

    # 2. Setup streaming generator response
    async def response_generator():
        # Fetch history (last 10 messages)
        history_msgs = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at.asc()).all()

        formatted_history = []
        for h in history_msgs:
            formatted_history.append({"role": h.sender, "content": h.content})

        model = conv.model_name.lower()
        
        # Instantiate agent flow first to check if we run specialized agent or general chat
        orchestrator = AgentWorkspaceOrchestrator(db, conv.workspace_id)
        route_choice = orchestrator.route_request(user_message)
        
        # Check if the user requested multi-agent team or if query routes to database analysis/researcher
        is_agent_flow = route_choice in ("data_analyst", "researcher", "writer", "coder") or "collaborate" in user_message.lower()
        
        assistant_content = ""
        citations = []
        charts = []
        
        if is_agent_flow:
            # Yield metadata start packet to inform client which agents are activating
            flow_result = orchestrator.run_flow(user_message)
            assistant_content = flow_result["response"]
            citations = flow_result.get("citations", [])
            charts = flow_result.get("charts", [])
            logs = flow_result.get("logs", [])
            
            meta_packet = {
                "type": "meta",
                "agent": flow_result["agent"],
                "logs": logs,
                "charts": charts,
                "citations": citations
            }
            yield f"data: {json.dumps(meta_packet)}\n\n"
            await asyncio.sleep(0.5)
            
            # Stream the text response
            for i in range(0, len(assistant_content), 12):
                chunk = assistant_content[i:i+12]
                yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"
                await asyncio.sleep(0.01)
        else:
            # General AI chat streaming based on model selection
            yield f"data: {json.dumps({'type': 'meta', 'agent': conv.model_name, 'logs': ['routing -> standard_chat']})}\n\n"
            
            if "claude" in model:
                generator = stream_claude_response(formatted_history, conv.model_name)
            elif "gemini" in model:
                generator = stream_gemini_response(formatted_history, conv.model_name)
            elif "gpt" in model:
                generator = stream_openai_response(formatted_history, conv.model_name)
            else:
                generator = stream_mock_response(formatted_history, conv.model_name)

            for chunk in generator:
                assistant_content += chunk
                yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"
                await asyncio.sleep(0.005)

        # 3. Save assistant message and metadata to database at completion
        db_msg_assistant = Message(
            conversation_id=conversation_id,
            sender="assistant",
            content=assistant_content,
            citations=citations,
            token_count=len(assistant_content.split())
        )
        db.add(db_msg_assistant)
        db.commit()
        
        yield f"data: [DONE]\n\n"

    return StreamingResponse(response_generator(), media_type="text/event-stream")
