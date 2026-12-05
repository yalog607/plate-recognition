/* PlateScan - logic giao dien */
(function () {
  const $ = (id) => document.getElementById(id);
  const els = {
    dropzone: $("dropzone"),
    fileInput: $("file-input"),
    previewWrap: $("preview-wrap"),
    previewImg: $("preview-img"),
    scanline: $("scanline"),
    btnDetect: $("btn-detect"),
    btnClear: $("btn-clear"),
    emptyState: $("empty-state"),
    resultBody: $("result-body"),
    resultAnnotated: $("result-annotated"),
    resultPlate: $("result-plate"),
    resultText: $("result-text"),
    resultRaw: $("result-raw"),
    confBar: $("conf-bar"),
    confValue: $("conf-value"),
    metricTime: $("metric-time"),
    metricMethod: $("metric-method"),
    btnDownload: $("btn-download"),
    btnAgain: $("btn-again"),
    errorBox: $("error-box"),
    pipelinePanel: $("pipeline-panel"),
    pipelineRow: $("pipeline-row"),
    historyList: $("history-list"),
    historyEmpty: $("history-empty"),
    btnClearHistory: $("btn-clear-history"),
    pixelMode: $("pixel-mode"),
    badgeModel: $("badge-model"),
    badgeOcr: $("badge-ocr"),
    pixelCar: $("pixel-car"),
  };

  let currentFile = null;
  let lastAnnotatedUrl = null;
  let busy = false;

  const METHOD_LABEL = {
    yolo: "YOLOv8",
    fallback: "CONTOUR (du phong)",
  };
  const OCR_LABEL = {
    easyocr: "EASYOCR",
    tesseract: "TESSERACT",
    none: "CHUA CAI",
  };

  /* ---------- pixel-art xe trang tri empty state ---------- */
  els.pixelCar.innerHTML = `
  <svg viewBox="0 0 32 20" shape-rendering="crispEdges">
    <g class="bob">
      <rect x="6" y="4" width="14" height="6" fill="#cdeed9"/>
      <rect x="4" y="9" width="24" height="5" fill="#2f9e68"/>
      <rect x="8" y="5" width="6" height="3" fill="#fff8e7"/>
      <rect x="16" y="5" width="3" height="3" fill="#fff8e7"/>
      <rect x="20" y="6" width="2" height="2" fill="#f4a259"/>
      <rect x="7" y="11" width="18" height="3" fill="#1e6b45"/>
      <rect x="10" y="11" width="12" height="2" fill="#fff8e7"/>
      <rect x="11" y="11.5" width="1" height="1" fill="#1e6b45"/>
      <rect x="13" y="11.5" width="1" height="1" fill="#1e6b45"/>
      <rect x="15" y="11.5" width="1" height="1" fill="#1e6b45"/>
      <rect x="17" y="11.5" width="1" height="1" fill="#1e6b45"/>
      <rect x="19" y="11.5" width="1" height="1" fill="#1e6b45"/>
      <rect x="6" y="13" width="4" height="4" fill="#24352b"/>
      <rect x="21" y="13" width="4" height="4" fill="#24352b"/>
      <rect x="7" y="14" width="2" height="2" fill="#5c6f61"/>
      <rect x="22" y="14" width="2" height="2" fill="#5c6f61"/>
      <rect x="2" y="10" width="2" height="1" fill="#f4a259"/>
    </g>
    <rect x="0" y="17" width="32" height="1" fill="#c97b2d"/>
    <rect x="0" y="18" width="32" height="2" fill="#fde8cf"/>
  </svg>`;

  /* ---------- sample images ---------- */
  (function loadSamples() {
    const row = $("samples-row");
    const names = ["demo-1.jpg", "demo-2.jpg"];
    let loaded = 0;
    names.forEach((name) => {
      const img = new Image();
      img.src = "/static/samples/" + name;
      img.className = "sample-thumb";
      img.alt = "Anh mau " + name;
      img.title = "Bam de dung anh mau nay";
      img.addEventListener("click", () => {
        fetch(img.src)
          .then((r) => r.blob())
          .then((blob) => acceptFile(new File([blob], name, { type: "image/jpeg" })));
      });
      img.addEventListener("load", () => {
        loaded++;
        row.appendChild(img);
      });
    });
  })();

  /* ---------- health badges ---------- */
  fetch("/api/health")
    .then((r) => r.json())
    .then((h) => {
      setBadge(els.badgeModel, h.model_loaded ? "MODEL: YOLOv8" : "MODEL: DU PHONG", h.model_loaded);
      setBadge(els.badgeOcr, "OCR: " + (OCR_LABEL[h.ocr_backend] || h.ocr_backend), h.ocr_backend !== "none");
    })
    .catch(() => {
      setBadge(els.badgeModel, "SERVER: OFF", false);
    });

  function setBadge(el, text, ok) {
    el.childNodes[el.childNodes.length - 1].textContent = " " + text;
    const dot = el.querySelector(".dot");
    dot.className = "dot " + (ok ? "dot-ok" : "dot-warn");
  }

  /* ---------- dropzone ---------- */
  els.dropzone.addEventListener("click", () => els.fileInput.click());
  els.dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") els.fileInput.click();
  });
  els.fileInput.addEventListener("change", () => acceptFile(els.fileInput.files[0]));

  ["dragenter", "dragover"].forEach((ev) =>
    els.dropzone.addEventListener(ev, (e) => {
      e.preventDefault();
      els.dropzone.classList.add("dragover");
    })
  );
  ["dragleave", "drop"].forEach((ev) =>
    els.dropzone.addEventListener(ev, (e) => {
      e.preventDefault();
      els.dropzone.classList.remove("dragover");
    })
  );
  els.dropzone.addEventListener("drop", (e) => acceptFile(e.dataTransfer.files[0]));

  function acceptFile(file) {
    if (!file) return;
    if (!/^image\/(jpeg|png|webp)$/.test(file.type)) {
      showError("Chi nhan file anh JPG, PNG hoac WEBP.");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      showError("Anh qua lon (gioi han 10MB).");
      return;
    }
    currentFile = file;
    hideError();
    const url = URL.createObjectURL(file);
    els.previewImg.src = url;
    els.previewWrap.hidden = false;
    els.dropzone.hidden = true;
  }

  els.btnClear.addEventListener("click", resetUpload);
  els.btnAgain.addEventListener("click", resetUpload);

  function resetUpload() {
    currentFile = null;
    els.previewWrap.hidden = true;
    els.dropzone.hidden = false;
    els.fileInput.value = "";
    els.emptyState.hidden = false;
    els.resultBody.hidden = true;
    els.pipelinePanel.hidden = true;
    hideError();
  }

  /* ---------- detect ---------- */
  els.btnDetect.addEventListener("click", runDetect);

  async function runDetect() {
    if (!currentFile || busy) return;
    busy = true;
    hideError();
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append("image", currentFile, currentFile.name);
      const res = await fetch("/api/detect", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        throw new Error(data.error || "Server bao loi khong xac dinh.");
      }
      renderResult(data);
      saveHistory(data);
    } catch (err) {
      if (err instanceof TypeError) {
        showError("Khong ket noi duoc server. Hay chac chan da chay: python app.py");
      } else {
        showError(err.message);
      }
    } finally {
      setBusy(false);
      busy = false;
    }
  }

  function setBusy(on) {
    els.btnDetect.disabled = on;
    els.btnDetect.innerHTML = on
      ? '<span class="btn-icon">' + window.PIXEL_ICONS.scan + "</span> DANG QUET…"
      : '<span class="btn-icon" id="icon-scan"></span> QUET BIEN SO';
    els.scanline.hidden = !on;
  }

  function renderResult(data) {
    els.emptyState.hidden = true;
    els.resultBody.hidden = false;
    els.pipelinePanel.hidden = false;

    lastAnnotatedUrl = "data:image/jpeg;base64," + data.annotated;
    els.resultAnnotated.src = lastAnnotatedUrl;
    els.resultPlate.src = data.plate ? "data:image/jpeg;base64," + data.plate : "";
    els.resultPlate.parentElement.style.display = data.plate ? "" : "none";

    const text = (data.text || "").trim();
    els.resultText.textContent = text || "KHONG DOC DUOC";
    els.resultText.classList.toggle("empty", !text);
    els.resultRaw.textContent = data.raw_text && data.raw_text !== text ? "Raw OCR: " + data.raw_text : "";

    renderConfBar(data.confidence || 0);
    els.confValue.textContent = Math.round((data.confidence || 0) * 100) + "%";
    els.metricTime.textContent = (data.time_ms ?? "—") + " ms";
    els.metricMethod.textContent = METHOD_LABEL[data.method] || data.method;

    renderPipeline(data.steps || [], data);
  }

  function renderConfBar(conf) {
    els.confBar.innerHTML = "";
    const total = 10;
    const on = Math.round(conf * total);
    for (let i = 0; i < total; i++) {
      const seg = document.createElement("span");
      seg.className = "conf-seg" + (i < on ? " on" : "");
      els.confBar.appendChild(seg);
    }
  }

  function renderPipeline(steps, data) {
    els.pipelineRow.innerHTML = "";
    steps.forEach((s, idx) => {
      if (idx > 0) {
        const arrow = document.createElement("span");
        arrow.className = "pipe-arrow";
        arrow.innerHTML = window.PIXEL_ICONS.arrow;
        els.pipelineRow.appendChild(arrow);
      }
      const item = document.createElement("div");
      item.className = "pipe-item";
      const thumb = document.createElement("div");
      thumb.className = "pipe-thumb";
      const src = pipelineThumbSrc(idx, s.name, data);
      if (src) {
        const img = document.createElement("img");
        img.src = src;
        img.alt = s.name;
        thumb.appendChild(img);
      }
      const name = document.createElement("p");
      name.className = "pipe-name";
      name.textContent = s.name;
      const desc = document.createElement("p");
      desc.className = "pipe-desc";
      desc.textContent = s.desc;
      item.appendChild(thumb);
      item.appendChild(name);
      item.appendChild(desc);
      els.pipelineRow.appendChild(item);
    });
  }

  function pipelineThumbSrc(idx, name, data) {
    const b64 = (k) => (data[k] ? "data:image/jpeg;base64," + data[k] : null);
    switch (name) {
      case "INPUT":
        return els.previewImg.src;
      case "DETECT":
        return b64("annotated");
      case "UPSCALE":
      case "VUNG BIEN SO":
        return b64("plate");
      case "GRAY":
        return b64("enhanced");
      case "CLAHE":
        return b64("enhanced");
      case "DENOISE":
        return b64("enhanced");
      case "BINARY":
        return b64("enhanced");
      default:
        return null;
    }
  }

  /* ---------- download ---------- */
  els.btnDownload.addEventListener("click", () => {
    if (!lastAnnotatedUrl) return;
    const a = document.createElement("a");
    a.href = lastAnnotatedUrl;
    a.download = "platescan-result-" + Date.now() + ".jpg";
    a.click();
  });

  /* ---------- history (localStorage) ---------- */
  const HISTORY_KEY = "platescan-history";

  function loadHistory() {
    try {
      return JSON.parse(localStorage.getItem(HISTORY_KEY)) || [];
    } catch {
      return [];
    }
  }

  async function saveHistory(data) {
    const items = loadHistory();
    const thumb = await makeThumb(data.plate || data.annotated);
    const entry = {
      text: data.text || "(khong doc duoc)",
      conf: data.confidence || 0,
      time: new Date().toLocaleTimeString("vi-VN"),
      method: data.method,
      thumb: thumb,
    };
    items.unshift(entry);
    while (items.length > 8) items.pop();
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(items));
    } catch {
      items.pop();
      localStorage.setItem(HISTORY_KEY, JSON.stringify(items));
    }
    renderHistory();
  }

  function makeThumb(b64) {
    if (!b64) return "";
    const img = new Image();
    const canvas = document.createElement("canvas");
    canvas.width = 96;
    canvas.height = 64;
    return new Promise((resolve) => {
      img.onload = () => {
        canvas.getContext("2d").drawImage(img, 0, 0, 96, 64);
        resolve(canvas.toDataURL("image/jpeg", 0.6));
      };
      img.onerror = () => resolve("");
      img.src = "data:image/jpeg;base64," + b64;
    });
  }

  function renderHistory() {
    const items = loadHistory();
    els.historyList.innerHTML = "";
    els.historyEmpty.hidden = items.length > 0;
    items.forEach((it) => {
      const li = document.createElement("li");
      li.className = "history-item";
      const img = document.createElement("img");
      img.src = it.thumb || "";
      img.hidden = !it.thumb;
      const meta = document.createElement("div");
      meta.className = "history-meta";
      const plate = document.createElement("p");
      plate.className = "history-plate";
      plate.textContent = it.text;
      const sub = document.createElement("p");
      sub.className = "history-sub";
      sub.textContent = `${Math.round(it.conf * 100)}% · ${it.time}`;
      meta.appendChild(plate);
      meta.appendChild(sub);
      li.appendChild(img);
      li.appendChild(meta);
      els.historyList.appendChild(li);
    });
  }

  els.btnClearHistory.addEventListener("click", () => {
    localStorage.removeItem(HISTORY_KEY);
    renderHistory();
  });

  renderHistory();

  /* ---------- pixel mode ---------- */
  els.pixelMode.addEventListener("change", () => {
    document.body.classList.toggle("pixel-on", els.pixelMode.checked);
  });

  /* ---------- helpers ---------- */
  function showError(msg) {
    els.errorBox.textContent = "⚠ " + msg;
    els.errorBox.hidden = false;
  }
  function hideError() {
    els.errorBox.hidden = true;
  }
})();
