#!/usr/bin/env bash
# Genera el permiso de Gmail de una cuenta del taller usando Docker.
# Uso:   bash obtener_token.sh alumno1
set -euo pipefail
cd "$(dirname "$0")"

NOMBRE="${1:-}"
if [ -z "$NOMBRE" ]; then
  echo "Uso: bash obtener_token.sh NOMBRE    (ejemplo: bash obtener_token.sh alumno1)"
  exit 1
fi

if [ ! -f ../script/config/credentials.json ]; then
  echo "❌ Falta script/config/credentials.json (pídeselo al compañero que creó el proyecto de Google Cloud)."
  exit 1
fi

if ! docker info >/dev/null 2>&1; then
  echo "❌ Docker no responde. ¿Está instalado y arrancado? ¿Tu usuario puede usarlo sin sudo?"
  exit 1
fi

mkdir -p tokens
# --user: los archivos creados son de tu usuario, no de root
docker compose -f docker-compose.herramientas.yml build token
docker compose -f docker-compose.herramientas.yml run --rm --service-ports \
  --user "$(id -u):$(id -g)" token "$NOMBRE"
