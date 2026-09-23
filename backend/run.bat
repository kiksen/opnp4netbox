@echo off
rem Windows-Pendant zu run.sh: erst migrieren, dann starten.
rem "if %errorlevel% neq 0" statt "if errorlevel 1" - letzteres greift bei
rem negativen Exit-Codes nicht.
setlocal
cd /d "%~dp0"

uv run alembic upgrade head
if %errorlevel% neq 0 exit /b %errorlevel%

uv run fastapi dev opnp4nb/main.py --host 0.0.0.0 --proxy-headers --forwarded-allow-ips="*" --port 8000
exit /b %errorlevel%
