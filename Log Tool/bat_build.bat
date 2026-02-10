@echo off
setlocal

cd /d "%~dp0"

docker compose build
if errorlevel 1 exit /b 1

docker compose up -d
if errorlevel 1 exit /b 1

echo.
echo Log Tool is running at http://localhost:8501
echo.
docker compose ps

