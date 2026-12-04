@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem 결제가 아니면 묻지 않고 진행. 매번 허가를 받으려면 auto 를 default 로 바꾼다.
set MAKELONG_MODE=auto
start "" http://localhost:8773
python server.py
