#!/usr/bin/env bash
# PlateScan - tao moi truong ao va cai dat thu vien (Linux / macOS)
# Dung: bash setup.sh          -> cai dat day du (co ho tro GPU neu may co)
#       bash setup.sh --cpu    -> chi dung CPU, nho gon hon nhieu (~2GB thay vi ~6GB)
set -e
cd "$(dirname "$0")"

if [ -d ".venv" ]; then
    echo "[!] Thu muc .venv da ton tai. Bo qua buoc tao moi."
else
    echo "[1/4] Tao moi truong ao .venv ..."
    python3 -m venv .venv
fi

echo "[2/4] Kich hoat va nang cap pip ..."
source .venv/bin/activate
python -m pip install --upgrade pip --quiet

if [ "$1" = "--cpu" ]; then
    echo "  -> Che do CPU: cai torch ban nhe (khong co CUDA)"
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu --quiet
fi

echo "[3/4] Cai dat thu vien (ultralytics, flask, opencv, easyocr ...) ..."
pip install -r requirements.txt --quiet

echo "[4/4] Gop nhat OpenCV ve ban headless (tranh xung dot lib GUI) ..."
pip uninstall -y opencv-python opencv-contrib-python 2>/dev/null || true
pip install --force-reinstall --no-deps opencv-python-headless --quiet

python -c "import flask, cv2, numpy, ultralytics; print('  Kiem tra: flask', flask.__version__, '| cv2', cv2.__version__, '| ultralytics', ultralytics.__version__)"

echo ""
echo "=============================================="
echo " Hoan tat! Chay ung dung:"
echo "     source .venv/bin/activate"
echo "     python app.py"
echo " Mo trinh duyet: http://127.0.0.1:5000"
echo "=============================================="
