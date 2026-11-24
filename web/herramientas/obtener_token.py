"""
Genera el permiso de Gmail (token) de UNA cuenta del taller, sin instalar Python en el PC.

Se ejecuta dentro de Docker con:   bash obtener_token.sh alumno1

1. Muestra un enlace.
2. Lo abres en el navegador e inicias sesión con la cuenta del taller.
3. Guarda el permiso en web/tokens/alumno1.json y el correo en web/tokens/alumno1.cuenta

El permiso es de SOLO LECTURA (gmail.readonly): con él no se puede borrar, enviar ni modificar nada.
"""

import os
import re
import sys
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

PERMISOS = ["https://www.googleapis.com/auth/gmail.readonly"]
CREDENCIALES = Path(os.getenv("SCRIPT_DIR", "/app/script")) / "config" / "credentials.json"
CARPETA_TOKENS = Path(__file__).resolve().parent.parent / "tokens"
PUERTO = int(os.getenv("PUERTO_OAUTH", "8085"))


def salir(mensaje: str):
    print(f"\n❌ {mensaje}\n")
    sys.exit(1)


def main():
    if len(sys.argv) != 2 or not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", sys.argv[1]):
        salir("Uso: bash obtener_token.sh NOMBRE   (por ejemplo: bash obtener_token.sh alumno1)")
    nombre = sys.argv[1]

    if not CREDENCIALES.is_file():
        salir("No encuentro script/config/credentials.json. Pídeselo al compañero que creó el proyecto de Google Cloud.")

    print("\n" + "=" * 64)
    print(f"  Generando permiso de Gmail para: {nombre}")
    print("=" * 64)

    flujo = InstalledAppFlow.from_client_secrets_file(str(CREDENCIALES), PERMISOS)
    credenciales = flujo.run_local_server(
        host="localhost",
        bind_addr="0.0.0.0",
        port=PUERTO,
        open_browser=False,
        authorization_prompt_message=(
            "\n1) Abre este enlace en el navegador (Ctrl + clic, o cópialo):\n\n{url}\n\n"
            "2) Inicia sesión con la CUENTA DEL TALLER de esta persona.\n"
            "3) Si aparece «Google no ha verificado esta aplicación», pulsa\n"
            "   «Continuar» (la app es nuestra y está en modo prueba).\n"
            "4) Acepta el permiso de lectura de Gmail.\n\n"
            "Esperando a que termines en el navegador..."
        ),
        success_message="Listo. Ya puedes cerrar esta pestaña y volver a la terminal.",
        prompt="select_account consent",  # deja elegir cuenta y garantiza un permiso renovable
    )

    if not credenciales.refresh_token:
        print("⚠️  Google no ha devuelto un permiso renovable. Repite el proceso si la bandeja deja de funcionar.")

    servicio = build("gmail", "v1", credentials=credenciales, cache_discovery=False)
    correo = servicio.users().getProfile(userId="me").execute().get("emailAddress", "¿?")

    CARPETA_TOKENS.mkdir(exist_ok=True)
    (CARPETA_TOKENS / f"{nombre}.json").write_text(credenciales.to_json(), encoding="utf-8")
    (CARPETA_TOKENS / f"{nombre}.cuenta").write_text(correo + "\n", encoding="utf-8")

    print("\n✅ Permiso guardado")
    print(f"   Cuenta:  {correo}")
    print(f"   Archivo: web/tokens/{nombre}.json")
    print("\n   Comprueba que el correo es el de la cuenta del taller correcta.")
    print("   Recuerda: en modo prueba, este permiso caduca a los 7 días.\n")


if __name__ == "__main__":
    main()
