# 📧 Asistente de correo con IA (Gemini)

Aplicación en **Python** que se ejecuta desde la **terminal** y ayuda a gestionar el correo de **Gmail** usando la **API de Gemini**. Lee los mensajes, los analiza con distintos modelos de Gemini, los clasifica con etiquetas, mueve el spam a su carpeta y, cuando lo considera necesario, crea una respuesta para clientes y otras personas.

Su objetivo es **ahorrar tiempo a los trabajadores** en la gestión diaria del correo electrónico.

> Proyecto personal, creado con **Google AI Studio** para uso propio y como ejercicio de aprendizaje sobre cómo crear aplicaciones con IA.

---

## 📋 Índice

- [Funcionalidades](#-funcionalidades)
- [Cómo funciona](#-cómo-funciona)
- [Tecnologías](#-tecnologías)
- [Requisitos](#-requisitos)
- [Instalación y configuración](#-instalación-y-configuración)
- [Uso](#-uso)
- [Web de casos de prueba (Docker)](#-web-de-casos-de-prueba-docker)
- [Estructura del proyecto](#-estructura-del-proyecto)
- [Privacidad y seguridad](#-privacidad-y-seguridad)
- [Limitaciones](#-limitaciones)
- [Autor](#-autor)

---

## ✨ Funcionalidades

- **Clasificación con etiquetas:** analiza cada correo y le asigna la etiqueta que le corresponde.
- **Detección de spam:** los correos que se consideran spam se mueven automáticamente a la carpeta de spam.
- **Respuestas automáticas:** cuando un correo de un cliente o de otra persona lo requiere, el asistente crea una respuesta lista para revisar.
- **Varios modelos de Gemini:** usa distintos modelos de Gemini para analizar los correos.
- **Web de casos de prueba:** una página web, servida desde un contenedor Docker, para ver cómo se comporta el asistente con ejemplos de prueba.

---

## ⚙️ Cómo funciona

```
Bandeja de entrada (Gmail) → Lectura del correo → API de Gemini → Decisión
                                                                    │
                          ┌─────────────────────────────────────────┼──────────────────────┐
                          ▼                                         ▼                      ▼
                   Asigna etiqueta                           Mueve a spam         Crea una respuesta
```

1. El programa se conecta a Gmail con las credenciales de Google Cloud y lee los mensajes.
2. Envía el contenido de cada mensaje a la **API de Gemini** con instrucciones (*prompt*) para analizarlo.
3. Según el resultado:
   - Asigna una **etiqueta** al correo.
   - Si es **spam**, lo mueve a la carpeta de spam.
   - Si necesita respuesta, **crea una respuesta**.

---

## 🛠️ Tecnologías

- **Lenguaje:** Python 3.10.12 o superior
- **IA:** API de Gemini (Google)
- **Desarrollo:** Google AI Studio
- **Correo:** Gmail (con credenciales de Google Cloud)
- **Web de pruebas:** [Flask](https://flask.palletsprojects.com/) en un contenedor **Docker** (imagen base `python:3.12-slim`)

---

## ✅ Requisitos

- Python **3.10.12** o superior
- Una **clave de API de Gemini** (se obtiene en [Google AI Studio](https://aistudio.google.com/))
- Una cuenta de **Gmail**
- Un proyecto en **Google Cloud** con la API de Gmail activada y credenciales para acceder a ella
- [Docker](https://www.docker.com/) (solo para la web de casos de prueba)

---

## 🚀 Instalación y configuración

### 1. Clonar el repositorio

```bash
git clone https://github.com/Tinaut/Proyecto-digitalizacion-IA-asistente-de-correo.git
cd Proyecto-digitalizacion-IA-asistente-de-correo
```

### 2. Crear un entorno virtual e instalar dependencias

```bash
python -m venv venv

# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configurar la clave de Gemini

Crea un archivo `.env` en la raíz del proyecto (no lo subas al repositorio):

```env
GEMINI_API_KEY=tu_clave_de_gemini
```

### 4. Configurar el acceso a Gmail

1. Entra en [Google Cloud Console](https://console.cloud.google.com/) y crea un proyecto (o usa uno existente).
2. Activa la **API de Gmail** en ese proyecto.
3. Crea las **credenciales** para acceder a ella y descarga el archivo **JSON**.
4. Guarda ese archivo JSON en la carpeta:

```
script/config/
```

---

## ▶️ Uso

Con el entorno virtual activado, ejecuta desde la terminal:

```bash
python main.py
```

El programa lee los correos, los analiza con Gemini, los clasifica y crea las respuestas que considere necesarias. Revisa después el resultado en tu cuenta de Gmail: las etiquetas, la carpeta de spam y las respuestas creadas.

---

## 🐳 Web de casos de prueba (Docker)

La web, hecha con **Flask**, permite ver ejemplos de cómo clasifica y responde el asistente, sin necesidad de usar tu correo real.

```bash
docker build -t asistente-correo-web .
docker run -p 3000:3000 asistente-correo-web
```

Después abre en el navegador: [http://localhost:3000](http://localhost:3000)

> Si el contenedor necesita la clave de Gemini, pásala como variable de entorno (por ejemplo, con `-e GEMINI_API_KEY=...` o con `--env-file .env`).

---

## 📁 Estructura del proyecto

```
Proyecto-digitalizacion-IA-asistente-de-correo/
├── main.py              # Programa principal (se ejecuta desde la terminal)
├── script/
│   └── config/          # Credenciales de Google Cloud para Gmail (no se suben)
├── requirements.txt     # Dependencias de Python
├── Dockerfile           # Imagen de la web de casos de prueba
├── .env                 # Clave de Gemini (no se sube)
└── ...
```

---

## 🔒 Privacidad y seguridad

El correo electrónico contiene información sensible. Ten en cuenta lo siguiente:

- **El contenido de los correos se envía a la API de Gemini** para poder analizarlos. Consulta las condiciones de uso y la política de datos de Google antes de usar la aplicación con correos de clientes o con información confidencial de una empresa.
- **Nunca subas al repositorio** tu archivo `.env`, tu clave de API ni el JSON de credenciales de Google Cloud. Añade esto a tu `.gitignore`:

```
.env
script/config/*.json
venv/
```

- Si alguna vez publicaste una clave o unas credenciales por error, **revócalas y genera unas nuevas**.
- Revisa siempre las respuestas creadas antes de enviarlas.

---

## ⚠️ Limitaciones

- Es un proyecto de aprendizaje y de uso personal; no está pensado como producto listo para producción.
- La clasificación y las respuestas las genera un modelo de IA, que **puede equivocarse**. Un correo legítimo podría marcarse como spam y una respuesta podría ser incorrecta, así que conviene revisar de vez en cuando la carpeta de spam.
- El resultado depende de las instrucciones (*prompts*) y de los modelos de Gemini utilizados, que pueden cambiar con el tiempo.

---

## 👤 Autor

**Jorge Tinaut Vazquez**
GitHub: [Tinaut](https://github.com/Tinaut) / [JorgeTV-daw](https://github.com/JorgeTV-daw) 