"""
Clasificador "tradicional" por palabras clave, SIN inteligencia artificial.

Sirve para comparar en el taller: un programa con if/else solo detecta palabras,
no entiende la intención del mensaje.
"""

import unicodedata

# Se comprueban en este orden. La primera regla que coincide decide la categoría.
REGLAS = [
    ("Phishing", ["verifica tu cuenta", "verificar tus datos", "contraseña", "suspendida",
                  "bloqueada", "datos bancarios", "haz clic aquí"]),
    ("Spam", ["has ganado", "premio", "gratis", "lotería", "herencia", "millonario"]),
    ("Publicidad", ["oferta", "descuento", "rebajas", "promoción", "suscríbete", "cupón"]),
]
POR_DEFECTO = "Importante"


def _normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")


def clasificar_con_reglas(correo: str) -> dict:
    texto = _normalizar(correo)
    for categoria, palabras in REGLAS:
        encontradas = [p for p in palabras if _normalizar(p) in texto]
        if encontradas:
            return {"categoria": categoria, "palabras": encontradas}
    return {"categoria": POR_DEFECTO, "palabras": []}
