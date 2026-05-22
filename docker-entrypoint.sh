#!/bin/sh
set -e
mkdir -p /app/instance /app/uploads/games /app/uploads/covers /app/uploads/videos
chmod 777 /app/instance 2>/dev/null || true
exec python run.py
