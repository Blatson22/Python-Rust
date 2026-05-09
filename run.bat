@echo off
REM =====================================================
REM  Rust + Python App - Build & Run
REM  Uso: run.bat
REM =====================================================
cd /d "%~dp0"

echo ==================================
echo   Rust + Python App
echo   Build ^& Run
echo ==================================
echo.

REM ── 1. Compilar Rust ──
echo [1/2] Building Rust library...
cd rust_core
cargo build --release
if %ERRORLEVEL% neq 0 (
    echo [!] Rust build failed!
    pause
    exit /b 1
)
cd ..

echo.
echo [2/2] Starting Python server...
echo.
REM ── 2. Iniciar servidor Python ──
python server.py

pause