"""
Pestaña "Bandeja del taller": lee correos NO LEÍDOS de Gmail en modo SOLO LECTURA.

- Reutiliza las funciones de lectura del script del compañero (script/src/gmail_service.py)
  sin modificar ese archivo.
- No pone etiquetas, no crea borradores y no marca como leído.
- Solo funciona si existe script/config/token.json: cada alumno lo recibe en su paquete
  (creado con obtener_token.sh). Cada uno ve la bandeja de SU cuenta del taller.
  No abre nunca el navegador para pedir permisos: si no hay token, la pestaña sale desactivada.
"""

import html
import importlib.util
import os
import re
from pathlib import Path

CARPETA_SCRIPT = Path(os.getenv("SCRIPT_DIR", Path(__file__).resolve().parent.parent / "script"))
TOKEN = CARPETA_SCRIPT / "config" / "token.json"
ARCHIVO_GMAIL = CARPETA_SCRIPT / "src" / "gmail_service.py"

_servicio = None
_gmail = None


def gmail_disponible() -> bool:
    return TOKEN.is_file() and ARCHIVO_GMAIL.is_file()


def _modulo_gmail():
    """Carga gmail_service.py del compañero tal cual, sin copiarlo ni cambiarlo."""
    global _gmail
    if _gmail is None:
        spec = importlib.util.spec_from_file_location("gmail_service", ARCHIVO_GMAIL)
        _gmail = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_gmail)
    return _gmail


def _obtener_servicio():
    global _servicio
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    if _servicio is not None:
        return _servicio
    if not gmail_disponible():
        raise RuntimeError("Gmail no está conectado en este equipo (falta script/config/token.json).")

    from google.auth.exceptions import RefreshError

    caducado = ("El permiso de Gmail ha caducado o se ha revocado. "
                "Genera uno nuevo con:  bash obtener_token.sh NOMBRE")
    creds = Credentials.from_authorized_user_file(str(TOKEN))
    if not creds.valid:
        if creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())  # se renueva en memoria, no se toca el archivo
            except RefreshError:
                raise RuntimeError(caducado)
        else:
            raise RuntimeError(caducado)
    _servicio = build("gmail", "v1", credentials=creds, cache_discovery=False)
    return _servicio


def cuenta_gmail() -> str:
    """Correo de la cuenta conectada, para comprobar que cada alumno tiene la suya."""
    return _obtener_servicio().users().getProfile(userId="me").execute().get("emailAddress", "")


def listar_no_leidos(maximo: int = 10) -> list:
    servicio = _obtener_servicio()
    gmail = _modulo_gmail()
    correos = []
    for info in gmail.list_unread_messages(servicio, max_results=maximo):
        d = gmail.get_message_details(servicio, info["id"])
        correos.append({
            "id": d["id"],
            "remitente": d["sender"],
            "asunto": d["subject"],
            "fecha": d["date"],
            "cuerpo": _texto_plano(d["body"])[:6000],
        })
    return correos


def _texto_plano(cuerpo: str) -> str:
    """Si el correo solo venía en HTML, quitamos las etiquetas para leerlo mejor."""
    if "<" not in cuerpo or ">" not in cuerpo:
        return cuerpo
    sin_estilos = re.sub(r"(?is)<(script|style).*?</\1>", " ", cuerpo)
    con_saltos = re.sub(r"(?i)<br\s*/?>|</p>|</div>", "\n", sin_estilos)
    texto = html.unescape(re.sub(r"<[^>]+>", " ", con_saltos))
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", texto)).strip()
