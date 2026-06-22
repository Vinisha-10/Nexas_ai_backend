from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, Base, SessionLocal
from app.core.security import get_password_hash
from app.models.models import User, Workspace, Agent
from app.api import auth, chat, docs, analytics, workflows, agents, admin, workspaces

# Initialize database tables
Base.metadata.create_all(bind=engine)

# Seed default database accounts for recruiter review
def seed_database():
    db = SessionLocal()
    try:
        # 1. Seed admin user
        admin_user = db.query(User).filter(User.email == "admin@nexusai.com").first()
        if not admin_user:
            admin_user = User(
                email="admin@nexusai.com",
                hashed_password=get_password_hash("adminpassword123"),
                full_name="Administrator",
                role="admin"
            )
            db.add(admin_user)
            db.commit()
            db.refresh(admin_user)
            
        # 2. Seed editor user
        editor_user = db.query(User).filter(User.email == "editor@nexusai.com").first()
        if not editor_user:
            editor_user = User(
                email="editor@nexusai.com",
                hashed_password=get_password_hash("editorpassword123"),
                full_name="Lead Editor",
                role="editor"
            )
            db.add(editor_user)
            db.commit()
            db.refresh(editor_user)
            
        # 3. Seed personal workspace
        personal_ws = db.query(Workspace).filter(Workspace.name == "Nexus Personal Space").first()
        if not personal_ws:
            personal_ws = Workspace(
                name="Nexus Personal Space",
                owner_id=admin_user.id,
                members=[{"user_id": admin_user.id, "role": "admin"}]
            )
            db.add(personal_ws)
            db.commit()
            
    except Exception as e:
        print(f"Error seeding database: {e}")
    finally:
        db.close()

seed_database()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Enterprise Intelligence Workspace API Engine"
)

# Set CORS parameters
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify front-end domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API v1 Routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(workspaces.router, prefix=settings.API_V1_STR)
app.include_router(chat.router, prefix=settings.API_V1_STR)
app.include_router(docs.router, prefix=settings.API_V1_STR)
app.include_router(analytics.router, prefix=settings.API_V1_STR)
app.include_router(workflows.router, prefix=settings.API_V1_STR)
app.include_router(agents.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)

@app.get("/", tags=["health"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "mode": "Mock Simulation Fallbacks Active" if settings.MOCK_MODE else "Live Production"
    }
