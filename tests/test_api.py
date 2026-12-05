import io
import json
import pytest
from PIL import Image, ImageDraw, ImageFilter
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.database as db_module
import app.api.routes as routes_module
from app.main import app
from sdk.visionguard_client import assert_visual_match, VisualRegressionError


# ---------------------------------------------------------------------------
# Image Helpers (Synthetic UI Fixtures)
# ---------------------------------------------------------------------------
def _make_ui_png(shift_button: bool = False, blur: bool = False) -> bytes:
    """Generates a deterministic synthetic login UI screenshot."""
    img = Image.new("RGB", (600, 400), "#F8FAFC")
    draw = ImageDraw.Draw(img)

    # Header bar
    draw.rectangle([0, 0, 600, 50], fill="#1E293B")
    # Card container
    draw.rectangle([150, 90, 450, 320], fill="#FFFFFF", outline="#CBD5E1", width=2)
    # Input field
    draw.rectangle([180, 130, 420, 165], outline="#94A3B8", width=2)

    # CTA Button (normal position vs shifted/overlapping regression)
    if not shift_button:
        draw.rectangle([180, 210, 420, 250], fill="#2563EB")
    else:
        draw.rectangle([180, 150, 420, 190], fill="#2563EB")

    if blur:
        img = img.filter(ImageFilter.GaussianBlur(radius=0.4))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_blank_png() -> bytes:
    """Generates a near-uniform white blank crash screen."""
    img = Image.new("RGB", (600, 400), "#FFFFFF")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Pytest Fixtures (Isolated DB, Storage, and Fast Mocked CLIP Classifier)
# ---------------------------------------------------------------------------
@pytest.fixture()
def client(tmp_path, monkeypatch):
    # 1. Isolate SQLite database & baseline storage per test function
    test_db_path = tmp_path / "test_visionguard.db"
    test_baseline_dir = tmp_path / "baselines_store"
    test_baseline_dir.mkdir(parents=True, exist_ok=True)

    test_engine = create_engine(
        f"sqlite:///{test_db_path}", connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    db_module.Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(db_module, "engine", test_engine)
    monkeypatch.setattr(db_module, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(db_module, "BASELINE_DIR", str(test_baseline_dir))
    monkeypatch.setattr(routes_module, "BASELINE_DIR", str(test_baseline_dir))

    # 2. Patch SemanticClassifier BEFORE TestClient triggers FastAPI lifespan startup
    class FakeClassifier:
        def classify_screenshot(self, image_bytes: bytes):
            return "clean mobile or web user interface", 0.94

    monkeypatch.setattr("app.main.SemanticClassifier", FakeClassifier)
    app.dependency_overrides[db_module.get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# 1. Core Health & /review UI Route Tests
# ---------------------------------------------------------------------------
def test_health_and_review_routes(client):
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"

    review_page = client.get("/review")
    assert review_page.status_code == 200
    assert "VisionGuard AI" in review_page.text


# ---------------------------------------------------------------------------
# 2. /compare-ui Endpoint Tests (Match, Noise, Regression, Blank, Validation)
# ---------------------------------------------------------------------------
def test_compare_ui_exact_match(client):
    baseline = _make_ui_png()
    res = client.post(
        "/api/v1/compare-ui",
        files={
            "baseline": ("base.png", baseline, "image/png"),
            "candidate": ("cand.png", baseline, "image/png"),
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["ssim_score"] == 1.0
    assert data["regression_detected"] is False
    assert data["is_blank_screen"] is False
    assert data["defect_count"] == 0


def test_compare_ui_minor_noise_tolerance(client):
    baseline = _make_ui_png(blur=False)
    noisy_candidate = _make_ui_png(blur=True)

    res = client.post(
        "/api/v1/compare-ui",
        files={
            "baseline": ("base.png", baseline, "image/png"),
            "candidate": ("noisy.png", noisy_candidate, "image/png"),
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["ssim_score"] >= 0.95
    assert data["regression_detected"] is False


def test_compare_ui_detects_overlapping_button_regression(client):
    baseline = _make_ui_png(shift_button=False)
    broken = _make_ui_png(shift_button=True)

    res = client.post(
        "/api/v1/compare-ui",
        files={
            "baseline": ("base.png", baseline, "image/png"),
            "candidate": ("broken.png", broken, "image/png"),
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["regression_detected"] is True
    assert data["defect_count"] >= 1
    assert len(data["bounding_boxes"]) >= 1
    assert len(data["diff_image_base64"]) > 100


def test_compare_ui_detects_blank_crash_screen(client):
    baseline = _make_ui_png()
    blank = _make_blank_png()

    res = client.post(
        "/api/v1/compare-ui",
        files={
            "baseline": ("base.png", baseline, "image/png"),
            "candidate": ("blank.png", blank, "image/png"),
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_blank_screen"] is True
    assert data["regression_detected"] is True


def test_compare_ui_rejects_non_image_upload(client):
    res = client.post(
        "/api/v1/compare-ui",
        files={
            "baseline": ("notes.txt", b"not an image", "text/plain"),
            "candidate": ("base.png", _make_ui_png(), "image/png"),
        },
    )
    assert res.status_code == 400


# ---------------------------------------------------------------------------
# 3. Dynamic Region Masking (ignore_regions) Tests
# ---------------------------------------------------------------------------
def test_ignore_regions_masks_dynamic_area(client):
    baseline = _make_ui_png(shift_button=False)
    shifted = _make_ui_png(shift_button=True)

    # Mask covers both original button (y=210..250) and shifted button (y=150..190)
    masks = json.dumps([{"x": 175, "y": 145, "width": 250, "height": 110}])

    res = client.post(
        "/api/v1/compare-ui",
        data={"ignore_regions": masks},
        files={
            "baseline": ("base.png", baseline, "image/png"),
            "candidate": ("shifted.png", shifted, "image/png"),
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["ignored_regions_count"] == 1
    assert data["ssim_score"] == 1.0
    assert data["regression_detected"] is False


def test_ignore_regions_invalid_json_returns_422(client):
    img = _make_ui_png()
    res = client.post(
        "/api/v1/compare-ui",
        data={"ignore_regions": "{bad-json"},
        files={
            "baseline": ("base.png", img, "image/png"),
            "candidate": ("cand.png", img, "image/png"),
        },
    )
    assert res.status_code == 422


# ---------------------------------------------------------------------------
# 4. Golden Baseline Storage (/baselines/approve & /compare-by-name) Tests
# ---------------------------------------------------------------------------
def test_approve_baseline_and_compare_by_name(client):
    baseline = _make_ui_png(shift_button=False)
    shifted = _make_ui_png(shift_button=True)

    # Approve golden baseline with a saved default mask over the dynamic button zone
    saved_masks = json.dumps([{"x": 175, "y": 145, "width": 250, "height": 110}])
    approve_res = client.post(
        "/api/v1/baselines/approve",
        data={
            "screen_name": "login_modal",
            "viewport": "desktop",
            "branch": "main",
            "approved_by": "anjal",
            "default_ignore_regions": saved_masks,
        },
        files={"screenshot": ("golden.png", baseline, "image/png")},
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["screen_name"] == "login_modal"

    # Verify /baselines lists the stored record
    list_res = client.get("/api/v1/baselines")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    # Compare shifted candidate on a feature branch (falls back to 'main' baseline + saved mask)
    cmp_res = client.post(
        "/api/v1/compare-by-name",
        data={
            "screen_name": "login_modal",
            "viewport": "desktop",
            "branch": "feat/new-auth",
            "auto_create_baseline": "false",
        },
        files={"candidate": ("cand.png", shifted, "image/png")},
    )
    assert cmp_res.status_code == 200
    cmp_data = cmp_res.json()
    assert cmp_data["baseline_created"] is False
    assert cmp_data["ignored_regions_count"] == 1
    assert cmp_data["regression_detected"] is False


# ---------------------------------------------------------------------------
# 5. Python SDK assert_visual_match() End-to-End Integration Test
# ---------------------------------------------------------------------------
def test_sdk_assert_visual_match_workflow(client, tmp_path, monkeypatch):
    """Routes httpx.Client inside sdk.visionguard_client to FastAPI's in-memory TestClient."""
    import httpx
    import sdk.visionguard_client as sdk_module

    # Bridge SDK's httpx.Client calls directly into the ASGI app without needing a live TCP port
    class InMemoryHttpxClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url, data=None, files=None):
            path = url.replace("http://127.0.0.1:8000", "")
            return client.post(path, data=data, files=files)

    monkeypatch.setattr(sdk_module.httpx, "Client", InMemoryHttpxClient)

    baseline = _make_ui_png(shift_button=False)
    broken = _make_ui_png(shift_button=True)
    failures_dir = tmp_path / "visual_failures"

    # Step 1: First call auto-creates golden baseline and passes
    first_result = assert_visual_match(
        screenshot_bytes=baseline,
        screen_name="checkout_card",
        viewport="mobile",
        failure_output_dir=str(failures_dir),
    )
    assert first_result["baseline_created"] is True
    assert first_result["regression_detected"] is False

    # Step 2: Second call with shifted button raises VisualRegressionError and saves diff PNG
    with pytest.raises(VisualRegressionError) as exc_info:
        assert_visual_match(
            screenshot_bytes=broken,
            screen_name="checkout_card",
            viewport="mobile",
            failure_output_dir=str(failures_dir),
        )

    assert "checkout_card" in str(exc_info.value)
    saved_diff = failures_dir / "DIFF_mobile_checkout_card.png"
    assert saved_diff.exists()
    assert saved_diff.stat().st_size > 0