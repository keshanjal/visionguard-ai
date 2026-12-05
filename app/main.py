from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.services.ai_classifier import SemanticClassifier

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load Hugging Face CLIP model once at startup
    app.state.ai_classifier = SemanticClassifier()
    yield
    # Clean up resources on shutdown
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

@app.get("/")
async def root():
    return {"message": "VisionGuard AI is running. Visit /docs for interactive Swagger UI."}