from sdk.visionguard_client import assert_visual_match, VisualRegressionError

with open("sample_images/01_baseline.png", "rb") as f:
    baseline_bytes = f.read()

with open("sample_images/03_overlapping_button_fail.png", "rb") as f:
    broken_bytes = f.read()

# Run 1: First run auto-creates the golden baseline for "login_card"
res1 = assert_visual_match(baseline_bytes, screen_name="login_card", viewport="desktop")
print("Run 1 (Baseline Init):", res1["baseline_created"], "SSIM:", res1["ssim_score"])

# Run 2: Broken candidate triggers VisualRegressionError & saves DIFF_desktop_login_card.png
try:
    assert_visual_match(broken_bytes, screen_name="login_card", viewport="desktop")
except VisualRegressionError as err:
    print("\nRun 2 Caught Regression:\n", err)