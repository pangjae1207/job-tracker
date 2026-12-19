@echo off
echo [1/3] Installing Python packages...
pip install -r requirements.txt

echo.
echo [2/3] Installing Playwright browser...
python -m playwright install chromium

echo.
echo [3/3] Installing React dependencies...
cd web
npm install
cd ..

echo.
if not exist .env (
    copy .env.example .env
    echo [Done] .env file created. Please edit it with your API keys.
)

echo.
echo ===================================
echo Setup complete! Run start.bat next.
echo ===================================
pause