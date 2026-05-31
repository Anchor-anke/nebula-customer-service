$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..
$py = Join-Path (Get-Location) ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
  Write-Host "未找到 .venv，请先按 README 创建虚拟环境并安装依赖。" -ForegroundColor Yellow
  exit 1
}
& $py -m pytest -q --cov=nebula_cs --cov-report=term-missing
& $py -m mypy nebula_cs
& $py -m ruff check nebula_cs tests
