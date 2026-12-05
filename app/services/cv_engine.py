import cv2
import base64
import numpy as np
from typing import List, Dict, Optional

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

def analyze_visual_diff(
    baseline_bytes: bytes,
    candidate_bytes: bytes,
    ignore_regions: Optional[List[Dict[str, int]]] = None,
    threshold: float = 0.95
) -> Dict:
    img1 = cv2.imdecode(np.frombuffer(baseline_bytes, np.uint8), cv2.IMREAD_COLOR)
    img2 = cv2.imdecode(np.frombuffer(candidate_bytes, np.uint8), cv2.IMREAD_COLOR)

    if img1 is None or img2 is None:
        raise ValueError("Invalid image format provided.")

    if img1.shape != img2.shape:
        img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]))

    img_h, img_w = img1.shape[:2]
    gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
    gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

    # Detect near-uniform blank/crashed candidate screens via pixel standard deviation
    candidate_std = float(np.std(gray2))
    is_blank_screen = candidate_std < 5.0

    # Apply dynamic region masks to neutralize ignored zones on both images before SSIM
    annotated = img2.copy()
    valid_masks = 0
    if ignore_regions:
        for region in ignore_regions:
            x1 = max(0, min(int(region["x"]), img_w))
            y1 = max(0, min(int(region["y"]), img_h))
            x2 = max(0, min(int(region["x"] + region["width"]), img_w))
            y2 = max(0, min(int(region["y"] + region["height"]), img_h))

            if x2 > x1 and y2 > y1:
                gray1[y1:y2, x1:x2] = 128
                gray2[y1:y2, x1:x2] = 128
                # Draw blue outline on annotated image to indicate an ignored dynamic zone
                cv2.rectangle(annotated, (x1, y1), (x2, y2), (255, 140, 0), 2)
                valid_masks += 1

    score, diff = _compute_ssim_opencv(gray1, gray2)

    # Flag genuine structural regressions (local SSIM < 0.70 -> pixel value < 180)
    thresh = cv2.threshold(diff, 180, 255, cv2.THRESH_BINARY_INV)[1]

    # Erode 1-2px anti-aliasing / blur edge rings while preserving solid UI defects
    kernel = np.ones((3, 3), np.uint8)
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)

    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    boxes: List[Dict[str, int]] = []
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if w > 15 and h > 15 and cv2.contourArea(c) > 250:
            boxes.append({"x": int(x), "y": int(y), "width": int(w), "height": int(h)})
            # Draw red outline around real UI regressions
            cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 0, 255), 2)

    _, buffer = cv2.imencode(".png", annotated)
    diff_b64 = base64.b64encode(buffer).decode("utf-8")

    return {
        "ssim_score": round(score, 4),
        "is_blank_screen": is_blank_screen,
        "regression_detected": bool(score < threshold or len(boxes) > 0 or is_blank_screen),
        "defect_count": len(boxes),
        "ignored_regions_count": valid_masks,
        "bounding_boxes": boxes,
        "diff_image_base64": diff_b64,
    }