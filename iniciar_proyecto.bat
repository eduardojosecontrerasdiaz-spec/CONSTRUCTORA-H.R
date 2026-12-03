@echo off
chcp 65001 > nul
title Iniciando Constructora H.R...

echo ========================================================
echo       CONSTRUCTORA H.R - INICIO DEL SISTEMA
echo ========================================================
echo.

set "BACKEND_DIR=%~dp0Back-end"
set "FRONTEND_DIR=%~dp0Front-end\Constructora-H.R"

echo [1/3] Iniciando Backend API (Flask en http://127.0.0.1:8000)...
start "Constructora H.R - Backend API" /D "%BACKEND_DIR%" cmd /k ".\venv\Scripts\python.exe run.py"

echo [2/3] Iniciando Frontend Web (React + Vite en http://localhost:5173)...
start "Constructora H.R - Frontend Web" /D "%FRONTEND_DIR%" cmd /k "npm run dev"

echo [3/3] Esperando a que los servicios inicien...
timeout /t 5 /nobreak > nul

echo Abriendo navegador en http://localhost:5173 ...
start http://localhost:5173

echo.
echo ========================================================
echo   El sistema se ha iniciado correctamente!
echo   
echo   Credenciales de acceso:
echo   - Administrador: admin@constructora-hr.com  / admin123
echo   - Ingeniero:     ingeniero@constructora-hr.com / ingeniero123
echo   - Operador:      operador@constructora-hr.com  / operador123
echo ========================================================
echo.
pause
