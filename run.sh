#!/usr/bin/env bash
# Chạy bot trên Linux / VPS
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Chưa có python3. Cài bằng: apt update && apt install -y python3"
  exit 1
fi

mkdir -p data
export PORT="${PORT:-8080}"
export DATA_DIR="${DATA_DIR:-$(pwd)/data}"

echo "Mở http://IP-SERVER:${PORT} để điền bot token + API key"
exec python3 main.py
