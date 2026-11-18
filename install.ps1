# 一行安裝（Windows PowerShell）
#
# 用法：
#   irm https://raw.githubusercontent.com/jeff79213-baba/ai-ai-gogogo/main/install.ps1 | iex
#
# 這個腳本只做四件事：
#   1. 檢查 git / Python 是否存在
#   2. 把 repo 下載到指定資料夾
#   3. 執行硬體偵測
#   4. 印出結果
#
# 它「不會」安裝任何模型、不會寫入系統設定、不會要求管理員權限。

$ErrorActionPreference = "Stop"

$RepoUrl  = "https://github.com/jeff79213-baba/ai-ai-gogogo.git"
$TargetDir = if ($env:AI_GOGOGO_DIR) { $env:AI_GOGOGO_DIR } else { Join-Path $HOME "ai-ai-gogogo" }

Write-Host ""
Write-Host "=== AI 短片自動化：安裝與體檢 ===" -ForegroundColor Cyan
Write-Host ""

# ── 1. 檢查 git
$git = Get-Command git -ErrorAction SilentlyContinue
if (-not $git) {
    Write-Host "[缺少] git" -ForegroundColor Red
    Write-Host "請先安裝 Git：https://git-scm.com/download/win"
    Write-Host "或執行：winget install Git.Git"
    exit 1
}
Write-Host "[OK] git" -ForegroundColor Green

# ── 2. 檢查 Python
$python = $null
foreach ($cand in @("python", "py")) {
    $c = Get-Command $cand -ErrorAction SilentlyContinue
    if ($c) { $python = $cand; break }
}
if (-not $python) {
    Write-Host "[缺少] Python" -ForegroundColor Red
    Write-Host "請先安裝 Python 3.10 以上：https://www.python.org/downloads/"
    Write-Host "或執行：winget install Python.Python.3.12"
    exit 1
}
Write-Host "[OK] Python" -ForegroundColor Green

# ── 3. 取得 repo
if (Test-Path (Join-Path $TargetDir ".git")) {
    Write-Host "[更新] 既有目錄，執行 git pull"
    Push-Location $TargetDir
    git pull --quiet
    Pop-Location
} elseif (Test-Path $TargetDir) {
    Write-Host "[警告] $TargetDir 已存在但不是 git 目錄，改用子資料夾"
    $TargetDir = Join-Path $TargetDir "ai-ai-gogogo"
    git clone --quiet $RepoUrl $TargetDir
} else {
    Write-Host "[下載] $RepoUrl"
    git clone --quiet $RepoUrl $TargetDir
}
Write-Host "[OK] 已就緒：$TargetDir" -ForegroundColor Green
Write-Host ""

# ── 4. 硬體偵測
Write-Host "開始偵測這台電腦的規格（唯讀，不會安裝任何東西）..." -ForegroundColor Cyan
Write-Host ""
Push-Location $TargetDir
& $python "diagnose/detect.py"
Pop-Location

Write-Host ""
Write-Host "=== 完成 ===" -ForegroundColor Cyan
Write-Host "請把上面的「體檢報告」貼給你的 AI agent，或自行依建議繼續。"
Write-Host "資料夾位置：$TargetDir"
