"""
Módulo de integración con Gemini API.
Clasifica correos, analiza la prioridad y redacta borradores de respuesta contextuales en formato JSON.
Optimizado para máxima velocidad (sin sobrecarga de esquema en servidor) y con límite de tiempo (timeout)
para evitar bloqueos de red o congelamientos ante alta demanda.
"""

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
import json
import os
import sys
import time
from typing import List, Optional
from pydantic import BaseModel, Field

class EmailAnalysis(BaseModel):
    """Esquema de salida estructurada generado por Gemini."""
    categoria: str = Field(
        default="Consulta General",
        description="Categoría principal: Soporte Técnico, Consulta Comercial, Facturación / Pagos, Reunión / Calendario, Urgente / Crítico, Notificación / Sistema, Spam / No relevante"
    )
    prioridad: str = Field(
        default="Media",
        description="Nivel de urgencia o prioridad: Alta, Media, Baja"
    )
    resumen: str = Field(
        default="",
        description="Resumen conciso en 1 o 2 frases explicando el motivo del correo."
    )
    puntos_clave: List[str] = Field(
        default_factory=list,
        description="Lista de 2 a 4 puntos clave o preguntas que hace el remitente."
    )
    requiere_respuesta: bool = Field(
        default=True,
        description="True si el correo espera una respuesta humana; False si es un boletín, notificación automática o spam."
    )
    accion_recomendada: str = Field(
        default="",
        description="Acción sugerida para el usuario."
    )
    borrador_respuesta: Optional[str] = Field(
        default=None,
        description="Texto completo de la respuesta sugerida, con tono profesional y cordial, saludando al remitente por su nombre si se conoce, respondiendo a cada punto y listo para enviar."
    )

def _clean_json_text(text: str) -> str:
    """Elimina etiquetas de bloque de código markdown de una respuesta JSON."""
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    if text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()

def _call_gemini_modern(api_key: str, model_name: str, system_instruction: str, prompt: str) -> EmailAnalysis:
    """Llamada ultra-rápida utilizando el SDK moderno google-genai."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    
    # Usamos response_mime_type='application/json' sin response_schema estricto en servidor
    # para evitar que el compilador de gramáticas de Google se quede colgado
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            temperature=0.2,
        )
    )

    cleaned = _clean_json_text(response.text)
    data = json.loads(cleaned)
    return EmailAnalysis(**data)

def _call_gemini_legacy(api_key: str, model_name: str, system_instruction: str, prompt: str) -> EmailAnalysis:
    """Llamada utilizando el SDK google.generativeai (genai.GenerativeModel)."""
    import google.generativeai as legacy_genai

    legacy_genai.configure(api_key=api_key)
    model = legacy_genai.GenerativeModel(
        model_name=model_name,
        system_instruction=system_instruction,
        generation_config={"response_mime_type": "application/json", "temperature": 0.2}
    )
    
    response = model.generate_content(prompt)
    cleaned = _clean_json_text(response.text)
    data = json.loads(cleaned)
    return EmailAnalysis(**data)

def _execute_with_timeout(fn, timeout_seconds=20):
    """Ejecuta una función en un hilo separado garantizando que no se congele más allá del timeout."""
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(fn)
        try:
            return future.result(timeout=timeout_seconds)
        except FuturesTimeoutError:
            raise TimeoutError(f"La llamada a la API superó el límite de {timeout_seconds} segundos sin responder.")

def _is_transient_error(err: Exception) -> bool:
    """Determina si un error es temporal o de saturación."""
    msg = str(err).lower()
    return any(indicator in msg for indicator in [
        "503", "unavailable", "high demand", "overloaded", "spikes in demand", "429", "rate limit", "timeout", "límite de"
    ])

def analyze_and_draft_reply(
    sender: str,
    subject: str,
    date: str,
    body: str,
    signature_name: str = "Equipo de Soporte",
    language: str = "es"
) -> EmailAnalysis:
    """
    Envía el correo a Gemini para clasificarlo, determinar prioridad y redactar la respuesta.
    Prioriza gemini-3.8-flash, con timeout estricto de 20s y fallback automático si Google se congestiona.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "No se ha encontrado GEMINI_API_KEY en las variables de entorno.\n"
            "Configura tu clave en el archivo .env o mediante 'export GEMINI_API_KEY=tu_clave'."
        )

    # Modelos configurados en orden de prioridad solicitados por el usuario:
    # 1. Gemini 4 Argon (gemini-4-argon)
    # 2. Gemini 3.8 Flash (gemini-3.8-flash)
    # 3. Gemini Omni (gemini-omni-1.2-flash)
    # 4. Gemini 3.7 Flash (gemini-3.7-flash)
    # 5. Gemini 3.6 Flash (gemini-3.6-flash)
    preferred_model = os.getenv("GEMINI_MODEL", "gemini-4-argon")
    candidate_models = [
        preferred_model,
        "gemini-4-argon",
        "gemini-3.8-flash",
        "gemini-omni-1.2-flash",
        "gemini-3.7-flash",
        "gemini-3.6-flash"
    ]
    seen = set()
    models_to_try = [m for m in candidate_models if not (m in seen or seen.add(m))]

    system_instruction = (
        "Eres un asistente ejecutivo de correo electrónico de alto nivel. "
        "Tu labor es analizar minuciosamente los correos entrantes, clasificarlos correctamente, "
        "determinar su prioridad y redactar una respuesta profesional, empática, clara y contextualizada.\n\n"
        "Reglas:\n"
        f"1. Si el correo requiere respuesta, redacta un borrador completo en idioma '{language}'.\n"
        f"2. Firma el correo con el nombre o cargo: '{signature_name}'.\n"
        "3. Si el correo es una notificación automática, confirmación de pedido o spam, marca 'requiere_respuesta': false y deja 'borrador_respuesta': null.\n"
        "4. Si el remitente hace preguntas específicas o propone alianzas/reuniones, responde positivamente o solicita los siguientes pasos requeridos."
    )

    prompt = (
        f"DATOS DEL CORREO ENTRANTE:\n"
        f"- Remitente: {sender}\n"
        f"- Asunto: {subject}\n"
        f"- Fecha: {date}\n\n"
        f"CUERPO DEL MENSAJE:\n"
        f"\"\"\"\n{body}\n\"\"\"\n\n"
        "Devuelve ÚNICAMENTE un objeto JSON con este formato exacto:\n"
        "{\n"
        '  "categoria": "Soporte Técnico | Consulta Comercial | Facturación / Pagos | Reunión / Calendario | Urgente / Crítico | Notificación / Sistema | Spam / No relevante",\n'
        '  "prioridad": "Alta | Media | Baja",\n'
        '  "resumen": "Resumen en una frase del mensaje",\n'
        '  "puntos_clave": ["Punto clave 1", "Punto clave 2"],\n'
        '  "requiere_respuesta": true,\n'
        '  "accion_recomendada": "Acción sugerida para el usuario",\n'
        '  "borrador_respuesta": "Texto completo del correo de respuesta redactado con saludo y firma (o null si no requiere respuesta)"\n'
        "}"
    )

    MODEL_NAMES = {
        "gemini-4-argon": "Gemini 4 Argon (gemini-4-argon)",
        "gemini-3.8-flash": "Gemini 3.8 Flash (gemini-3.8-flash)",
        "gemini-omni-1.2-flash": "Gemini Omni (gemini-omni-1.2-flash)",
        "gemini-3.7-flash": "Gemini 3.7 Flash (gemini-3.7-flash)",
        "gemini-3.6-flash": "Gemini 3.6 Flash (gemini-3.6-flash)",
    }

    last_error = None

    for model_name in models_to_try:
        display_name = MODEL_NAMES.get(model_name, model_name)
        max_attempts = 2
        for attempt in range(1, max_attempts + 1):
            try:
                print(f"     ⏳ Conectando con {display_name} (intento {attempt}/{max_attempts}, máx 20s)...", flush=True)

                def call_action():
                    try:
                        return _call_gemini_modern(api_key, model_name, system_instruction, prompt)
                    except (ImportError, AttributeError):
                        return _call_gemini_legacy(api_key, model_name, system_instruction, prompt)

                # Ejecutar con timeout de 20s para que NUNCA se quede colgado
                result = _execute_with_timeout(call_action, timeout_seconds=20)
                print(f"     ✓ ¡Respuesta recibida con éxito de {display_name}!", flush=True)
                return result

            except Exception as err:
                last_error = err
                err_msg = str(err)

                if _is_transient_error(err):
                    if attempt < max_attempts:
                        print(f"     ⚠️  {display_name} no respondió a tiempo o devolvió 503. Reintentando en 3s...", flush=True)
                        time.sleep(3)
                        continue
                    else:
                        print(f"     ⚠️  {display_name} sigue ocupado. Cambiando inmediatamente al siguiente modelo de respaldo...", flush=True)
                        break
                else:
                    print(f"     ⚠️  Aviso con {display_name}: {err_msg[:120]}... Probando siguiente modelo.", flush=True)
                    break

    raise RuntimeError(f"No se pudo completar la llamada con ningún modelo. Último error: {last_error}")
