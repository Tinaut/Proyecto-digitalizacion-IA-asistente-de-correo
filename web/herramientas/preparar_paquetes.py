#!/usr/bin/env python3
"""
Crea un zip listo para usar por cada alumno, con su clave de Gemini y su permiso de Gmail ya puestos.

Uso (desde la carpeta web/):   python3 herramientas/preparar_paquetes.py

Necesita:
  - web/paquetes/alumnos.conf   →  una línea por alumno:  nombre;clave_gemini
  - web/tokens/NOMBRE.json      →  creado con:  bash obtener_token.sh NOMBRE

Resultado:  web/dist/taller-NOMBRE.zip

Solo usa Python estándar (no hace falta instalar nada).
"""

import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent
PROYECTO = WEB.parent
CONF = WEB / "paquetes" / "alumnos.conf"
TOKENS = WEB / "tokens"
SALIDA = WEB / "dist"
RAIZ_ZIP = "taller-gemini"
# Ajustes que se copian de NUESTRO web/.env a los paquetes (si tienen valor)
AJUSTES_MODELOS = {"GEMINI_MODELS", "GEMINI_MODEL_DEFAULT", "GEMINI_MODELS_RECOMENDADOS", "GEMINI_MODELS_EXCLUIDOS"}

EXCLUIR_CARPETAS = {"__pycache__", "venv", ".venv", "node_modules", ".git", "tokens", "paquetes", "dist",
                    "herramientas"}
EXCLUIR_ARCHIVOS = {".env", "token.json", "credentials.json", "api_key_gemini.txt",
                    "obtener_token.sh", "docker-compose.herramientas.yml",
                    "PREPARACION_2_DIAS_ANTES.md", "PRUEBA_EN_CASA.md", "ARCHIVOS.md",
                    "GUIA.md", "README.md"}   # el alumno solo recibe docs/GUIA_ALUMNO.md

LEEME = """GEMINI EN TU CORREO · Taller de Digitalización
==============================================

Cuenta de Gmail del taller: {cuenta}

PARA EMPEZAR (en una terminal, dentro de la carpeta donde descomprimiste el zip):

    bash taller-gemini/web/iniciar.sh

Se abrirá el navegador en http://localhost:3000

PARA TERMINAR:

    bash taller-gemini/web/parar.sh

Si algo falla: taller-gemini/web/docs/GUIA_ALUMNO.md

(Paquete generado el {fecha}. El permiso de Gmail caduca a los 7 días.)
"""


def salir(mensaje):
    print(f"\n❌ {mensaje}\n")
    sys.exit(1)


def leer_env(ruta: Path) -> dict:
    datos = {}
    if ruta.is_file():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            if "=" in linea and not linea.lstrip().startswith("#"):
                clave, valor = linea.split("=", 1)
                datos[clave.strip()] = valor.strip()
    return datos


def crear_env(clave_gemini: str) -> str:
    """Parte de .env.example, pone la clave del alumno y copia nuestra configuración de modelos."""
    nuestro = leer_env(WEB / ".env")
    lineas = []
    for linea in (WEB / ".env.example").read_text(encoding="utf-8").splitlines():
        clave = linea.split("=", 1)[0].strip() if "=" in linea and not linea.startswith("#") else ""
        if clave == "GEMINI_API_KEY":
            linea = f"GEMINI_API_KEY={clave_gemini}"
        elif clave in AJUSTES_MODELOS and nuestro.get(clave):
            linea = f"{clave}={nuestro[clave]}"
        lineas.append(linea)
    return "\n".join(lineas) + "\n"


def leer_alumnos():
    if not CONF.is_file():
        salir(f"No existe {CONF.relative_to(PROYECTO)}.\n   Copia paquetes/alumnos.conf.example como paquetes/alumnos.conf y rellénalo.")
    alumnos = []
    for n, linea in enumerate(CONF.read_text(encoding="utf-8").splitlines(), 1):
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        partes = [p.strip() for p in linea.split(";")]
        if len(partes) != 2:
            salir(f"alumnos.conf, línea {n}: el formato es  nombre;clave_gemini")
        nombre, clave = partes
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", nombre):
            salir(f"alumnos.conf, línea {n}: el nombre «{nombre}» solo puede tener letras, números, - y _")
        if len(clave) < 20 or clave.lower().startswith("tu_"):
            salir(f"alumnos.conf, línea {n}: la clave de Gemini de «{nombre}» parece vacía o incompleta")
        alumnos.append((nombre, clave))
    if not alumnos:
        salir("alumnos.conf no tiene ningún alumno.")
    return alumnos


def archivos_del_proyecto():
    """Lo que necesita la web: la carpeta web/ y el código del compañero en script/src/."""
    for carpeta in (WEB, PROYECTO / "script" / "src"):
        for ruta in sorted(carpeta.rglob("*")):
            relativa = ruta.relative_to(PROYECTO)
            if any(parte in EXCLUIR_CARPETAS for parte in relativa.parts):
                continue
            if ruta.is_file() and ruta.name not in EXCLUIR_ARCHIVOS:
                yield ruta, relativa


def main():
    alumnos = leer_alumnos()

    # Comprobar antes de crear nada
    for nombre, _ in alumnos:
        if not (TOKENS / f"{nombre}.json").is_file():
            salir(f"Falta el permiso de Gmail de «{nombre}».  Créalo con:  bash obtener_token.sh {nombre}")

    SALIDA.mkdir(exist_ok=True)
    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
    print()
    for nombre, clave in alumnos:
        cuenta_archivo = TOKENS / f"{nombre}.cuenta"
        cuenta = cuenta_archivo.read_text(encoding="utf-8").strip() if cuenta_archivo.is_file() else "¿?"
        destino = SALIDA / f"taller-{nombre}.zip"

        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
            for ruta, relativa in archivos_del_proyecto():
                z.write(ruta, f"{RAIZ_ZIP}/{relativa}")
            z.writestr(f"{RAIZ_ZIP}/web/.env", crear_env(clave))
            z.write(TOKENS / f"{nombre}.json", f"{RAIZ_ZIP}/script/config/token.json")
            z.writestr("LEEME.txt", LEEME.format(cuenta=cuenta, fecha=fecha))

        print(f"  ✅ {destino.relative_to(PROYECTO)}   →  Gmail: {cuenta}")

    print("\n  Estos zips contienen claves y permisos: pásalos solo por USB o Drive privado,")
    print("  y bórralos cuando termine el taller.\n")


if __name__ == "__main__":
    main()
