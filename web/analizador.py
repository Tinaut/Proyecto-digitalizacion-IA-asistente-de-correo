"""
Analizador de correos: prepara las instrucciones (prompts) y usa el módulo genérico gemini_lab.

Los textos de las instrucciones están en la carpeta prompts/ y se leen en CADA petición:
puedes editarlos, guardar y volver a pulsar el botón sin reiniciar nada.
Las líneas que empiezan por # son comentarios y no se envían a Gemini.
"""

import json
from pathlib import Path

from gemini_lab import consultar_gemini

CARPETA_PROMPTS = Path(__file__).parent / "prompts"


def cargar_prompt(nombre: str, correo: str) -> str:
    plantilla = (CARPETA_PROMPTS / f"{nombre}.txt").read_text(encoding="utf-8")
    lineas = [l for l in plantilla.splitlines() if not l.lstrip().startswith("#")]
    return "\n".join(lineas).strip().replace("{{correo}}", correo)


def _leer_json(texto: str):
    texto = texto.strip()
    if texto.startswith("```"):
        texto = texto.strip("`")
        if texto.lower().startswith("json"):
            texto = texto[4:]
    try:
        datos = json.loads(texto)
    except json.JSONDecodeError:
        return None
    if isinstance(datos, list) and datos and isinstance(datos[0], dict):
        datos = datos[0]
    return datos if isinstance(datos, dict) else None


def clasificar(correo: str, modelo: str, temperatura: float, top_p: float) -> dict:
    prompt = cargar_prompt("clasificar", correo)
    r = consultar_gemini(prompt, modelo, temperatura, top_p, respuesta_json=True)
    datos = _leer_json(r["texto"])

    if datos is None:
        # Validamos la salida: si no es el JSON esperado, lo decimos en vez de inventar.
        r["analisis"] = None
        r["aviso"] = "Gemini no ha devuelto el JSON esperado. Se muestra el texto tal cual."
        return r

    senales = datos.get("senales") or datos.get("señales") or []
    if isinstance(senales, str):
        senales = [senales]
    r["analisis"] = {
        "categoria": str(datos.get("categoria", "¿?")).strip() or "¿?",
        "confianza": str(datos.get("confianza", "")).strip(),
        "resumen": str(datos.get("resumen", "")).strip(),
        "senales": [str(s) for s in senales][:8],
        "recomendacion": str(datos.get("recomendacion", "")).strip(),
    }
    return r


def responder(correo: str, modelo: str, temperatura: float, top_p: float) -> dict:
    return consultar_gemini(cargar_prompt("responder", correo), modelo, temperatura, top_p)


def prompt_libre(prompt: str, modelo: str, temperatura: float, top_p: float) -> dict:
    return consultar_gemini(prompt, modelo, temperatura, top_p)
