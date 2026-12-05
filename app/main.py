from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from app.api.routes import router
from app.services.ai_classifier import SemanticClassifier
from app.ui_reviewer import REVIEW_HTML
from app.database import init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    app.state.ai_classifier = SemanticClassifier()
    yield
    del app.state.ai_classifier

app = FastAPI(
    title="VisionGuard AI — Visual Regression & UI Defect API",
    description="Automated UI regression engine combining OpenCV SSIM diffing with Hugging Face CLIP semantic classification.",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")

@app.get("/review", response_class=HTMLResponse, include_in_schema=False)
async def visual_review_dashboard():
    return REVIEW_HTML

@app.get("/")
async def root():
    return {
        "message": "VisionGuard AI is running.",
        "interactive_reviewer": "/review",
        "swagger_docs": "/docs"
    }