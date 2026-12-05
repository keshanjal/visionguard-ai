import os
from PIL import Image, ImageDraw, ImageFilter

os.makedirs("sample_images", exist_ok=True)

def make_base_ui():
    img = Image.new("RGB", (800, 500), "#F8FAFC")
    d = ImageDraw.Draw(img)
    # Navbar
    d.rectangle([0, 0, 800, 60], fill="#1E293B")
    d.text((30, 22), "Dashboard   Analytics   Settings", fill="#FFFFFF")
    # Login Card
    d.rectangle([250, 120, 550, 380], fill="#FFFFFF", outline="#CBD5E1", width=2)
    d.rectangle([280, 170, 520, 210], outline="#94A3B8", width=2)
    d.text((290, 184), "Email Address", fill="#64748B")
    # Submit CTA Button
    d.rectangle([280, 250, 520, 295], fill="#2563EB")
    d.text((365, 266), "Sign In", fill="#FFFFFF")
    return img

# 1. Baseline UI
base = make_base_ui()
base.save("sample_images/01_baseline.png")

# 2. Minor rendering blur/noise (Should PASS — no false positive)
noisy = base.filter(ImageFilter.GaussianBlur(radius=0.4))
noisy.save("sample_images/02_minor_noise_pass.png")

# 3. Overlapping button defect (Should FAIL & box the shifted button)
broken_layout = make_base_ui()
d = ImageDraw.Draw(broken_layout)
d.rectangle([280, 250, 520, 295], fill="#FFFFFF")  # Erase original button
d.rectangle([280, 195, 520, 240], fill="#2563EB")  # Button overlaps Email input!
d.text((365, 210), "Sign In", fill="#FFFFFF")
broken_layout.save("sample_images/03_overlapping_button_fail.png")

# 4. Blank screen crash (Should FAIL & trigger CLIP blank-screen label)
blank = Image.new("RGB", (800, 500), "#FFFFFF")
blank.save("sample_images/04_blank_screen_fail.png")

print("Generated 4 test screenshots in ./sample_images/")