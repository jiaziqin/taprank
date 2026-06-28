@echo off
title TapRank Server
cd /d "%~dp0"

:: 开放防火墙端口（首次需要管理员权限）
netsh advfirewall firewall show rule name="TapRank-5000" >nul 2>&1
if errorlevel 1 (
    echo [提示] 正在添加防火墙规则...
    netsh advfirewall firewall add rule name="TapRank-5000" dir=in action=allow protocol=TCP localport=5000 >nul 2>&1
    if errorlevel 1 (
        echo [警告] 防火墙规则添加失败，请右键以管理员身份运行此脚本
    ) else (
        echo [OK] 防火墙规则已添加
    )
)

:: 启动服务
python serve.py
pause
