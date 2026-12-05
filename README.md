# PlateScan 🚗 — Nhận diện biển số xe từ ảnh

Đồ án cuối kỳ: web app cho phép người dùng **tải ảnh lên** và hệ thống tự động
**phát hiện vùng biển số xe** bằng **YOLOv8 đã fine-tune**, sau đó áp dụng
**nghiệp vụ xử lý ảnh (OpenCV)** để nâng chất lượng vùng biển và **OCR đọc ký tự**.

Giao diện theme sáng, tone ấm (kem/be), điểm nhấn **xanh lục & xanh lục pastel**,
phong cách **pixel / retro game** (font Press Start 2P + Pixelify Sans, icon pixel vẽ tay).

---

## Cấu trúc dự án

```
plate-recognition/
├── app.py                  # Flask server + API /api/detect, /api/health
├── detector.py             # YOLOv8 detect + thuật toán dự phòng (Sobel/Canny/contour)
├── processor.py            # Pipeline xử lý ảnh: upscale → gray → CLAHE → denoise → binary → OCR
├── train/train_yolov8.py   # Script fine-tune YOLOv8 trên dataset biển số
├── models/
│   └── best.pt             # ⚠ Đặt weights YOLOv8 fine-tune của bạn ở đây
├── templates/index.html    # Giao diện chính
├── static/css/style.css    # Theme pixel sáng ấm + xanh lục pastel
├── static/js/              # icons.js (icon pixel SVG), app.js (logic)
├── static/samples/         # Ảnh mẫu để demo
└── requirements.txt
```

## Cài đặt & chạy

**Cách nhanh nhất — script tự động:**

```bash
# Linux / macOS
d bash setup.sh          # hoặc: bash setup.sh --cpu (nhẹ hơn ~4GB, chỉ dùng CPU)

# Windows (double-click cũng được)
setup.bat                # hoặc: setup.bat --cpu

# Sau đó chạy app
source .venv/bin/activate      # Windows: .venv\Scripts\activate
python app.py
# → mở http://127.0.0.1:5000
```

Script tự động: tạo `.venv` → cài toàn bộ thư viện → xử lý xung đột OpenCV →
kiểm tra import. Chạy lại nhiều lần không sao (bỏ qua bước tạo venv).

**Hoặc cài thủ công:**
```bash
# 1. Tạo môi trường ảo
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Cài thư viện
pip install -r requirements.txt

# 3. (Khuyến nghị) Cài OCR — chọn 1 trong 2:
pip install easyocr              # tự tải model lần đầu chạy, không cần cài thêm gì
# hoặc: pip install pytesseract + cài Tesseract engine từ hệ điều hành

# 4. Chạy server
python app.py
# → mở http://127.0.0.1:5000
```

## Sử dụng model YOLOv8 fine-tune

App **không bắt buộc** phải có weights mới chạy — nếu thiếu `models/best.pt`,
hệ thống tự chuyển sang **thuật toán dự phòng** (Sobel → Canny → contour,
lọc theo tỷ lệ khung hình biển số) nên vẫn demo được ngay.

Để có độ chính xác cao, fine-tune YOLOv8:

```bash
# Tải dataset biển số (định dạng YOLOv8) từ Roboflow Universe:
#   https://universe.roboflow.com/ — tìm "Vietnamese License Plate"
python train/train_yolov8.py --data dataset/data.yaml --model yolov8s.pt --epochs 100

# Copy weights vào web
cp runs/detect/plate-yolov8/weights/best.pt models/best.pt

# Chạy lại — badge "MODEL" trên header sẽ chuyển thành YOLOv8
python app.py
```

## Pipeline xử lý (hiển thị trực quan trên web)

1. **INPUT** — nhận ảnh từ người dùng (giới hạn cạnh dài 2400px)
2. **DETECT** — YOLOv8 tìm bounding box biển số (hoặc contour dự phòng)
3. **UPSCALE** — phóng to vùng biển nếu quá nhỏ
4. **GRAY** — chuyển ảnh xám
5. **CLAHE** — cân bằng tương phản cục bộ (chống chói/tối)
6. **DENOISE** — bilateral filter: giữ nét chữ, khử nhiễu
7. **BINARY** — adaptive threshold + morphology làm sạch nền
8. **OCR** — EasyOCR / Tesseract, chỉ nhận ký tự biển số (A–Z, 0–9)
9. **FORMAT** — tự động định dạng theo mẫu biển Việt Nam: `51A-123.45`

## Tính năng giao diện

- Kéo & thả / chọn ảnh, xem trước, ảnh mẫu
- Hiển thị ảnh đánh dấu + vùng biển số, ảnh từng bước xử lý (pipeline)
- Khung hiển thị biển số kiểu "màn hình pixel", thanh độ tin cậy dạng segment
- **PIXEL VIEW** — bật/tắt chế độ xem ảnh pixel hóa
- Lịch sử quét (localStorage), tải ảnh kết quả về máy

## Ghi chú

- OCR dùng CPU; lần đầu chạy EasyOCR sẽ tải ~100MB model (chỉ một lần).
- Ảnh người dùng không được lưu lại trên server (chỉ xử lý trong RAM).
