"""
Módulo de autenticación OAuth 2.0 para la API de Gmail.
Permite autenticarse mediante navegador local y almacenar el token para ejecuciones futuras.
"""

import os
import os.path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Permisos requeridos para leer correos, crear etiquetas y crear borradores
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/gmail.compose'
]

def get_credentials_path() -> str:
    """Busca el archivo credentials.json en las rutas comunes."""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    script_dir = os.path.dirname(current_dir)
    
    candidates = [
        os.path.join(script_dir, 'config', 'credentials.json'),
        os.path.join(script_dir, 'credentials.json'),
        os.path.join(os.getcwd(), 'credentials.json')
    ]
    
    for path in candidates:
        if os.path.exists(path):
            return path
            
    raise FileNotFoundError(
        "No se encontró 'credentials.json'.\n"
        "Descarga las credenciales de tipo 'Desktop Application' desde Google Cloud Console\n"
        "y colócalas en 'script/config/credentials.json' o 'script/credentials.json'."
    )

def get_token_path() -> str:
    """Ruta donde se guarda token.json para recordar la sesión."""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    script_dir = os.path.dirname(current_dir)
    return os.path.join(script_dir, 'config', 'token.json')

def get_gmail_service():
    """
    Obtiene el cliente autenticado de la API de Gmail v1.
    Si es la primera vez, abre el navegador para iniciar sesión.
    En siguientes ejecuciones, reutiliza el token guardado.
    """
    token_path = get_token_path()
    creds = None

    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    # Si no hay credenciales válidas disponibles, inicia el flujo de autorización
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("🔄 Renovando token de sesión expirado...")
            creds.refresh(Request())
        else:
            credentials_path = get_credentials_path()
            print(f"🔑 Iniciando flujo de autorización OAuth usando: {credentials_path}")
            print("🌐 Se abrirá el navegador para que autorices el acceso a tu cuenta de Gmail...")
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)

        # Guardar credenciales para la próxima ejecución
        os.makedirs(os.path.dirname(token_path), exist_ok=True)
        with open(token_path, 'w', encoding='utf-8') as token_file:
            token_file.write(creds.to_json())
        print(f"✅ Token guardado en: {token_path}")

    return build('gmail', 'v1', credentials=creds)
