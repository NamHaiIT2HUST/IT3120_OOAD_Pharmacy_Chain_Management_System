# Khởi chạy PCMS Web MVP (Backend FastAPI :8000 + Frontend Vite :5173) chỉ với 1 lệnh
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "=== Khởi động PCMS Backend (http://localhost:8000) ===" -ForegroundColor Green
$backendProc = Start-Process -FilePath "python" -ArgumentList "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000" -WorkingDirectory "$root\backend" -PassThru

Write-Host "=== Khởi động PCMS Frontend (http://localhost:5173) ===" -ForegroundColor Cyan
$frontendProc = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173" -WorkingDirectory "$root\frontend" -PassThru

Write-Host ""
Write-Host "PCMS MVP đang chạy:" -ForegroundColor Yellow
Write-Host "  - Web App  : http://localhost:5173"
Write-Host "  - API Docs : http://localhost:8000/docs"
Write-Host "  - Tài khoản: admin / duocsi_cg / quanly_cg / kho_cg / muahang_tk (Mật khẩu: 123456)"
Write-Host ""
Write-Host "Nhấn Enter để dừng cả 2 dịch vụ..." -ForegroundColor Gray
Read-Host | Out-Null

Stop-Process -Id $backendProc.Id -Force -ErrorAction SilentlyContinue
Stop-Process -Id $frontendProc.Id -Force -ErrorAction SilentlyContinue
Write-Host "Đã dừng PCMS MVP." -ForegroundColor Green
