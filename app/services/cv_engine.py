import cv2
import base64
import numpy as np
from typing import List, Dict

def _compute_ssim_opencv(gray1: np.ndarray, gray2: np.ndarray) -> tuple[float, np.ndarray]:
    """Compute Structural Similarity Index (SSIM) and diff map using pure OpenCV + NumPy."""
    C1 = (0.01 * 255) ** 2
    C2 = (0.03 * 255) ** 2

    img1 = gray1.astype(np.float64)
    img2 = gray2.astype(np.float64)

    mu1 = cv2.GaussianBlur(img1, (11, 11), 1.5)
    mu2 = cv2.GaussianBlur(img2, (11, 11), 1.5)

    mu1_sq = mu1 ** 2
    mu2_sq = mu2 ** 2
    mu1_mu2 = mu1 * mu2

    sigma1_sq = cv2.GaussianBlur(img1 ** 2, (11, 11), 1.5) - mu1_sq
    sigma2_sq = cv2.GaussianBlur(img2 ** 2, (11, 11), 1.5) - mu2_sq
    sigma12 = cv2.GaussianBlur(img1 * img2, (11, 11), 1.5) - mu1_mu2

    ssim_map = ((2 * mu1_mu2 + C1) * (2 * sigma12 + C2)) / (
        (mu1_sq + mu2_sq + C1) * (sigma1_sq + sigma2_sq + C2)
    )
    score = float(np.mean(ssim_map))
    diff = (np.clip(ssim_map, 0, 1) * 255).astype("uint8")
    return score, diff

def analyze_visual_diff(baseline_bytes: bytes, candidate_bytes: bytes, threshold: float = 0.95) -> Dict:
    img1 = cv2.imdecode(np.frombuffer(baseline_bytes, np.uint8), cv2.IMREAD_COLOR)
    img2 = cv2.imdecode(np.frombuffer(candidate_bytes, np.uint8), cv2.IMREAD_COLOR)

    if img1 is None or img2 is None:
        raise ValueError("Invalid image format provided.")

    if img1.shape != img2.shape:
        img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]))

    gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
    gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

    # Detect near-uniform blank/crashed candidate screens via pixel standard deviation
    candidate_std = float(np.std(gray2))
    is_blank_screen = candidate_std < 5.0

    score, diff = _compute_ssim_opencv(gray1, gray2)

    thresh = cv2.threshold(diff, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    annotated = img2.copy()
    boxes: List[Dict[str, int]] = []

    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if w > 15 and h > 15:
            boxes.append({"x": int(x), "y": int(y), "width": int(w), "height": int(h)})
            cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 0, 255), 2)

    _, buffer = cv2.imencode(".png", annotated)
    diff_b64 = base64.b64encode(buffer).decode("utf-8")

    return {
        "ssim_score": round(score, 4),
        "is_blank_screen": is_blank_screen,
        "regression_detected": bool(score < threshold or len(boxes) > 0 or is_blank_screen),
        "defect_count": len(boxes),
        "bounding_boxes": boxes,
        "diff_image_base64": diff_b64,
    }