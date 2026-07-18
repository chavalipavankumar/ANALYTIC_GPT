# backend/main.py
import sys
import os
from contextlib import asynccontextmanager

# Allow ai_engine imports from project root
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import init_db
from backend.routes import router

# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise the database when the server starts."""
    init_db()
    yield

# ── App Setup ────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Analytics GPT API",
    description="RAG-powered AI system for querying PDF reports via Gemini + FAISS.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # In production, restrict to your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ────────────────────────────────────────────────────────────────────

# Include the modular router (all /api/* routes live in routes.py)
app.include_router(router)

# Health check at root
@app.get("/")
def health_check():
    return {"status": "success", "message": "Analytics GPT Backend is running!"}