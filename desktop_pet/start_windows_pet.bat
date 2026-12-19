@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [QBee Desktop Pet] 正在检查 Node.js 环境...
where node >nul 2>nul
if %errorlevel% neq 0 (
  echo 未检测到 Node.js，请先前往 https://nodejs.org 安装 LTS 版本后再双击运行。
  pause
  exit /b 1
)
if not exist "node_modules\electron" (
  echo [QBee Desktop Pet] 首次运行，正在安装 Electron 依赖...
  call npm install
  if %errorlevel% neq 0 (
    echo 安装依赖失败，请检查网络连接后重试。
    pause
    exit /b 1
  )
)
echo [QBee Desktop Pet] 正在启动 Windows 透明桌面悬浮小人（可在右下角系统托盘右键控制/退出）...
call npm start
