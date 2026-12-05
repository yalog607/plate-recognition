"""Phat hien bien so xe: YOLOv8 fine-tuned voi phuong án du phong bang xu ly anh."""

from pathlib import Path

import cv2
import numpy as np

MODEL_PATH = Path(__file__).resolve().parent / "models" / "best.pt"

PLATE_CLASS_KEYWORDS = ("plate", "bien", "bsx", "license")


def load_model():
    """Tra ve model YOLO neu co weights fine-tuned, khong thi None."""
    if MODEL_PATH.exists():
        from ultralytics import YOLO

        return YOLO(str(MODEL_PATH))
    return None


def _is_plate_class(name: str) -> bool:
    name = name.lower()
    if len(name) <= 1:
        return True
    return any(k in name for k in PLATE_CLASS_KEYWORDS)


def yolo_detect(image: np.ndarray, model, conf: float = 0.25):
    """Detect bang YOLOv8, tra ve list [{bbox, conf}]."""
    results = model.predict(image, conf=conf, iou=0.45, verbose=False)
    detections = []
    for box in results[0].boxes:
        cls_name = results[0].names[int(box.cls)]
        if not _is_plate_class(cls_name):
            continue
        x1, y1, x2, y2 = (int(v) for v in box.xyxy[0].tolist())
        detections.append({"bbox": [x1, y1, x2, y2], "conf": float(box.conf)})
    detections.sort(key=lambda d: d["conf"], reverse=True)
    return detections


def _passes_size_filters(x, y, bw, bh, img_area, w, h) -> bool:
    rect_area = bw * bh
    if not (img_area * 0.0005 < rect_area < img_area * 0.30):
        return False
    aspect = bw / max(bh, 1)
    if not (1.4 <= aspect <= 8.0):
        return False
    if bh < 14 or bw < 30:
        return False
    if x <= 2 or y <= 2 or x + bw >= w - 2 or y + bh >= h - 2:
        return False
    return True


def _aspect_score(aspect: float) -> float:
    return max(0.0, 1.0 - abs(aspect - 3.6) / 3.6)


def _bright_rect_detect(gray: np.ndarray, img_area: int, w: int, h: int) -> list:
    """Bien so VN nen trang/vang: tim vung sang co hinh chu nhat, cham diem theo do sang."""
    enhanced = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8)).apply(gray)
    enhanced = cv2.bilateralFilter(enhanced, 7, 60, 60)

    for level in (245, 230, 215, 200):
        _, mask = cv2.threshold(enhanced, level, 255, cv2.THRESH_BINARY)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        candidates = []
        for cnt in contours:
            x, y, bw, bh = cv2.boundingRect(cnt)
            if not _passes_size_filters(x, y, bw, bh, img_area, w, h):
                continue
            rect_area = bw * bh
            fill = rect_area / (cv2.contourArea(cnt) + 1e-6)
            if fill < 0.55:
                continue
            region = enhanced[y : y + bh, x : x + bw]
            brightness = float(region.mean()) / 255.0
            aspect = bw / max(bh, 1)
            score = 0.4 * min(brightness * 1.3, 1.0) + 0.35 * _aspect_score(aspect) + 0.25 * min(fill, 1.0)
            candidates.append({"bbox": [x, y, x + bw, y + bh], "conf": round(min(score, 0.98), 3)})
        if candidates:
            return candidates
    return []


def _edge_detect(gray: np.ndarray, img_area: int, w: int, h: int) -> list:
    """Sobel ngang + Canny + contour: bat vien chu/bien so co tuong phan cao."""
    sobel_x = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    sobel_x = np.clip(np.abs(sobel_x), 0, 255).astype(np.uint8)
    _, sobel_bin = cv2.threshold(sobel_x, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    edges = cv2.Canny(sobel_bin, 50, 150)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)

    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidates = []
    for cnt in contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        if not _passes_size_filters(x, y, bw, bh, img_area, w, h):
            continue
        rect_area = bw * bh
        fill = rect_area / (cv2.contourArea(cnt) + 1e-6)
        if fill < 0.35:
            continue
        aspect = bw / max(bh, 1)
        score = 0.5 * min(fill, 1.0) + 0.3 * _aspect_score(aspect) + 0.2 * min(rect_area / (img_area * 0.02), 1.0)
        candidates.append({"bbox": [x, y, x + bw, y + bh], "conf": round(min(score, 0.95), 3)})
    return candidates


def _iou(a, b) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix = max(0, min(ax2, bx2) - max(ax1, bx1))
    iy = max(0, min(ay2, by2) - max(ay1, by1))
    inter = ix * iy
    if inter == 0:
        return 0.0
    area_a = (ax2 - ax1) * (ay2 - ay1)
    area_b = (bx2 - bx1) * (by2 - by1)
    return inter / (area_a + area_b - inter)


def fallback_detect(image: np.ndarray) -> list:
    """Du phong khong co model: ket hop vung sang + vien bien, gop trung lap."""
    h, w = image.shape[:2]
    img_area = h * w
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    candidates = _bright_rect_detect(gray, img_area, w, h) + _edge_detect(gray, img_area, w, h)
    candidates.sort(key=lambda d: d["conf"], reverse=True)

    kept = []
    for cand in candidates:
        if all(_iou(cand["bbox"], k["bbox"]) < 0.3 for k in kept):
            kept.append(cand)
    return kept[:5]
