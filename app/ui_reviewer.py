REVIEW_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>VisionGuard AI — Interactive Visual Diff & Mask Reviewer</title>
  <style>
    :root {
      --bg: #0f172a;
      --panel: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --primary: #3b82f6;
      --primary-hover: #2563eb;
      --danger: #ef4444;
      --success: #22c55e;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }
    body { background: var(--bg); color: var(--text); padding: 20px; line-height: 1.5; }
    header { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border); padding-bottom: 14px; margin-bottom: 20px; }
    header h1 { font-size: 1.35rem; font-weight: 700; }
    header span { font-size: 0.85rem; color: var(--muted); }
    .controls { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; background: var(--panel); padding: 16px; border-radius: 10px; border: 1px solid var(--border); margin-bottom: 20px; }
    .control-group { display: flex; flex-direction: column; gap: 6px; }
    label { font-size: 0.85rem; font-weight: 600; color: var(--muted); }
    input[type="file"] { background: var(--bg); border: 1px solid var(--border); padding: 8px; border-radius: 6px; color: var(--text); font-size: 0.85rem; }
    .btn-row { display: flex; gap: 10px; align-items: flex-end; flex-wrap: wrap; }
    button { padding: 10px 16px; border: none; border-radius: 6px; font-weight: 600; cursor: pointer; font-size: 0.9rem; transition: 0.15s; }
    .btn-primary { background: var(--primary); color: white; }
    .btn-primary:hover { background: var(--primary-hover); }
    .btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-secondary { background: var(--border); color: var(--text); }
    .btn-secondary:hover { background: #475569; }
    .metrics { display: none; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin-bottom: 20px; }
    .metric-card { background: var(--panel); border: 1px solid var(--border); padding: 12px 16px; border-radius: 8px; }
    .metric-card .label { font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
    .metric-card .value { font-size: 1.25rem; font-weight: 700; margin-top: 4px; }
    .badge-pass { color: var(--success); }
    .badge-fail { color: var(--danger); }
    .tabs { display: flex; gap: 10px; margin-bottom: 14px; }
    .tab-btn { background: var(--panel); color: var(--muted); border: 1px solid var(--border); }
    .tab-btn.active { background: var(--primary); color: white; border-color: var(--primary); }
    .grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; }
    .pane { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 12px; }
    .pane h3 { font-size: 0.9rem; color: var(--muted); margin-bottom: 10px; display: flex; justify-content: space-between; }
    .canvas-wrap { position: relative; display: block; width: 100%; min-height: 180px; background: var(--bg); border: 1px dashed var(--border); border-radius: 6px; cursor: crosshair; user-select: none; overflow: hidden; }
    .canvas-wrap.has-img { border-style: solid; min-height: auto; }
    .canvas-wrap img { width: 100%; height: auto; display: none; border-radius: 6px; }
    .canvas-wrap.has-img img { display: block; }
    .placeholder-txt { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; color: var(--muted); font-size: 0.85rem; pointer-events: none; }
    .canvas-wrap.has-img .placeholder-txt { display: none; }
    .mask-box { position: absolute; border: 2px dashed #38bdf8; background: rgba(56, 189, 248, 0.22); pointer-events: none; }
    .onion-box { display: none; background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 16px; }
    .slider-bar { display: flex; align-items: center; gap: 14px; margin-bottom: 14px; }
    .slider-bar input[type="range"] { flex: 1; }
    .onion-stage { position: relative; max-width: 900px; margin: 0 auto; }
    .onion-stage img { width: 100%; display: block; border-radius: 6px; }
    #onionCandidate { position: absolute; top: 0; left: 0; opacity: 0.5; }
    .json-preview { margin-top: 12px; font-family: monospace; font-size: 0.8rem; color: #38bdf8; background: var(--bg); padding: 8px 12px; border-radius: 6px; border: 1px solid var(--border); }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>VisionGuard AI &mdash; Visual Regression Reviewer</h1>
      <span>Drag on the Baseline image to mask dynamic regions (clocks, ads, banners), then run comparison.</span>
    </div>
    <a href="/docs" target="_blank" rel="noopener noreferrer" style="color: #60a5fa; text-decoration: none; font-size: 0.9rem;">Swagger API &#8599;</a>
  </header>

  <section class="controls">
    <div class="control-group">
      <label for="baselineInput">1. Baseline Screenshot (Expected)</label>
      <input type="file" id="baselineInput" accept="image/*" />
    </div>
    <div class="control-group">
      <label for="candidateInput">2. Candidate Screenshot (Actual Build)</label>
      <input type="file" id="candidateInput" accept="image/*" />
    </div>
    <div class="btn-row">
      <button class="btn-primary" id="compareBtn" disabled>Run Visual Comparison</button>
      <button class="btn-secondary" id="clearMasksBtn">Clear Masks (0)</button>
    </div>
  </section>

  <section class="metrics" id="metricsPanel">
    <div class="metric-card"><div class="label">Status</div><div class="value" id="mStatus">-</div></div>
    <div class="metric-card"><div class="label">SSIM Score</div><div class="value" id="mSsim">-</div></div>
    <div class="metric-card"><div class="label">Defects / Masks</div><div class="value" id="mDefects">-</div></div>
    <div class="metric-card"><div class="label">CLIP AI Triage</div><div class="value" id="mAi" style="font-size: 0.95rem;">-</div></div>
  </section>

  <div class="tabs">
    <button class="tab-btn active" id="tabSideBtn">Side-by-Side &amp; Mask Drawer</button>
    <button class="tab-btn" id="tabOnionBtn">Onion-Skin Opacity Slider</button>
  </div>

  <section class="grid-3" id="sideBySideView">
    <div class="pane">
      <h3><span>Baseline (Drag to Draw Ignore Box)</span><span id="dimLabel"></span></h3>
      <div class="canvas-wrap" id="baselineWrap">
        <span class="placeholder-txt">Upload baseline image</span>
        <img id="baselineImg" alt="Baseline preview" />
        <div id="maskOverlayLayer"></div>
      </div>
      <div class="json-preview" id="maskJsonOut">ignore_regions: []</div>
    </div>
    <div class="pane">
      <h3><span>Candidate Build</span></h3>
      <div class="canvas-wrap" id="candidateWrap">
        <span class="placeholder-txt">Upload candidate image</span>
        <img id="candidateImg" alt="Candidate preview" />
      </div>
    </div>
    <div class="pane">
      <h3><span>Annotated Diff (Red = Defect, Blue = Masked)</span></h3>
      <div class="canvas-wrap" id="diffWrap">
        <span class="placeholder-txt">Run comparison to view diff</span>
        <img id="diffImg" alt="Diff output" />
      </div>
    </div>
  </section>

  <section class="onion-box" id="onionSkinView">
    <div class="slider-bar">
      <strong>Baseline (0%)</strong>
      <input type="range" id="opacitySlider" min="0" max="100" value="50" />
      <strong>Candidate (100%)</strong>
      <span id="opacityVal" style="min-width: 45px; text-align: right;">50%</span>
    </div>
    <div class="onion-stage">
      <img id="onionBaseline" alt="Baseline layer" />
      <img id="onionCandidate" alt="Candidate overlay" />
    </div>
  </section>

  <script>
    const baselineInput = document.getElementById("baselineInput");
    const candidateInput = document.getElementById("candidateInput");
    const baselineImg = document.getElementById("baselineImg");
    const candidateImg = document.getElementById("candidateImg");
    const diffImg = document.getElementById("diffImg");
    const baselineWrap = document.getElementById("baselineWrap");
    const candidateWrap = document.getElementById("candidateWrap");
    const diffWrap = document.getElementById("diffWrap");
    const onionBaseline = document.getElementById("onionBaseline");
    const onionCandidate = document.getElementById("onionCandidate");
    const compareBtn = document.getElementById("compareBtn");
    const clearMasksBtn = document.getElementById("clearMasksBtn");
    const maskOverlayLayer = document.getElementById("maskOverlayLayer");
    const maskJsonOut = document.getElementById("maskJsonOut");

    let ignoreRegions = [];
    let isDrawing = false;
    let startX = 0, startY = 0;
    let activeBoxEl = null;

    function checkReady() {
      compareBtn.disabled = !(baselineInput.files.length > 0 && candidateInput.files.length > 0);
    }

    function loadBaselinePreview(file) {
      if (!file) return;
      const url = URL.createObjectURL(file);
      baselineImg.src = url;
      onionBaseline.src = url;
      baselineWrap.classList.add("has-img");
      ignoreRegions = [];
      renderMasks();
      baselineImg.onload = () => {
        document.getElementById("dimLabel").textContent = `${baselineImg.naturalWidth}x${baselineImg.naturalHeight}px`;
      };
      checkReady();
    }

    function loadCandidatePreview(file) {
      if (!file) return;
      const url = URL.createObjectURL(file);
      candidateImg.src = url;
      onionCandidate.src = url;
      candidateWrap.classList.add("has-img");
      checkReady();
    }

    baselineInput.addEventListener("change", (e) => loadBaselinePreview(e.target.files[0]));
    candidateInput.addEventListener("change", (e) => loadCandidatePreview(e.target.files[0]));

    // Re-hydrate image previews & button state if browser restores form inputs via Back button (bfcache)
    function restoreFromBrowserCache() {
      if (baselineInput.files.length > 0) loadBaselinePreview(baselineInput.files[0]);
      if (candidateInput.files.length > 0) loadCandidatePreview(candidateInput.files[0]);
      checkReady();
    }
    window.addEventListener("pageshow", restoreFromBrowserCache);
    window.addEventListener("DOMContentLoaded", restoreFromBrowserCache);

    // Drag-to-draw ignore boxes on baseline image
    baselineWrap.addEventListener("mousedown", (e) => {
      if (!baselineImg.src || !baselineImg.naturalWidth) return;
      e.preventDefault();
      const rect = baselineImg.getBoundingClientRect();
      isDrawing = true;
      startX = e.clientX - rect.left;
      startY = e.clientY - rect.top;

      activeBoxEl = document.createElement("div");
      activeBoxEl.className = "mask-box";
      activeBoxEl.style.left = `${startX}px`;
      activeBoxEl.style.top = `${startY}px`;
      maskOverlayLayer.appendChild(activeBoxEl);
    });

    window.addEventListener("mousemove", (e) => {
      if (!isDrawing || !activeBoxEl) return;
      const rect = baselineImg.getBoundingClientRect();
      const curX = Math.max(0, Math.min(e.clientX - rect.left, rect.width));
      const curY = Math.max(0, Math.min(e.clientY - rect.top, rect.height));
      activeBoxEl.style.left = `${Math.min(startX, curX)}px`;
      activeBoxEl.style.top = `${Math.min(startY, curY)}px`;
      activeBoxEl.style.width = `${Math.abs(curX - startX)}px`;
      activeBoxEl.style.height = `${Math.abs(curY - startY)}px`;
    });

    window.addEventListener("mouseup", (e) => {
      if (!isDrawing || !activeBoxEl) return;
      isDrawing = false;
      const rect = baselineImg.getBoundingClientRect();
      const endX = Math.max(0, Math.min(e.clientX - rect.left, rect.width));
      const endY = Math.max(0, Math.min(e.clientY - rect.top, rect.height));

      const dispX = Math.min(startX, endX);
      const dispY = Math.min(startY, endY);
      const dispW = Math.abs(endX - startX);
      const dispH = Math.abs(endY - startY);

      activeBoxEl.remove();
      activeBoxEl = null;

      if (dispW > 8 && dispH > 8) {
        const scaleX = baselineImg.naturalWidth / rect.width;
        const scaleY = baselineImg.naturalHeight / rect.height;
        ignoreRegions.push({
          x: Math.round(dispX * scaleX),
          y: Math.round(dispY * scaleY),
          width: Math.round(dispW * scaleX),
          height: Math.round(dispH * scaleY)
        });
        renderMasks();
      }
    });

    function renderMasks() {
      maskOverlayLayer.innerHTML = "";
      clearMasksBtn.textContent = `Clear Masks (${ignoreRegions.length})`;
      maskJsonOut.textContent = `ignore_regions: ${JSON.stringify(ignoreRegions)}`;
      if (!baselineImg.naturalWidth) return;

      const rect = baselineImg.getBoundingClientRect();
      const scaleX = rect.width / baselineImg.naturalWidth;
      const scaleY = rect.height / baselineImg.naturalHeight;

      ignoreRegions.forEach((box) => {
        const div = document.createElement("div");
        div.className = "mask-box";
        div.style.left = `${box.x * scaleX}px`;
        div.style.top = `${box.y * scaleY}px`;
        div.style.width = `${box.width * scaleX}px`;
        div.style.height = `${box.height * scaleY}px`;
        maskOverlayLayer.appendChild(div);
      });
    }

    window.addEventListener("resize", renderMasks);

    clearMasksBtn.addEventListener("click", () => {
      ignoreRegions = [];
      renderMasks();
    });

    // Submit comparison to FastAPI backend
    compareBtn.addEventListener("click", async () => {
      compareBtn.disabled = true;
      compareBtn.textContent = "Analyzing...";

      const formData = new FormData();
      formData.append("baseline", baselineInput.files[0]);
      formData.append("candidate", candidateInput.files[0]);
      if (ignoreRegions.length > 0) {
        formData.append("ignore_regions", JSON.stringify(ignoreRegions));
      }

      try {
        const res = await fetch("/api/v1/compare-ui", { method: "POST", body: formData });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Comparison failed");

        document.getElementById("metricsPanel").style.display = "grid";
        const statusEl = document.getElementById("mStatus");
        statusEl.textContent = data.regression_detected ? "REGRESSION DETECTED" : "PASSED";
        statusEl.className = "value " + (data.regression_detected ? "badge-fail" : "badge-pass");

        document.getElementById("mSsim").textContent = data.ssim_score.toFixed(4);
        document.getElementById("mDefects").textContent = `${data.defect_count} defects / ${data.ignored_regions_count} masked`;
        document.getElementById("mAi").textContent = `${data.ai_semantic_label} (${(data.ai_confidence * 100).toFixed(1)}%)`;

        diffImg.src = `data:image/png;base64,${data.diff_image_base64}`;
        diffWrap.classList.add("has-img");
      } catch (err) {
        alert("Error: " + err.message);
      } finally {
        compareBtn.disabled = false;
        compareBtn.textContent = "Run Visual Comparison";
      }
    });

    // View mode switching & onion-skin opacity slider
    const tabSideBtn = document.getElementById("tabSideBtn");
    const tabOnionBtn = document.getElementById("tabOnionBtn");
    const sideBySideView = document.getElementById("sideBySideView");
    const onionSkinView = document.getElementById("onionSkinView");
    const opacitySlider = document.getElementById("opacitySlider");
    const opacityVal = document.getElementById("opacityVal");

    tabSideBtn.addEventListener("click", () => {
      tabSideBtn.classList.add("active");
      tabOnionBtn.classList.remove("active");
      sideBySideView.style.display = "grid";
      onionSkinView.style.display = "none";
      renderMasks();
    });

    tabOnionBtn.addEventListener("click", () => {
      tabOnionBtn.classList.add("active");
      tabSideBtn.classList.remove("active");
      sideBySideView.style.display = "none";
      onionSkinView.style.display = "block";
    });

    opacitySlider.addEventListener("input", (e) => {
      const val = e.target.value;
      opacityVal.textContent = `${val}%`;
      onionCandidate.style.opacity = val / 100;
    });
  </script>
</body>
</html>
"""