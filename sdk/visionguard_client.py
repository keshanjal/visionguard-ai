import os
import json
import base64
import httpx
from typing import List, Dict, Optional

class VisualRegressionError(AssertionError):
    """Raised when VisionGuard AI detects an unapproved UI regression."""
    pass

def assert_visual_match(
    screenshot_bytes: bytes,
    screen_name: str,
    viewport: str = "desktop",
    branch: str = "main",
    ignore_regions: Optional[List[Dict[str, int]]] = None,
    api_url: str = "http://127.0.0.1:8000",
    auto_create_baseline: bool = True,
    failure_output_dir: str = "visual_failures"
) -> dict:
    """
    Drop-in visual assertion for Playwright, Appium, or Selenium tests.
    Usage with Playwright:
        assert_visual_match(page.screenshot(), screen_name="checkout_modal")
    Usage with Appium:
        assert_visual_match(driver.get_screenshot_as_png(), screen_name="home_feed", viewport="android")
    """
    data = {
        "screen_name": screen_name,
        "viewport": viewport,
        "branch": branch,
        "auto_create_baseline": str(auto_create_baseline).lower(),
    }
    if ignore_regions:
        data["ignore_regions"] = json.dumps(ignore_regions)

    files = {"candidate": (f"{screen_name}.png", screenshot_bytes, "image/png")}

    with httpx.Client(timeout=30.0) as client:
        response = client.post(f"{api_url}/api/v1/compare-by-name", data=data, files=files)
        response.raise_for_status()
        result = response.json()

    if result["regression_detected"]:
        os.makedirs(failure_output_dir, exist_ok=True)
        diff_path = os.path.join(failure_output_dir, f"DIFF_{viewport}_{screen_name}.png")
        with open(diff_path, "wb") as f:
            f.write(base64.b64decode(result["diff_image_base64"]))

        raise VisualRegressionError(
            f"[VisionGuard AI] Visual regression on '{screen_name}' ({viewport}/{branch})!\n"
            f"  - SSIM Score: {result['ssim_score']} (Blank Screen: {result['is_blank_screen']})\n"
            f"  - Defects Found: {result['defect_count']} | Boxes: {result['bounding_boxes']}\n"
            f"  - CLIP AI Triage: {result['ai_semantic_label']} ({result['ai_confidence']})\n"
            f"  - Annotated Diff Saved: {diff_path}"
        )

    return result