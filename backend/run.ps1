#!/usr/bin/env pwsh
# Windows-Pendant zu run.sh: erst migrieren, dann starten.
# $ErrorActionPreference wirkt nicht auf Exit-Codes externer Programme (erst ab
# PS 7.3 via $PSNativeCommandUseErrorActionPreference), daher der explizite
# $LASTEXITCODE-Check als Ersatz fuer "set -e".
Set-Location -LiteralPath $PSScriptRoot

uv run alembic upgrade head
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

uv run fastapi dev opnp4nb/main.py --host 0.0.0.0 --proxy-headers '--forwarded-allow-ips=*' --port 8000
exit $LASTEXITCODE
