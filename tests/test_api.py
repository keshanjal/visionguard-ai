import io
import numpy as np
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app

def _create_dummy_png(color=(255, 255, 255)) -> bytes:
    img = Image.new("RGB", (200, 200), color=color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

def test_health_endpoint():
    with TestClient(app) as client:
        res = client.get("/api/v1/health")
        assert res.status_code == 200
        assert res.json()["status"] == "healthy"

def test_compare_identical_images():
    img_bytes = _create_dummy_png((100, 150, 200))
    with TestClient(app) as client:
        files = {
            "baseline": ("base.png", img_bytes, "image/png"),
            "candidate": ("cand.png", img_bytes, "image/png"),
        }
        res = client.post("/api/v1/compare-ui", files=files)
        assert res.status_code == 200
        data = res.json()
        assert data["ssim_score"] == 1.0
        assert data["regression_detected"] is False
        assert data["defect_count"] == 0