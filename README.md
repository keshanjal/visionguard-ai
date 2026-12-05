# 🛡️ VisionGuard AI — Automated Visual Regression & UI Defect Detection Platform

![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-ASGI-009688?logo=fastapi&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-SSIM%20%26%20Contours-5C3EE8?logo=opencv&logoColor=white)
![HuggingFace](https://img.shields.io/badge/Hugging%20Face-CLIP%20Zero--Shot-FFD21E?logo=huggingface&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-Baseline%20Registry-003B57?logo=sqlite&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-Automated%20Suite-0A9EDC?logo=pytest&logoColor=white)

**VisionGuard AI** is a zero-cost, self-hosted visual regression testing platform built with **Python, FastAPI, OpenCV, Hugging Face CLIP, and SQLite**. It catches CSS layout shifts, overlapping elements, missing assets, and blank crash screens that routinely pass traditional DOM-based functional tests (Playwright, Selenium, Appium)—without requiring recurring commercial SaaS fees.

[![VisionGuard AI CI](https://github.com/keshanjal/visionguard-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/keshanjal/visionguard-ai/actions/workflows/ci.yml)

---

## ✨ Key Capabilities

* **Noise-Tolerant Structural Diffing (OpenCV + NumPy SSIM):** Computes Structural Similarity Index (SSIM) using Gaussian sliding windows, Otsu thresholding, and contour filtering (`>15x15 px`) to eliminate false positives caused by font anti-aliasing or minor compression noise.
* **Dynamic Region Masking (`ignore_regions`):** Neutralizes volatile UI zones (live clocks, rotating banners, user avatars, ad slots) prior to SSIM computation, drawing blue overlays on masked areas and red bounding boxes on genuine defects.
* **Blank-Screen Crash Detection:** Evaluates candidate pixel standard deviation (`np.std`) to immediately flag blank white/black render crashes even on whitespace-heavy layouts.
* **AI Semantic Triage (Hugging Face CLIP):** Runs zero-shot vision-language classification (`openai/clip-vit-base-patch32`) to distinguish broken layouts and missing assets from clean UI states.
* **Interactive Visual Reviewer (`/review`):** Zero-dependency HTML/CSS/JS web dashboard featuring a 3-pane visual diff viewer, **drag-to-draw ignore mask generator**, and an **onion-skin opacity slider** (`0%–100%`) for inspecting pixel-level shifts.
* **Git-Aware SQLite Golden Baseline Registry:** Stores and versions approved golden baselines alongside per-screen default ignore masks across `(screen_name, viewport, branch)` combinations.
* **Drop-In CI/CD Python SDK (`assert_visual_match`):** Integrates directly into Playwright, Appium, or Pytest suites in a single line of code, automatically saving annotated failure PNGs to `visual_failures/` when regressions occur.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph Client ["CI/CD Test Suite & QA Reviewers"]
        SDK["Python SDK<br/>assert_visual_match()"]
        UI["Interactive Web Reviewer<br/>GET /review"]
        SWAGGER["OpenAPI Swagger Docs<br/>GET /docs"]
    end

    subgraph API ["FastAPI ASGI Backend"]
        ROUTES["REST Endpoints<br/>/compare-ui | /compare-by-name | /baselines/approve"]
        THREAD["Async Threadpool<br/>run_in_threadpool()"]
    end

    subgraph Core ["Vision, AI & Persistence Engines"]
        CV["OpenCV + NumPy Engine<br/>• Clamp & Apply Ignore Masks<br/>• Blank-Screen StdDev Check<br/>• Gaussian SSIM + Morphological Contours"]
        AI["Hugging Face CLIP<br/>Zero-Shot Semantic Triage"]
        DB["SQLite + SQLAlchemy<br/>Golden Baselines & Default Masks"]
    end

    SDK -->|"Multipart PNG + screen_name"| ROUTES
    UI -->|"PNGs + Drawn ignore_regions JSON"| ROUTES
    SWAGGER --> ROUTES

    ROUTES <-->|"Fetch / Save Baseline & Masks"| DB
    ROUTES --> THREAD
    THREAD --> CV
    THREAD --> AI

    CV -->|"SSIM Score, Boxes, Annotated PNG"| ROUTES
    AI -->|"Semantic Label & Confidence"| ROUTES
    ROUTES -->|"JSON Response / VisualRegressionError"| Client
```

---

## 📂 Project Structure

```text
visionguard-ai/
├── .github/
│   └── workflows/
│       └── ci.yml               # GitHub Actions automated Pytest CI pipeline
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app initialization, lifespan & /review mount
│   ├── database.py              # SQLite engine, GoldenBaseline ORM & storage setup
│   ├── schemas.py               # Pydantic v2 validation models
│   ├── ui_reviewer.py           # Self-contained HTML/JS visual diff & mask drawer UI
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py            # /health, /compare-ui, /baselines/approve, /compare-by-name
│   └── services/
│       ├── __init__.py
│       ├── cv_engine.py         # OpenCV SSIM, dynamic region masking & contour boxing
│       └── ai_classifier.py     # Hugging Face CLIP semantic anomaly triage
├── sdk/
│   └── visionguard_client.py    # Drop-in assert_visual_match() helper for Playwright/Appium
├── tests/
│   ├── __init__.py
│   └── test_api.py              # Isolated Pytest integration & SDK test suite
├── generate_samples.py          # Synthetic UI test image generator
├── requirements.txt             # Lightweight CPU-friendly dependencies
└── README.md
```

---

************Quickstart & Local Setup***************

1. Clone & Create Virtual Environment

git clone [https://github.com/keshanjal/visionguard-ai.git](https://github.com/keshanjal/visionguard-ai.git)
cd visionguard-ai

python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate


2. Install Dependencies

python -m pip install --upgrade pip
pip install -r requirements.txt


3. Configure Environment Variables (Optional)
To enable live Hugging Face CLIP inference via InferenceClient, set your free Hugging Face Read token (if omitted, the API gracefully falls back to pure OpenCV diffing):


# Windows PowerShell:
$env:HF_TOKEN="hf_your_read_token_here"

# macOS / Linux:
export HF_TOKEN="hf_your_read_token_here"

4. Start the FastAPI Server

uvicorn app.main:app --reload

**Interactive Visual Reviewer: http://127.0.0.1:8000/review

Swagger API Documentation: http://127.0.0.1:8000/docs**



********Interactive /review Dashboard Features**********

Navigate to http://127.0.0.1:8000/review to inspect visual diffs without touching raw Base64 strings:

Drag-to-Draw Dynamic Ignore Masks: Click and drag directly across the Baseline pane to draw cyan mask boxes over dynamic UI regions. Coordinates automatically scale from viewport pixels to natural image resolution (naturalWidth / rect.width) and populate ignore_regions.

3-Pane Annotated Diff View: Displays Baseline, Candidate Build, and Annotated Diff side-by-side—highlighting genuine layout regressions in red and masked dynamic zones in blue.

Onion-Skin Opacity Slider: Switch tabs to overlay Candidate onto Baseline and scrub opacity from 0% to 100% to spot subtle 1–2px font or padding shifts.



*******🔌 CI/CD SDK Usage (assert_visual_match)********

Integrate VisionGuard AI into Playwright, Appium, or Selenium test suites using sdk/visionguard_client.py:

from playwright.sync_api import sync_playwright
from sdk.visionguard_client import assert_visual_match

def test_checkout_modal_visual_regression():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto("[https://your-app.example.com/checkout](https://your-app.example.com/checkout)")

        # 1st run auto-registers the golden baseline; subsequent runs compare against it.
        # On failure, raises VisualRegressionError and saves annotated PNG to visual_failures/
        assert_visual_match(
            screenshot_bytes=page.screenshot(),
            screen_name="checkout_modal",
            viewport="desktop-1280x720",
            branch="main",
            ignore_regions=[{"x": 1100, "y": 20, "width": 140, "height": 40}],
        )
        browser.close()




*********📡 Core REST API Endpoints**********

Method, Endpoint, Description

GET/api/v1/healthService health check
POST/api/v1/compare-uiDirect stateless comparison of baseline + candidate PNGs with optional ignore_regions JSON
POST/api/v1/baselines/approveSaves or updates an approved golden baseline & default masks in SQLite
GET/api/v1/baselinesLists all stored golden baselines across screens, viewports, and branches
POST/api/v1/compare-by-nameCompares a candidate screenshot against a stored golden baseline (supports branch fallback to main)



******Example curl Request******

curl -X POST "[http://127.0.0.1:8000/api/v1/compare-ui](http://127.0.0.1:8000/api/v1/compare-ui)" \
  -F "baseline=@sample_images/01_baseline.png" \
  -F "candidate=@sample_images/03_overlapping_button_fail.png" \
  -F 'ignore_regions=[{"x": 275, "y": 190, "width": 250, "height": 110}]'



*********** 🧪 Running Automated Tests***********
Generate sample test images and run the isolated pytest suite (uses tmp_path SQLite databases and mocked CLIP responses for fast offline execution):


python generate_samples.py
pytest -v



****************QA Verification Matrix**************
Test Case, Scenario, Expected Result
TC-01- Identical baseline & candidatessim_score: 1.0, regression_detected: false
TC-02- Subtle Gaussian blur / compression noisessim_score >= 0.95, regression_detected: false (zero false positives)
TC-03- Overlapping CTA button layout shiftregression_detected: true, red bounding box around shifted button
TC-04- Masked dynamic region (ignore_regions)ignored_regions_count: 1, ssim_score: 1.0, blue overlay box
TC-05- Blank white render crashis_blank_screen: true, regression_detected: true
TC-06- Named baseline approval & SDK failure artifactSaves DIFF_<viewport>_<screen>.png and raises VisualRegressionError