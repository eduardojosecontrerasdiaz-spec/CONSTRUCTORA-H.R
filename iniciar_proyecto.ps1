# Script PowerShell para iniciar Constructora H.R
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $ScriptDir "Back-end"
$FrontendDir = Join-Path $ScriptDir "Front-end\Constructora-H.R"

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "       CONSTRUCTORA H.R - INICIO DEL SISTEMA           " -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""

# Iniciar Backend
Write-Host "[1/3] Iniciando Backend API (Flask en http://127.0.0.1:8000)..." -ForegroundColor Yellow
Start-Process -FilePath "powershell.exe" -ArgumentList "-NoExit", "-Command", "Set-Location '$BackendDir'; .\venv\Scripts\python.exe run.py"

# Iniciar Frontend
Write-Host "[2/3] Iniciando Frontend Web (React + Vite en http://localhost:5173)..." -ForegroundColor Yellow
Start-Process -FilePath "powershell.exe" -ArgumentList "-NoExit", "-Command", "Set-Location '$FrontendDir'; npm run dev"

# Esperar inicialización
Write-Host "[3/3] Esperando a que los servicios inicien..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# Abrir navegador
Write-Host "Abriendo navegador en http://localhost:5173 ..." -ForegroundColor Green
Start-Process "http://localhost:5173"

Write-Host ""
Write-Host "========================================================" -ForegroundColor Green
Write-Host "   El sistema se ha iniciado correctamente!            " -ForegroundColor Green
Write-Host "   Credenciales de acceso:                              " -ForegroundColor White
Write-Host "   - Administrador: admin@constructora-hr.com  / admin123" -ForegroundColor White
Write-Host "   - Ingeniero:     ingeniero@constructora-hr.com / ingeniero123" -ForegroundColor White
Write-Host "   - Operador:      operador@constructora-hr.com  / operador123" -ForegroundColor White
Write-Host "========================================================" -ForegroundColor Green
