#!/usr/bin/env bash
# Arranca la web del taller con un solo comando:   bash iniciar.sh
set -uo pipefail
RUTA="$(dirname "$0")"   # cómo se llega a esta carpeta desde donde se ejecutó el comando
cd "$RUTA"

URL="http://localhost:3000"
ok()    { echo "  ✅ $1"; }
aviso() { echo "  ⚠️  $1"; }
error() { echo; echo "  ❌ $1"; echo; exit 1; }

echo
echo "  Gemini en tu correo · arrancando la web"
echo "  ----------------------------------------"

# 1. Docker
command -v docker >/dev/null 2>&1 || error "Docker no está instalado en este ordenador."
docker info >/dev/null 2>&1 || error "Docker no responde o tu usuario no tiene permiso (prueba: docker ps)."
ok "Docker funciona"

# 2. Clave de Gemini
[ -f .env ] || error "Falta el archivo web/.env con la clave de Gemini."
CLAVE=$(grep -E '^GEMINI_API_KEY=' .env | head -1 | cut -d= -f2- | tr -d '"[:space:]')
if [ -z "$CLAVE" ] || [[ "$CLAVE" == tu_* ]]; then
  error "La clave de Gemini está vacía en web/.env."
fi
ok "Clave de Gemini encontrada"

# 3. Permiso de Gmail
if [ -f ../script/config/token.json ]; then
  ok "Permiso de Gmail encontrado (pestaña Bandeja activa)"
else
  aviso "Sin permiso de Gmail: la pestaña Bandeja saldrá desactivada"
fi

# 4. Arrancar en segundo plano
echo
echo "  Arrancando (la primera vez tarda 1-2 minutos)..."
docker compose up -d --build >/tmp/taller-gemini-arranque.log 2>&1 \
  || { cat /tmp/taller-gemini-arranque.log; error "Docker no pudo arrancar la web (mensaje arriba)."; }

# 5. Esperar a que responda
responde() {
  if command -v curl >/dev/null 2>&1; then
    curl -fs -o /dev/null --max-time 2 "$URL/api/ejemplos"
  elif command -v python3 >/dev/null 2>&1; then
    python3 -c "import urllib.request as u; u.urlopen('$URL/api/ejemplos', timeout=2)" >/dev/null 2>&1
  else
    sleep 8; return 0
  fi
}
LISTA=0
for _ in $(seq 1 60); do
  if responde; then LISTA=1; break; fi
  sleep 1
done
[ "$LISTA" = 1 ] || error "La web no responde. Mira el error con:  docker compose logs"
ok "Web funcionando"

# 6. Abrir el navegador
echo
echo "  👉 Abre:  $URL"
(xdg-open "$URL" >/dev/null 2>&1 &) || true
echo
echo "  Para pararla:          bash $RUTA/parar.sh"
echo "  Para ver los mensajes: docker compose -f $RUTA/docker-compose.yml logs -f"
echo
