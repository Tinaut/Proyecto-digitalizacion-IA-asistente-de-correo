# 🤖 Gmail AI Assistant & Classifier (Opción Script)

Script automatizado en Python que se conecta a tu cuenta de Gmail mediante la API oficial, analiza correos entrantes no leídos utilizando **Gemini 2.5 Flash**, los clasifica con etiquetas personalizadas y redacta borradores de respuesta en el mismo hilo de conversación.

---

## 🚀 Características

- **Clasificación inteligente**: Clasifica correos en categorías (`Soporte Técnico`, `Consulta Comercial`, `Facturación`, `Urgente`, `Spam`, etc.).
- **Detección de prioridad**: Determina el nivel de urgencia (`Alta`, `Media`, `Baja`) y extrae puntos clave.
- **Redacción de borradores (Human-in-the-Loop)**: Gemini redacta una respuesta cordial, completa y profesional guardándola como **Borrador (Draft)** en Gmail para que puedas revisarla antes de enviarla.
- **Mantenimiento del hilo**: Configura las cabeceras `In-Reply-To` y `References` para que el borrador quede perfectamente vinculado al correo original.
- **Etiquetado automático**: Crea y asigna etiquetas en Gmail con el prefijo `IA/` (ej. `IA/Soporte Técnico`).
- **Modos de ejecución**: Soporta modo seguro de simulación (`--dry-run`) e interactivo (`--interactive`).

---

## 📋 Requisitos Previos

1. **Python 3.9 o superior** instalado.
2. **API Key de Gemini**: Obtenla gratis en [Google AI Studio](https://aistudio.google.com/apikey).
3. **Credenciales de Google Cloud (Gmail API)**: Archivo `credentials.json` tipo *Desktop Application*.

---

## ⚙️ Paso 1: Configurar las Credenciales de Google Cloud

1. Entra en [Google Cloud Console](https://console.cloud.google.com/).
2. Crea un proyecto nuevo o selecciona uno existente.
3. Ve a **APIs y servicios > Biblioteca** y busca **Gmail API**. Pulsa **Habilitar**.
4. Ve a **Pantalla de consentimiento de OAuth**:
   - Tipo de usuario: **Externo**.
   - Completa el nombre de la app y tu correo de soporte (`proyectodigitalizacionazure@gmail.com`).
   - En **Usuarios de prueba**, añade tu propio correo de Gmail.
5. Ve a **Credenciales > Crear credenciales > ID de cliente de OAuth**:
   - Tipo de aplicación: **Aplicación de escritorio (Desktop App)**.
   - Nombre: `Gmail Script Assistant`.
   - Pulsa **Crear** y descarga el archivo JSON.
6. Renombra ese archivo a `credentials.json` y colócalo en:
   ```bash
   script/config/credentials.json
   ```
   *(o directamente en la raíz de `script/`)*.

---

## 📦 Paso 2: Instalación de Dependencias

Abre tu terminal en la carpeta `script/`:

```bash
cd script

# (Opcional recomendado) Crear y activar entorno virtual
python3 -m venv venv
source venv/bin/activate  # En Linux/Mac
# o en Windows: venv\Scripts\activate

# Instalar librerías
pip install -r requirements.txt
```

---

## 🔑 Paso 3: Configurar Variables de Entorno

Copia la plantilla `.env.example` a `.env`:

```bash
cp .env.example .env
```

Edita `.env` con tu clave de Gemini y preferencias:

```env
GEMINI_API_KEY="tu_api_key_de_gemini"
SIGNATURE_NAME="Tu Nombre / Empresa"
DEFAULT_LANGUAGE="es"
AUTO_APPLY_LABELS=true
CREATE_DRAFTS=true
MARK_AS_READ=false
MAX_EMAILS_PER_RUN=5
```

---

## 🏃 Paso 4: Ejecución

### 1. Primera ejecución (Autorización OAuth)
Ejecuta el script:
```bash
python main.py
```
> En la primera ejecución se abrirá automáticamente tu navegador para que inicies sesión con tu cuenta de Gmail y concedas permisos. Al finalizar, se generará `token.json` en `script/config/` para que no tengas que iniciar sesión de nuevo.

### 2. Modo Simulación (Dry-Run)
Para probar Gemini sin hacer ningún cambio en tu cuenta de Gmail:
```bash
python main.py --dry-run
```

### 3. Modo Interactivo
El script te mostrará la respuesta generada por Gemini y te preguntará en la consola si deseas guardar el borrador antes de hacerlo:
```bash
python main.py --interactive
```

### 4. Ajustar el número de correos procesados
```bash
python main.py --max 10
```

---

## ⏰ Programación automática (Cron Job)

Si deseas que el script revise tu correo periódicamente cada 30 minutos en segundo plano, añade esta línea a tu `crontab` (`crontab -e`):

```bash
*/30 * * * * cd /ruta/completa/a/tu/script && /ruta/a/tu/venv/bin/python main.py >> /tmp/gmail_gemini.log 2>&1
```

---

## 📁 Estructura interna de los archivos

```text
script/
├── config/
│   ├── credentials.example.json   # Ejemplo del formato de Google Cloud
│   ├── credentials.json           # Tu archivo descargado de Google Cloud
│   └── token.json                 # Creado automáticamente tras el primer login
├── src/
│   ├── auth.py                    # Gestión del flujo OAuth 2.0
│   ├── gemini_service.py          # Clasificación y redacción con Gemini SDK
│   └── gmail_service.py           # Consultas a Gmail, creación de etiquetas y borradores
├── .env.example                   # Plantilla de variables
├── requirements.txt               # Dependencias Python
├── main.py                        # Punto de entrada CLI
└── README.md                      # Esta guía
```
