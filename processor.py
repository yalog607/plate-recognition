"""Pipeline xu ly bien so: cat bien, nang cao chat luong, OCR, dinh dang chu.

Du lieu tra ve kem theo cac anh trung gian de trinh bay trong bao cao do an.
"""

import base64
import re

import cv2
import numpy as np

PLATE_CHARS = "0123456789ABCDEFGHKLMNPRSTUVXYZ"

_ocr_reader = None
_ocr_backend_name = "none"
_ocr_checked = False


def encode_jpeg(image: np.ndarray, quality: int = 90):
    ok, buf = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return base64.b64encode(buf.tobytes()).decode("ascii") if ok else None


def ocr_backend() -> str:
    """Kiem tra backend OCR kha dung: easyocr > pytesseract > none."""
    global _ocr_checked
    if not _ocr_checked:
        _ocr_checked = True
        global _ocr_reader, _ocr_backend_name
        try:
            from easyocr import Reader

            _ocr_reader = Reader(["en"], gpu=False, verbose=False)
            _ocr_backend_name = "easyocr"
        except Exception:
            _ocr_reader = None
            try:
                import pytesseract

                pytesseract.get_tesseract_version()
                _ocr_backend_name = "tesseract"
            except Exception:
                _ocr_backend_name = "none"
    return _ocr_backend_name


def _ocr_easyocr(plate_rgb: np.ndarray):
    text_parts, confs = [], []
    results = _ocr_reader.readtext(
        plate_rgb,
        allowlist=PLATE_CHARS,
        detail=1,
        paragraph=False,
    )
    for bbox, text, conf in results:
        text_parts.append((bbox[0][0], text, conf))
    text_parts.sort(key=lambda t: t[0])
    text = "".join(t[1] for t in text_parts)
    if text_parts:
        confs = [t[2] for t in text_parts]
    return text, (sum(confs) / len(confs) if confs else 0.0)


def _ocr_tesseract(plate_rgb: np.ndarray):
    import pytesseract

    config = f"--psm 7 -c tessedit_char_whitelist={PLATE_CHARS}"
    text = pytesseract.image_to_string(plate_rgb, config=config)
    conf_raw = pytesseract.image_to_data(
        plate_rgb, config=config, output_type=pytesseract.Output.DICT
    )
    confs = [float(c) for c in conf_raw["conf"] if c not in ("-1", "-1.0", "")]
    return text, (sum(confs) / len(confs) / 100.0 if confs else 0.0)


def recognize_plate(plate_bgr: np.ndarray):
    """OCR tren anh bien so da nang cao. Tra ve (raw_text, conf, backend)."""
    backend = ocr_backend()
    if backend == "none" or plate_bgr.size == 0:
        return "", 0.0, backend

    plate_rgb = cv2.cvtColor(plate_bgr, cv2.COLOR_BGR2RGB)
    best_text, best_conf = "", 0.0
    runner = _ocr_easyocr if backend == "easyocr" else _ocr_tesseract

    variants = [plate_rgb]
    gray = cv2.cvtColor(plate_bgr, cv2.COLOR_BGR2GRAY)
    variants.append(cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB))
    _, binary = cv2.threshold(
        gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )
    variants.append(cv2.cvtColor(binary, cv2.COLOR_GRAY2RGB))

    for variant in variants:
        try:
            text, conf = runner(variant)
        except Exception:
            continue
        cleaned = re.sub(r"[^A-Za-z0-9]", "", text).upper()
        score = conf + 0.1 * min(len(cleaned), 9) / 9.0
        if cleaned and score > best_conf + 0.05:
            best_text, best_conf = cleaned, score
    return best_text, min(best_conf, 1.0), backend


def format_plate_text(raw: str) -> str:
    """Dinh dang theo mau bien Viet Nam: 51A-123.45 / 51A-12345 / 51A-1234."""
    t = re.sub(r"[^A-Z0-9]", "", (raw or "").upper())
    m = re.match(r"^(\d{2})([A-Z]{1,2})(\d{4})(\d{2})$", t)
    if m:
        return f"{m.group(1)}{m.group(2)}-{m.group(3)}.{m.group(4)}"
    m = re.match(r"^(\d{2})([A-Z]{1,2})(\d{4,5})$", t)
    if m:
        return f"{m.group(1)}{m.group(2)}-{m.group(3)}"
    m = re.match(r"^(\d{2})([A-Z]{1,2})(\d{2})(\d{3})$", t)
    if m:
        return f"{m.group(1)}{m.group(2)}-{m.group(3)}.{m.group(4)}"
    return t


def enhance_plate(plate_bgr: np.ndarray, target_width: int = 384):
    """Nang cao chat luong vung bien so, tra ve (anh_bgr, buoc_xu_ly)."""
    steps = []
    h, w = plate_bgr.shape[:2]
    if w < target_width:
        scale = target_width / w
        plate_bgr = cv2.resize(
            plate_bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC
        )
        steps.append(("UPSCALE", "Phong dai anh bien len kich thuoc lon hon de OCR"))
    else:
        steps.append(("UPSCALE", "Anh bien du lon, giu nguyen kich thuoc"))

    gray = cv2.cvtColor(plate_bgr, cv2.COLOR_BGR2GRAY)
    steps.append(("GRAY", "Chuyen anh xam: giam chieu sang mau, giu bien dang chu"))

    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8)).apply(gray)
    steps.append(("CLAHE", "Can bang anh ste tuong phan cuc bo (chong qua sang/toi)"))

    denoised = cv2.bilateralFilter(clahe, 7, 60, 60)
    steps.append(("DENOISE", "Loc song song (bilateral): giu net chu, lam mut nhieu"))

    binary = cv2.adaptiveThreshold(
        denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 12
    )
    kernel = np.ones((2, 2), np.uint8)
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel, iterations=1)
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=1)
    steps.append(("BINARY", "Nhi phan hoa (adaptive) + morphological: sach nen, tach chu"))

    enhanced = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)
    return enhanced, (plate_bgr, gray, clahe, denoised, binary), steps


def annotate(image: np.ndarray, detections: list) -> np.ndarray:
    out = image.copy()
    for i, det in enumerate(detections):
        x1, y1, x2, y2 = det["bbox"]
        color = (0, 200, 80) if i == 0 else (80, 160, 255)
        cv2.rectangle(out, (x1, y1), (x2, y2), color, max(2, image.shape[1] // 400))
        label = f"{det['conf']:.0%}"
        ty = y1 - 8 if y1 - 8 > 14 else y2 + 22
        cv2.putText(
            out, label, (x1, ty), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4
        )
        cv2.putText(
            out, label, (x1, ty), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2
        )
    return out


def process_image(image: np.ndarray, model) -> dict:
    """Chay toan bo pipeline va tra ve ket qua JSON-friendly."""
    import detector

    if model is not None:
        method = "yolo"
        detections = detector.yolo_detect(image, model)
    else:
        method = "fallback"
        detections = detector.fallback_detect(image)

    plates = []
    steps = [("INPUT", "Anh goc tu nguoi dung")]
    for i, det in enumerate(detections):
        x1, y1, x2, y2 = det["bbox"]
        h, w = image.shape[:2]
        pad_x = int((x2 - x1) * 0.06)
        pad_y = int((y2 - y1) * 0.18)
        cx1, cy1 = max(0, x1 - pad_x), max(0, y1 - pad_y)
        cx2, cy2 = min(w, x2 + pad_x), min(h, y2 + pad_y)
        crop = image[cy1:cy2, cx1:cx2]
        if crop.size == 0:
            continue

        enhanced, inter, enh_steps = enhance_plate(crop)
        raw_text, ocr_conf, ocr_used = recognize_plate(enhanced)
        formatted = format_plate_text(raw_text)
        char_score = 0.0
        if formatted:
            valid = re.match(r"^\d{2}[A-Z]{1,2}", formatted) is not None
            char_score = 0.6 * valid + 0.4 * (min(len(formatted), 9) / 9)

        plates.append(
            {
                "bbox": det["bbox"],
                "detect_conf": round(det["conf"], 3),
                "raw_text": raw_text,
                "formatted_text": formatted or raw_text,
                "ocr_conf": round(ocr_conf, 3),
                "score": round(0.5 * det["conf"] + 0.5 * char_score, 3),
                "crop": encode_jpeg(crop),
                "enhanced": encode_jpeg(enhanced),
                "order": i,
            }
        )
        if i == 0:
            steps.append(
                ("DETECT", f"Phat hien bien so bang {'YOLOv8' if method == 'yolo' else 'contour'}: {det['conf']:.0%}")
            )
            steps.extend(enh_steps)

    plates.sort(key=lambda p: p["score"], reverse=True)
    for rank, p in enumerate(plates):
        p["order"] = rank

    annotated = annotate(image, detections) if detections else image.copy()
    best = plates[0] if plates else None

    return {
        "ok": True,
        "method": method,
        "ocr_backend": ocr_backend(),
        "num_detections": len(plates),
        "annotated": encode_jpeg(annotated),
        "plate": best["crop"] if best else None,
        "enhanced": best["enhanced"] if best else None,
        "text": best["formatted_text"] if best else "",
        "raw_text": best["raw_text"] if best else "",
        "confidence": best["detect_conf"] if best else 0.0,
        "ocr_conf": best["ocr_conf"] if best else 0.0,
        "time_ms": 0,
        "steps": [{"name": n, "desc": d} for n, d in steps],
        "plates": [
            {k: v for k, v in p.items() if k not in ("crop", "enhanced")}
            for p in plates
        ],
    }
