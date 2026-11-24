"""
Módulo REUTILIZABLE de conexión con Gemini.

No sabe nada de correos: recibe un prompt y unos parámetros y devuelve el texto.
Cualquier otra app (apuntes, huerto, incidencias...) puede usar consultar_gemini()
cambiando solo el prompt.

    from gemini_lab import consultar_gemini
    r = consultar_gemini("Resume este texto: ...", modelo="gemini-...", temperatura=0.3)
    print(r["texto"], r["ms"])
"""

import os
import time

from google import genai
from google.genai import types

# Palabras que descartan modelos que no sirven para generar texto normal.
_EXCLUIR = ("embedding", "tts", "image", "live", "audio", "native", "vision", "aqa")

ESPERAS_REINTENTO = [3, 8]            # segundos de espera antes del 2.º y del 3.er intento
INTENTOS = len(ESPERAS_REINTENTO) + 1
ERRORES_PASAJEROS = (500, 503, 504)   # saturación o tiempo agotado en Google (no 429: gastaría más cuota)

_cliente = None
_modelos_cache = None


class ErrorGemini(Exception):
    """Error con un mensaje entendible para mostrar en la web."""


def _obtener_cliente():
    global _cliente
    if _cliente is None:
        clave = os.getenv("GEMINI_API_KEY", "").strip().strip('"')
        if not clave or clave.lower().startswith("tu_"):
            raise ErrorGemini("Falta la clave: pon tu GEMINI_API_KEY en el archivo web/.env")
        # Timeout de 60 s (en milisegundos) para que la web nunca se quede colgada.
        _cliente = genai.Client(api_key=clave, http_options=types.HttpOptions(timeout=60_000))
    return _cliente


def gemini_configurado() -> bool:
    try:
        _obtener_cliente()
        return True
    except ErrorGemini:
        return False


def _traducir_error(err: Exception) -> str:
    codigo = getattr(err, "code", None)
    texto = str(err)
    if codigo == 429 or "RESOURCE_EXHAUSTED" in texto:
        return "Has alcanzado el límite de peticiones de tu clave. Espera un minuto y vuelve a probar."
    if codigo == 404 or "NOT_FOUND" in texto:
        return "Ese modelo no existe o tu clave no tiene acceso a él. Elige otro modelo."
    if codigo == 401 or "API_KEY_INVALID" in texto or "API key not valid" in texto:
        return "La clave de Gemini no es válida. Revisa GEMINI_API_KEY en web/.env."
    if codigo == 403 or "PERMISSION_DENIED" in texto:
        return "Tu clave no tiene permiso para usar este modelo. Elige otro modelo de la lista."
    if codigo in (500, 503) or "UNAVAILABLE" in texto or "overloaded" in texto.lower():
        return "Gemini está saturado en este momento. Prueba otra vez o cambia de modelo."
    if codigo == 504 or "DEADLINE_EXCEEDED" in texto:
        return ("Gemini ha tardado demasiado y Google ha cancelado la petición. "
                "Prueba otra vez o elige un modelo «flash» más rápido.")
    if "timed out" in texto.lower() or "timeout" in texto.lower():
        return "Gemini ha tardado demasiado en responder. Prueba otra vez."
    return f"Error de Gemini: {texto[:300]}"


def listar_modelos() -> list:
    """
    Devuelve los modelos Gemini de texto disponibles para TU clave.
    Si defines GEMINI_MODELS="modelo1,modelo2" en .env se usa esa lista.
    """
    global _modelos_cache
    manual = [m.strip() for m in os.getenv("GEMINI_MODELS", "").split(",") if m.strip()]
    if manual:
        return manual
    if _modelos_cache is not None:
        return _modelos_cache

    modelos = []
    try:
        for m in _obtener_cliente().models.list():
            nombre = (m.name or "").removeprefix("models/")
            acciones = getattr(m, "supported_actions", None) or []
            if (
                nombre.startswith("gemini")
                and "generateContent" in acciones
                and not any(x in nombre for x in _EXCLUIR)
            ):
                modelos.append(nombre)
    except ErrorGemini:
        raise
    except Exception as err:
        raise ErrorGemini(_traducir_error(err))

    # Quitamos los que hemos marcado como no aptos en .env (GEMINI_MODELS_EXCLUIDOS).
    modelos = [m for m in modelos if not _esta_excluido(m)]
    # Primero los "flash" (rápidos y con más cuota gratuita), luego el resto.
    modelos.sort(key=lambda n: ("flash" not in n, "preview" in n or "exp" in n, n))
    _modelos_cache = modelos
    return modelos


def _lista_env(nombre: str) -> list:
    return [m.strip() for m in os.getenv(nombre, "").split(",") if m.strip()]


def _esta_excluido(modelo: str) -> bool:
    """GEMINI_MODELS_EXCLUIDOS admite nombres exactos o prefijos acabados en * (ej: gemini-2.5*)."""
    for patron in _lista_env("GEMINI_MODELS_EXCLUIDOS"):
        if patron.endswith("*") and modelo.startswith(patron[:-1]):
            return True
        if modelo == patron:
            return True
    return False


def modelos_recomendados(modelos: list) -> list:
    """Los de GEMINI_MODELS_RECOMENDADOS que de verdad están disponibles, en el orden del .env."""
    return [m for m in _lista_env("GEMINI_MODELS_RECOMENDADOS") if m in modelos]


def modelo_por_defecto(modelos: list) -> str:
    preferido = os.getenv("GEMINI_MODEL_DEFAULT", "").strip()
    if preferido:
        return preferido
    recomendados = modelos_recomendados(modelos)
    if recomendados:
        return recomendados[0]
    return modelos[0] if modelos else ""


def consultar_gemini(
    prompt: str,
    modelo: str,
    temperatura: float = 0.2,
    top_p: float = 0.95,
    respuesta_json: bool = False,
) -> dict:
    """
    Envía un prompt a Gemini y devuelve {"texto", "ms", "modelo", "temperatura", "top_p"}.

    - temperatura: 0 = respuestas estables / 2 = muy variadas.
    - top_p: limita las palabras candidatas según su probabilidad acumulada.
    - respuesta_json: pide a Gemini que conteste en formato JSON.
    """
    config = types.GenerateContentConfig(
        temperature=temperatura,
        top_p=top_p,
        response_mime_type="application/json" if respuesta_json else None,
    )

    inicio = time.perf_counter()
    for intento in range(1, INTENTOS + 1):
        try:
            respuesta = _obtener_cliente().models.generate_content(
                model=modelo, contents=prompt, config=config
            )
            break
        except ErrorGemini:
            raise
        except Exception as err:
            # Errores pasajeros de Google (saturación o tiempo agotado): esperamos y reintentamos.
            if getattr(err, "code", None) in ERRORES_PASAJEROS and intento < INTENTOS:
                time.sleep(ESPERAS_REINTENTO[intento - 1])
                continue
            raise ErrorGemini(_traducir_error(err))
    ms = round((time.perf_counter() - inicio) * 1000)

    texto = respuesta.text or ""
    if not texto:
        raise ErrorGemini("Gemini no ha devuelto texto (puede que la respuesta se haya bloqueado).")

    return {"texto": texto, "ms": ms, "modelo": modelo, "temperatura": temperatura, "top_p": top_p}
