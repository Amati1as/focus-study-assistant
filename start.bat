@echo off
rem 专注学习助手 - 启动脚本（无控制台窗口）
cd /d "%~dp0"
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw -m focus_study
) else (
    python -m focus_study
)
