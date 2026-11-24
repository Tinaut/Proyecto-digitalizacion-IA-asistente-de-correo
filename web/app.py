"""
Servidor web del taller «Gemini en tu correo».

    Navegador  ->  este servidor (Flask)  ->  gemini_lab.py  ->  API de Gemini

La clave de Gemini solo existe aquí, en el servidor (archivo .env). El navegador nunca la ve.
"""

import json
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env")

import analizador  # noqa: E402  (se importan después de cargar .env)
import bandeja  # noqa: E402
from gemini_lab import (  # noqa: E402
    ErrorGemini, gemini_configurado, listar_modelos, modelo_por_defecto, modelos_recomendados,
)
from reglas import POR_DEFECTO, REGLAS, clasificar_con_reglas  # noqa: E402

MAX_CARACTERES = 6000

app = Flask(__name__, static_folder=str(BASE / "static"), static_url_path="/static")


class PeticionIncorrecta(Exception):
    pass


@app.errorhandler(ErrorGemini)
def error_gemini(err):
    return jsonify({"error": str(err)}), 502


@app.errorhandler(PeticionIncorrecta)
def error_peticion(err):
    return jsonify({"error": str(err)}), 400


def _leer_parametros():
    """Valida lo que llega del navegador antes de llamar a Gemini."""
    datos = request.get_json(silent=True) or {}
    texto = str(datos.get("texto", "")).strip()
    if not texto:
        raise PeticionIncorrecta("El texto está vacío.")
    if len(texto) > MAX_CARACTERES:
        raise PeticionIncorrecta(f"El texto es demasiado largo (máximo {MAX_CARACTERES} caracteres).")

    modelo = str(datos.get("modelo", "")).strip()
    if not modelo:
        raise PeticionIncorrecta("No se ha elegido modelo.")

    try:
        temperatura = float(datos.get("temperatura", 0.2))
        top_p = float(datos.get("top_p", 0.95))
    except (TypeError, ValueError):
        raise PeticionIncorrecta("Temperatura y Top P deben ser números.")
    if not 0 <= temperatura <= 2:
        raise PeticionIncorrecta("La temperatura debe estar entre 0 y 2.")
    if not 0 < top_p <= 1:
        raise PeticionIncorrecta("Top P debe estar entre 0 y 1.")
    return texto, modelo, temperatura, top_p


@app.get("/")
def inicio():
    return send_from_directory(BASE / "static", "index.html")


@app.get("/api/estado")
def estado():
    respuesta = {"gemini": gemini_configurado(), "gmail": bandeja.gmail_disponible(),
                 "gmail_cuenta": "", "gmail_error": None,
                 "modelos": [], "recomendados": [], "modelo_por_defecto": "", "error": None}
    if respuesta["gmail"]:
        try:
            respuesta["gmail_cuenta"] = bandeja.cuenta_gmail()
        except Exception as err:
            respuesta["gmail_error"] = str(err)
    if respuesta["gemini"]:
        try:
            modelos = listar_modelos()
            respuesta["modelos"] = modelos
            respuesta["recomendados"] = modelos_recomendados(modelos)
            respuesta["modelo_por_defecto"] = modelo_por_defecto(modelos)
        except ErrorGemini as err:
            respuesta["error"] = str(err)
    return jsonify(respuesta)


@app.get("/api/ejemplos")
def ejemplos():
    with open(BASE / "datos" / "correos_prueba.json", encoding="utf-8") as f:
        return jsonify(json.load(f))


@app.post("/api/clasificar")
def api_clasificar():
    texto, modelo, temperatura, top_p = _leer_parametros()
    resultado = analizador.clasificar(texto, modelo, temperatura, top_p)
    resultado["reglas"] = clasificar_con_reglas(texto)
    return jsonify(resultado)


@app.post("/api/responder")
def api_responder():
    return jsonify(analizador.responder(*_leer_parametros()))


@app.post("/api/libre")
def api_libre():
    return jsonify(analizador.prompt_libre(*_leer_parametros()))


@app.get("/api/reglas")
def api_reglas():
    """Reglas originales de reglas.py, para mostrarlas y editarlas en la web."""
    return jsonify({"reglas": [{"categoria": c, "palabras": p} for c, p in REGLAS], "por_defecto": POR_DEFECTO})


@app.get("/api/bandeja")
def api_bandeja():
    if not bandeja.gmail_disponible():
        return jsonify({"error": "Gmail no está conectado en este equipo: falta el permiso (script/config/token.json). "
                                 "Avisa a los ponentes."}), 403
    try:
        maximo = min(max(int(request.args.get("max", 10)), 1), 25)
        return jsonify({"correos": bandeja.listar_no_leidos(maximo)})
    except Exception as err:
        return jsonify({"error": f"No se pudo leer Gmail: {err}"}), 502


if __name__ == "__main__":
    puerto = 3000  # fijo: es el que publica docker-compose.yml
    print(f"\n  Abre en el navegador:  http://localhost:{puerto}\n")
    # debug=False para no exponer la consola de depuración de Flask.
    # use_reloader=True para que al editar un .py se reinicie solo.
    app.run(host="0.0.0.0", port=puerto, debug=False, use_reloader=True)
