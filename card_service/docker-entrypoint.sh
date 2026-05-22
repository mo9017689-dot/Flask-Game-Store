#!/bin/sh
set -e
mkdir -p /app/instance
chmod 777 /app/instance 2>/dev/null || true
exec python run_card_service.py
