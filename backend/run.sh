#!/bin/bash
uv run fastapi dev opnp4nb/main.py --host 0.0.0.0 --proxy-headers --forwarded-allow-ips="*" --port 8000

