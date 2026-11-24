"""
Módulo de operaciones con la API de Gmail.
Lectura de correos, gestión de etiquetas (labels) y creación de borradores (drafts) asociados a hilos.
"""

import base64
from email.mime.text import MIMEText
from typing import Dict, List, Optional, Tuple

def list_unread_messages(service, max_results: int = 5) -> List[Dict]:
    """Obtiene los IDs de los correos no leídos en la bandeja de entrada."""
    results = service.users().messages().list(
        userId='me',
        q='is:unread label:INBOX',
        maxResults=max_results
    ).execute()
    return results.get('messages', [])

def _extract_body_from_payload(payload: Dict) -> str:
    """Extrae y decodifica el texto del cuerpo del correo recursivamente."""
    body_text = ""
    
    # Si contiene datos directos
    if 'body' in payload and 'data' in payload['body']:
        data = payload['body']['data']
        try:
            return base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
        except Exception:
            pass

    # Si contiene partes anidadas (multipart)
    parts = payload.get('parts', [])
    for part in parts:
        mime_type = part.get('mimeType', '')
        if mime_type == 'text/plain' and 'data' in part.get('body', {}):
            try:
                return base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='ignore')
            except Exception:
                pass
        elif mime_type == 'text/html' and not body_text and 'data' in part.get('body', {}):
            try:
                body_text = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='ignore')
            except Exception:
                pass
        elif 'parts' in part:
            sub_body = _extract_body_from_payload(part)
            if sub_body:
                return sub_body

    return body_text

def get_message_details(service, msg_id: str) -> Dict:
    """
    Obtiene todos los detalles de un correo por su ID:
    Remitente, Asunto, Fecha, Message-ID para threading, y texto del cuerpo.
    """
    msg = service.users().messages().get(
        userId='me',
        id=msg_id,
        format='full'
    ).execute()

    payload = msg.get('payload', {})
    headers = payload.get('headers', [])

    header_dict = {h['name'].lower(): h['value'] for h in headers}
    
    sender = header_dict.get('from', 'Desconocido')
    subject = header_dict.get('subject', '(Sin Asunto)')
    date = header_dict.get('date', '')
    message_id_header = header_dict.get('message-id', '')
    thread_id = msg.get('threadId', msg_id)

    body = _extract_body_from_payload(payload).strip()

    return {
        'id': msg_id,
        'thread_id': thread_id,
        'sender': sender,
        'subject': subject,
        'date': date,
        'message_id_header': message_id_header,
        'body': body or "(Cuerpo del correo vacío o en formato no textual)",
        'snippet': msg.get('snippet', '')
    }

def ensure_label_exists(service, label_name: str) -> str:
    """
    Verifica si una etiqueta (label) existe en la cuenta de Gmail.
    Si no existe, la crea con visibilidad en la lista y retorna su ID.
    """
    labels_resp = service.users().labels().list(userId='me').execute()
    existing_labels = labels_resp.get('labels', [])

    for lbl in existing_labels:
        if lbl['name'].lower() == label_name.lower():
            return lbl['id']

    # Crear nueva etiqueta
    new_label_body = {
        'name': label_name,
        'labelListVisibility': 'labelShow',
        'messageListVisibility': 'show'
    }
    created = service.users().labels().create(userId='me', body=new_label_body).execute()
    return created['id']

def apply_label_to_message(service, msg_id: str, label_id: str) -> None:
    """Añade una etiqueta a un mensaje específico."""
    service.users().messages().modify(
        userId='me',
        id=msg_id,
        body={'addLabelIds': [label_id]}
    ).execute()

def create_reply_draft(
    service,
    thread_id: str,
    original_message_id_header: str,
    recipient: str,
    subject: str,
    reply_body: str
) -> Dict:
    """
    Crea un borrador (Draft) en Gmail dentro del mismo hilo del correo entrante.
    Configura adecuadamente las cabeceras In-Reply-To y References para mantener el hilo.
    """
    message = MIMEText(reply_body)
    message['To'] = recipient
    
    clean_subject = subject if subject.lower().startswith('re:') else f"Re: {subject}"
    message['Subject'] = clean_subject

    if original_message_id_header:
        message['In-Reply-To'] = original_message_id_header
        message['References'] = original_message_id_header

    # Codificar mensaje en base64 url-safe
    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')

    draft_body = {
        'message': {
            'raw': raw_message,
            'threadId': thread_id
        }
    }

    draft = service.users().drafts().create(userId='me', body=draft_body).execute()
    return draft

def mark_message_as_read(service, msg_id: str) -> None:
    """Elimina la etiqueta UNREAD del mensaje."""
    service.users().messages().modify(
        userId='me',
        id=msg_id,
        body={'removeLabelIds': ['UNREAD']}
    ).execute()
