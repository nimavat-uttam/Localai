import os
import tempfile

tmp = tempfile.mkdtemp()
os.environ.update(SECRET_KEY="test-secret-" * 4, DATABASE_URL=f"sqlite:///{tmp}/t.db",
                  CHROMA_DIR=f"{tmp}/chroma", OLLAMA_URL="http://127.0.0.1:1")

import pytest
from fastapi.testclient import TestClient
from app.database import Base, engine
from app.main import app
from app.services import ollama


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def login(client):
    def make(email="a@example.com"):
        client.post("/auth/register", json={"email": email, "full_name": "A", "password": "password123"})
        r = client.post("/auth/login", data={"username": email, "password": "password123"})
        return {"Authorization": f"Bearer {r.json()['access_token']}"}
    return make


@pytest.fixture
def mock_ai(monkeypatch):
    monkeypatch.setattr(ollama, "chat", lambda messages: "mocked answer")
    monkeypatch.setattr(ollama, "embed", lambda texts: [[1.0, 0.0, 0.0] for _ in texts])
