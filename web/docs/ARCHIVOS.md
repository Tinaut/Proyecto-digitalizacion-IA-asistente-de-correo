# Qué hace cada archivo del proyecto

Resumen de todos los archivos de `nuevo-gmail-ai-assistant-&-classifier/`.

Los marcados con 🔒 **Secreto** contienen claves o permisos: están excluidos de GitHub y de los paquetes
(salvo la clave y el permiso de cada alumno, que van solo en su propio zip).

---

## 📁 Raíz · Plantilla React de AI Studio (del compañero, no se usa)

| Archivo | Qué hace |
|---|---|
| `index.html`, `src/App.tsx`, `src/main.tsx`, `src/index.css` | La web vacía que generó AI Studio. Solo muestra un `<div>`. |
| `package.json`, `tsconfig.json`, `vite.config.ts` | Configuración de esa plantilla (librerías de Node y TypeScript). |
| `metadata.json`, `README.md`, `.env.example`, `.gitignore` | Datos y explicación de la app de AI Studio. |

---

## 📁 `script/` · Script del compañero (sin tocar)

| Archivo | Qué hace |
|---|---|
| `main.py` | Programa de terminal: lee los correos no leídos, los analiza con Gemini, pone etiquetas y crea borradores en Gmail. |
| `src/auth.py` | Inicia sesión en Gmail (OAuth) y guarda el permiso en `token.json`. |
| `src/gmail_service.py` | Funciones para hablar con Gmail: listar, leer, etiquetar y crear borradores. **La web reutiliza las de lectura.** |
| `src/gemini_service.py` | Envía cada correo a Gemini con **sus** instrucciones y categorías. |
| `config/credentials.json` | Identificación de la app en Google Cloud. 🔒 **Secreto** |
| `config/token.json` | Permiso de acceso a una cuenta de Gmail. 🔒 **Secreto** |
| `.env` | Su configuración, con la clave de Gemini. 🔒 **Secreto** |
| `requirements.txt`, `README.md`, `.env.example`, `config/credentials.example.json` | Librerías que necesita, su guía y plantillas sin datos reales. |

---

## 📁 `web/` · La web del taller

### El servidor (Python)

| Archivo | Qué hace |
|---|---|
| `app.py` | Servidor Flask: recibe las peticiones de la página, comprueba los datos y devuelve las respuestas. |
| `gemini_lab.py` | ⭐ **Conexión reutilizable con Gemini**: `consultar_gemini()`, la lista de modelos (recomendados y excluidos), los reintentos y los mensajes de error claros. |
| `analizador.py` | Mete el correo en las instrucciones de `prompts/` y comprueba que Gemini devuelve el formato esperado. |
| `reglas.py` | Clasificador **sin IA** por palabras clave (las reglas originales). |
| `bandeja.py` | Lee Gmail en **solo lectura** usando `gmail_service.py` del compañero, y muestra qué cuenta está conectada. |

### Instrucciones y datos

| Archivo | Qué hace |
|---|---|
| `prompts/clasificar.txt` | Lo que se le pide a Gemini para clasificar: las 4 categorías, el formato JSON y la protección contra prompt injection. |
| `prompts/responder.txt` | Lo que se le pide para escribir una respuesta (la tarea creativa). |
| `datos/correos_prueba.json` | Los 11 correos inventados, con su categoría esperada. |

### La página (lo que se ve en el navegador)

| Archivo | Qué hace |
|---|---|
| `static/index.html` | La estructura: cabecera, las 3 pestañas, botones y barras. |
| `static/style.css` | El diseño: colores, tarjetas y modo oscuro. |
| `static/app.js` | La lógica: botones, llamadas al servidor, tarjetas de resultados y editor de reglas. |

### Docker y arranque

| Archivo | Qué hace |
|---|---|
| `Dockerfile` | Receta de la imagen: Python y las librerías. |
| `docker-compose.yml` | Cómo arrancar la web: puerto 3000, el `.env` y las carpetas compartidas. |
| `requirements.txt` | Librerías de Python que instala Docker. |
| `iniciar.sh` | **Un comando**: comprueba que todo está bien, arranca la web y abre el navegador. |
| `parar.sh` | Para la web. |
| `.env` | Tu clave de Gemini y los modelos recomendados. 🔒 **Secreto** |
| `.env.example` | Plantilla del `.env`, sin clave. |
| `.gitignore`, `.dockerignore` | Qué no se sube a GitHub y qué no entra en Docker (claves, permisos, paquetes). |

### Preparación del taller (solo ponentes)

| Archivo | Qué hace |
|---|---|
| `obtener_token.sh` + `herramientas/obtener_token.py` | Generan con Docker el permiso de Gmail (solo lectura) de una cuenta del taller y lo guardan en `tokens/`. |
| `docker-compose.herramientas.yml` | Cómo se ejecuta Docker para `obtener_token`. |
| `herramientas/preparar_paquetes.py` | Crea un zip por alumno, con su clave y su permiso ya colocados. |
| `paquetes/alumnos.conf` | Las claves de Gemini de cada alumno. 🔒 **Secreto** |
| `paquetes/alumnos.conf.example` | Plantilla de ese archivo. |
| `tokens/` | Los permisos de Gmail generados. 🔒 **Secreto** |
| `dist/` | Los zips ya creados para repartir. 🔒 **Secreto** |

### Documentación

| Archivo | Qué hace |
|---|---|
| `README.md` | Índice: qué es la web, comandos rápidos y dónde está cada guía. |
| `docs/GUIA_ALUMNO.md` | Guía rápida para los compañeros: arrancar, parar y problemas. Es la única que va en su paquete. |
| `docs/GUIA.md` | Guía completa para los ponentes: cómo arrancar la web y qué hace cada sección. |
| `docs/PREPARACION_2_DIAS_ANTES.md` | Lo que hacéis vosotros antes de la exposición. |
| `docs/PRUEBA_EN_CASA.md` | Ensayo en casa haciendo de organizadora y de compañero. |
| `docs/ARCHIVOS.md` | Este documento. |
