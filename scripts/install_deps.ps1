# 使用清华源安装 QuantDesk 依赖（Windows / PowerShell）
# 用法: powershell -ExecutionPolicy Bypass -File scripts/install_deps.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

$Mirror = "https://pypi.tuna.tsinghua.edu.cn/simple"
$HostName = "pypi.tuna.tsinghua.edu.cn"

# 优先使用 conda 环境 quant
$Python = $null
if (Test-Path "D:\Anaconda3\envs\quant\python.exe") {
    $Python = "D:\Anaconda3\envs\quant\python.exe"
} elseif (Get-Command conda -ErrorAction SilentlyContinue) {
    Write-Host "未找到 quant 环境，正在创建 Python 3.11 ..."
    conda create -n quant python=3.11 -y `
        -c https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main `
        -c https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free `
        --override-channels
    $Python = "D:\Anaconda3\envs\quant\python.exe"
} else {
    $Python = (Get-Command python).Source
}

Write-Host "使用解释器: $Python"
& $Python -c "import sys; assert sys.version_info >= (3, 10), '需要 Python 3.10+，当前: ' + sys.version"

Write-Host "通过清华源安装 requirements.txt ..."
& $Python -m pip install -U pip -i $Mirror --trusted-host $HostName
& $Python -m pip install -r requirements.txt -i $Mirror --trusted-host $HostName --default-timeout 120

Write-Host "完成。启动界面: $Python scripts\run_quantdesk.py"
