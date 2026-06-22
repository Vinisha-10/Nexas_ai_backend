import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings

client = TestClient(app)

def test_health_check():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == settings.PROJECT_NAME

def test_unauthorized_chat():
    # Chatting without auth token should return 401
    response = client.get(f"{settings.API_V1_STR}/chat/conversations")
    assert response.status_code == 401

def test_auth_registration_validation():
    # Sending missing parameter body should return 422
    response = client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": "invalid_test_email"}
    )
    assert response.status_code == 422
