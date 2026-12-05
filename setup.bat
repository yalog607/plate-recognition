@echo off
rem PlateScan - tao moi truong ao va cai dat thu vien (Windows)
rem Dung: setup.bat          -> cai dat day du
rem       setup.bat --cpu    -> chi dung CPU, nho gon hon nhieu
cd /d %~dp0

if exist ".venv\" (
    echo [!] Thu muc .venv da ton tai. Bo qua buoc tao moi.
) else (
    echo [1/4] Tao moi truong ao .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo [x] Khong tao duoc venv. Hay kiem tra da cai Python va dang trong PATH.
        pause
        exit /b 1
    )
)

echo [2/4] Kich hoat va nang cap pip ...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip --quiet

if "%1"=="--cpu" (
    echo   -^> Che do CPU: cai torch ban nhe (khong co CUDA^)
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu --quiet
)

echo [3/4] Cai dat thu vien (ultralytics, flask, opencv, easyocr ...^) ...
pip install -r requirements.txt --quiet

echo [4/4] Gop nhat OpenCV ve ban headless (tranh xung dot lib GUI^) ...
pip uninstall -y opencv-python opencv-contrib-python 2>nul
pip install --force-reinstall --no-deps opencv-python-headless --quiet

python -c "import flask, cv2, numpy, ultralytics; print('  Kiem tra: OK')"

echo.
echo ==============================================
echo  Hoan tat! Chay ung dung:
echo      .venv\Scripts\activate
echo      python app.py
echo  Mo trinh duyet: http://127.0.0.1:5000
echo ==============================================
pause
