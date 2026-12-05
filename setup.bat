@echo off
rem PlateScan - tao moi truong ao va cai dat thu vien (Windows)
rem Dung: setup.bat          -> cai dat day du
rem       setup.bat --cpu    -> chi dung CPU, nho gon hon nhieu
rem Can Python chinh thuc tu python.org (khong dung Python cua MSYS2/MinGW).
cd /d "%~dp0"

set "VPY=.venv\Scripts\python.exe"
set "CHECK_WIN=import sys, sysconfig; sys.exit(0 if sysconfig.get_platform().startswith('win') else 1)"

if exist ".venv\" goto check_venv

echo [1/4] Tao moi truong ao .venv ...
rem Uu tien Python 3.12 qua py launcher, khong co thi dung "python" trong PATH
py -3.12 -c "%CHECK_WIN%" >nul 2>&1
if errorlevel 1 goto use_path_python
py -3.12 -m venv .venv
if errorlevel 1 goto err_create
goto check_venv

:use_path_python
python -c "%CHECK_WIN%" >nul 2>&1
if errorlevel 1 goto err_python
python -m venv .venv
if errorlevel 1 goto err_create

:check_venv
if not exist "%VPY%" goto err_venv
"%VPY%" -c "%CHECK_WIN%"
if errorlevel 1 goto err_venv

echo [2/4] Nang cap pip ...
"%VPY%" -m pip install --upgrade pip --quiet
if errorlevel 1 goto err_install

if not "%~1"=="--cpu" goto requirements
echo   -^> Che do CPU: cai torch ban nhe (khong co CUDA)
"%VPY%" -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu --quiet
if errorlevel 1 goto err_install

:requirements
echo [3/4] Cai dat thu vien (ultralytics, flask, opencv, easyocr ...) ...
"%VPY%" -m pip install -r requirements.txt --quiet
if errorlevel 1 goto err_install

echo [4/4] Gop nhat OpenCV ve ban headless (tranh xung dot lib GUI) ...
"%VPY%" -m pip uninstall -y opencv-python opencv-contrib-python 2>nul
"%VPY%" -m pip install --force-reinstall --no-deps opencv-python-headless --quiet
if errorlevel 1 goto err_install

"%VPY%" -c "import flask, cv2, numpy, ultralytics, easyocr; print('  Kiem tra: OK')"
if errorlevel 1 goto err_import

echo.
echo ==============================================
echo  Hoan tat! Chay ung dung:
echo      .venv\Scripts\python.exe app.py
echo  Mo trinh duyet: http://127.0.0.1:5000
echo ==============================================
pause
exit /b 0

:err_python
echo [x] Khong tim thay Python chinh thuc cho Windows.
echo     Cai Python 3.12 tu https://www.python.org/downloads/ roi chay lai.
goto fail

:err_create
echo [x] Khong tao duoc moi truong ao .venv.
goto fail

:err_venv
echo [x] Thu muc .venv bi hong hoac duoc tao bang Python MSYS2/MinGW.
echo     Xoa thu muc .venv roi chay lai setup.bat.
goto fail

:err_install
echo [x] Cai dat that bai. Xem thong bao loi cua pip o ben tren.
goto fail

:err_import
echo [x] Da cai dat nhung khong import duoc thu vien. Xem loi o ben tren.

:fail
pause
exit /b 1
