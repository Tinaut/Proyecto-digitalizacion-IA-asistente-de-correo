#!/usr/bin/env bash
# Para la web del taller:   bash parar.sh
cd "$(dirname "$0")"
docker compose down && echo "  ✅ Web parada."
