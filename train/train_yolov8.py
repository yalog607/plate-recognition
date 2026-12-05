"""Fine-tune YOLOv8 cho bai toan phat hien bien so xe.

Cach dung:
    python train/train_yolov8.py --data dataset/data.yaml --model yolov8s.pt --epochs 100

Sau khi train xong, copy file weights tot nhat ve thu muc models/:
    cp runs/detect/train/weights/best.pt models/best.pt

Goi y dataset (public, mien phi):
    - Roboflow: tim "Vietnamese License Plate" hoac "License Plate Detection"
      https://universe.roboflow.com/  (xuat dinh dang YOLOv8 -> data.yaml san co)
    - CCPD (Trung Quoc, lon): https://github.com/detectRecog/CCPD
"""

import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Fine-tune YOLOv8 license plate detector")
    parser.add_argument("--data", type=str, required=True, help="Duong dan den data.yaml")
    parser.add_argument("--model", type=str, default="yolov8s.pt", help="yolov8n/s/m/l/x.pt")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--name", type=str, default="plate-yolov8")
    args = parser.parse_args()

    from ultralytics import YOLO

    model = YOLO(args.model)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        name=args.name,
        patience=20,
    )

    best = Path("runs/detect") / args.name / "weights" / "best.pt"
    print("\nHoan tat train. Copy weights vao thu muc models/ cua web:")
    print(f"    cp {best} models/best.pt")
    print("Sau do chay lai: python app.py  (badge MODEL se chuyen thanh YOLOv8)")


if __name__ == "__main__":
    main()
