from fastapi import APIRouter, UploadFile, File, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from app.schemas import ComparisonResponse
from app.services.cv_engine import analyze_visual_diff

router = APIRouter()

@router.get("/health")
async def health_check():
    return {"status": "healthy", "service": "VisionGuard AI"}

@router.post("/compare-ui", response_model=ComparisonResponse)
async def compare_ui_screenshots(
    request: Request,
    baseline: UploadFile = File(..., description="Expected baseline UI screenshot"),
    candidate: UploadFile = File(..., description="Actual build UI screenshot")
):
    if not baseline.content_type.startswith("image/") or not candidate.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Both files must be valid images.")

    baseline_bytes = await baseline.read()
    candidate_bytes = await candidate.read()

    try:
        # Offload CPU-heavy OpenCV and PyTorch inference to threadpool
        cv_result = await run_in_threadpool(analyze_visual_diff, baseline_bytes, candidate_bytes)
        ai_engine = request.app.state.ai_classifier
        label, confidence = await run_in_threadpool(ai_engine.classify_screenshot, candidate_bytes)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    return ComparisonResponse(
        **cv_result,
        ai_semantic_label=label,
        ai_confidence=confidence
    )