"""PlateScan - Web nhan dien bien so xe tu anh upload.

Chay: python app.py  ->  http://127.0.0.1:5000
"""

import time

import cv2
import numpy as np
from flask import Flask, jsonify, render_template, request

import detector
import processor

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

model = None


@app.before_request
def ensure_model():
    global model
    if model is None and detector.MODEL_PATH.exists():
        model = detector.load_model()


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "model_loaded": model is not None,
            "model_file": detector.MODEL_PATH.exists(),
            "ocr_backend": processor.ocr_backend(),
        }
    )


@app.post("/api/detect")
def detect():
    if "image" not in request.files:
        return jsonify({"ok": False, "error": "Khong tim thay file anh (field 'image')."}), 400

    file = request.files["image"]
    data = file.read()
    if not data:
        return jsonify({"ok": False, "error": "File anh trong."}), 400

    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        return jsonify({"ok": False, "error": "Khong doc duoc anh. Chi nhan JPG/PNG/WEBP."}), 400

    if max(image.shape[:2]) > 2400:
        scale = 2400 / max(image.shape[:2])
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

    ensure_model()
    started = time.perf_counter()
    try:
        result = processor.process_image(image, model)
    except Exception as exc:
        app.logger.exception("Loi xu ly anh")
        return jsonify({"ok": False, "error": f"Loi xu ly: {exc}"}), 500
    result["time_ms"] = int((time.perf_counter() - started) * 1000)
    return jsonify(result)


if __name__ == "__main__":
    print("=" * 56)
    print(" PlateScan - Nhan dien bien so xe tu anh")
    print(f" Model YOLOv8 : {'DA TAI (models/best.pt)' if detector.MODEL_PATH.exists() else 'CHUA CO -> dung du phong contour'}")
    print(f" OCR          : {processor.ocr_backend()}")
    print(" Mo trinh duyet: http://127.0.0.1:5000")
    print("=" * 56)
    app.run(host="127.0.0.1", port=5000, debug=False)
