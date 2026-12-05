import os
import json
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Request, Depends
from fastapi.concurrency import run_in_threadpool
from pydantic import TypeAdapter, ValidationError
from sqlalchemy.orm import Session

from app.database import get_db, GoldenBaseline, BASELINE_DIR
from app.schemas import ComparisonResponse, BoundingBox, BaselineInfo, NamedComparisonResponse
from app.services.cv_engine import analyze_visual_diff

router = APIRouter()
_ignore_regions_adapter = TypeAdapter(List[BoundingBox])

def _parse_masks(ignore_regions: Optional[str]) -> List[dict]:
    if not ignore_regions or not ignore_regions.strip():
        return []
    try:
        raw_data = json.loads(ignore_regions)
        validated = _ignore_regions_adapter.validate_python(raw_data)
        return [box.model_dump() for box in validated]
    except (json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(status_code=422, detail=f"Invalid ignore_regions JSON: {exc}")

@router.get("/health")
async def health_check():
    return {"status": "healthy", "service": "VisionGuard AI"}

@router.post("/compare-ui", response_model=ComparisonResponse)
async def compare_ui_screenshots(
    request: Request,
    baseline: UploadFile = File(..., description="Expected baseline UI screenshot"),
    candidate: UploadFile = File(..., description="Actual build UI screenshot"),
    ignore_regions: Optional[str] = Form(None)
):
    if not baseline.content_type.startswith("image/") or not candidate.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Both files must be valid images.")

    parsed_masks = _parse_masks(ignore_regions)
    baseline_bytes = await baseline.read()
    candidate_bytes = await candidate.read()

    try:
        cv_result = await run_in_threadpool(analyze_visual_diff, baseline_bytes, candidate_bytes, parsed_masks)
        ai_engine = request.app.state.ai_classifier
        label, confidence = await run_in_threadpool(ai_engine.classify_screenshot, candidate_bytes)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    return ComparisonResponse(**cv_result, ai_semantic_label=label, ai_confidence=confidence)

@router.post("/baselines/approve", response_model=BaselineInfo)
async def approve_golden_baseline(
    screen_name: str = Form(..., description="Unique screen identifier, e.g. login_page"),
    viewport: str = Form("desktop", description="Viewport tag, e.g. desktop or mobile"),
    branch: str = Form("main", description="Git branch name"),
    approved_by: str = Form("qa-engineer"),
    default_ignore_regions: Optional[str] = Form("[]"),
    screenshot: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not screenshot.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded baseline must be an image.")

    parsed_masks = _parse_masks(default_ignore_regions)
    img_bytes = await screenshot.read()

    safe_name = f"{branch}_{viewport}_{screen_name}".replace("/", "_").replace(" ", "_")
    file_path = os.path.join(BASELINE_DIR, f"{safe_name}.png")
    with open(file_path, "wb") as f:
        f.write(img_bytes)

    record = db.query(GoldenBaseline).filter_by(
        screen_name=screen_name, viewport=viewport, branch=branch
    ).first()

    if record:
        record.image_path = file_path
        record.default_ignore_regions = json.dumps(parsed_masks)
        record.approved_by = approved_by
        record.updated_at = datetime.now(timezone.utc)
    else:
        record = GoldenBaseline(
            screen_name=screen_name,
            viewport=viewport,
            branch=branch,
            image_path=file_path,
            default_ignore_regions=json.dumps(parsed_masks),
            approved_by=approved_by
        )
        db.add(record)

    db.commit()
    db.refresh(record)

    return BaselineInfo(
        id=record.id,
        screen_name=record.screen_name,
        viewport=record.viewport,
        branch=record.branch,
        approved_by=record.approved_by,
        default_ignore_regions=json.loads(record.default_ignore_regions)
    )

@router.get("/baselines", response_model=List[BaselineInfo])
async def list_golden_baselines(db: Session = Depends(get_db)):
    records = db.query(GoldenBaseline).order_by(GoldenBaseline.updated_at.desc()).all()
    return [
        BaselineInfo(
            id=r.id,
            screen_name=r.screen_name,
            viewport=r.viewport,
            branch=r.branch,
            approved_by=r.approved_by,
            default_ignore_regions=json.loads(r.default_ignore_regions)
        )
        for r in records
    ]

@router.post("/compare-by-name", response_model=NamedComparisonResponse)
async def compare_against_named_baseline(
    request: Request,
    screen_name: str = Form(...),
    viewport: str = Form("desktop"),
    branch: str = Form("main"),
    auto_create_baseline: bool = Form(True, description="Automatically save candidate as baseline if none exists"),
    ignore_regions: Optional[str] = Form(None, description="Optional runtime masks merged with saved baseline masks"),
    candidate: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not candidate.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Candidate must be an image.")

    candidate_bytes = await candidate.read()
    runtime_masks = _parse_masks(ignore_regions)

    record = db.query(GoldenBaseline).filter_by(
        screen_name=screen_name, viewport=viewport, branch=branch
    ).first()

    # Fallback to 'main' branch baseline if feature branch has no override yet
    if not record and branch != "main":
        record = db.query(GoldenBaseline).filter_by(
            screen_name=screen_name, viewport=viewport, branch="main"
        ).first()

    if not record:
        if not auto_create_baseline:
            raise HTTPException(status_code=404, detail=f"No baseline found for '{screen_name}' ({viewport}/{branch}).")

        safe_name = f"{branch}_{viewport}_{screen_name}".replace("/", "_").replace(" ", "_")
        file_path = os.path.join(BASELINE_DIR, f"{safe_name}.png")
        with open(file_path, "wb") as f:
            f.write(candidate_bytes)

        record = GoldenBaseline(
            screen_name=screen_name,
            viewport=viewport,
            branch=branch,
            image_path=file_path,
            default_ignore_regions=json.dumps(runtime_masks),
            approved_by="auto-init"
        )
        db.add(record)
        db.commit()

        cv_result = await run_in_threadpool(analyze_visual_diff, candidate_bytes, candidate_bytes, runtime_masks)
        ai_engine = request.app.state.ai_classifier
        label, confidence = await run_in_threadpool(ai_engine.classify_screenshot, candidate_bytes)

        return NamedComparisonResponse(
            **cv_result,
            ai_semantic_label=label,
            ai_confidence=confidence,
            screen_name=screen_name,
            viewport=viewport,
            branch=branch,
            baseline_created=True
        )

    with open(record.image_path, "rb") as f:
        baseline_bytes = f.read()

    # Merge saved baseline masks + runtime masks
    combined_masks = json.loads(record.default_ignore_regions) + runtime_masks

    cv_result = await run_in_threadpool(analyze_visual_diff, baseline_bytes, candidate_bytes, combined_masks)
    ai_engine = request.app.state.ai_classifier
    label, confidence = await run_in_threadpool(ai_engine.classify_screenshot, candidate_bytes)

    return NamedComparisonResponse(
        **cv_result,
        ai_semantic_label=label,
        ai_confidence=confidence,
        screen_name=screen_name,
        viewport=viewport,
        branch=branch,
        baseline_created=False
    )