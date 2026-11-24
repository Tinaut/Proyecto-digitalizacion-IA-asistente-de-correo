# Gemini en tu correo · Web del taller

Web interactiva para el taller de Digitalización. Tiene tres pestañas:

| Pestaña | Qué hace |
|---|---|
| 🧪 **Laboratorio** | Pegas un correo, eliges modelo, temperatura y Top P, y Gemini lo **clasifica**, **escribe una respuesta** o responde a un **prompt libre**. Puedes repetir la misma petición 3 veces para comparar. |
| 📥 **Bandeja del taller** | Lee los correos **no leídos** de la cuenta de Gmail del taller de cada alumno y los analiza. Solo lectura: no etiqueta, no marca como leído, no envía. |
| 📊 **Reglas vs IA** | Compara un clasificador sin IA (palabras clave) con Gemini en 10 correos inventados. Las reglas se pueden retocar en directo. |

Cada compañero recibe un paquete (`taller-alumnoX.zip`) con **su** clave de Gemini y el permiso de **su** cuenta de Gmail del taller ya puestos.

> Esta carpeta no modifica el script del compañero (`../script`).
> La bandeja solo **lee** su archivo `script/src/gmail_service.py` y el permiso `script/config/token.json`.

---

## Documentos

| Archivo | Para quién |
|---|---|
| `docs/GUIA_ALUMNO.md` | Compañeros: arrancar, parar y qué hacer si algo falla. **Es la única guía que va en su paquete** |
| `docs/GUIA.md` | Ponentes: guía completa (cómo arrancar la web y qué hace cada sección, en detalle) |
| `docs/PREPARACION_2_DIAS_ANTES.md` | Ponentes: preparar los paquetes y los PCs de los compañeros |
| `docs/PRUEBA_EN_CASA.md` | Ponentes: ensayo completo en casa haciendo de organizadora y de compañero |
| `docs/ARCHIVOS.md` | Ponentes: qué hace cada archivo del proyecto |

---

## Arrancar la web (compañeros, con su paquete)

```bash
unzip taller-alumno1.zip
bash taller-gemini/web/iniciar.sh     # para pararla: bash taller-gemini/web/parar.sh
```

Se abre **http://localhost:3000**. Arriba deben salir en verde **«Gemini: conectado»** y **«Gmail: (su cuenta del taller)»**.

## Arrancar la web (ponentes, desde el proyecto)

```bash
cd web
cp .env.example .env          # la primera vez: pon tu GEMINI_API_KEY dentro
bash iniciar.sh               # para pararla: bash parar.sh
```

Paso a paso (vuestra clave, vuestro Gmail en la Bandeja y cuidados si compartís PC): `docs/GUIA.md`, Parte 1.

---

## Herramientas de preparación (ponentes)

| Comando (desde `web/`) | Qué hace |
|---|---|
| `bash obtener_token.sh alumno1` | Genera con Docker el permiso de Gmail (solo lectura) de una cuenta del taller → `tokens/alumno1.json` |
| `python3 herramientas/preparar_paquetes.py` | Lee `paquetes/alumnos.conf` y `tokens/` y crea `dist/taller-NOMBRE.zip` |

### Activar la Bandeja en el PC de los ponentes

```bash
bash obtener_token.sh alumno1
cp tokens/alumno1.json ../script/config/token.json
```

Arranca la web: la pastilla de arriba dirá **«Gmail: (cuenta del taller)»**.
Si no hay `token.json`, la pestaña sale desactivada y no pide permisos.

> Mientras el proyecto de Google Cloud esté en modo prueba, el permiso caduca a los 7 días.

### Modelos

En `web/.env`:

| Variable | Para qué |
|---|---|
| `GEMINI_MODELS_RECOMENDADOS` | Modelos probados: salen arriba con ★ y el primero viene seleccionado |
| `GEMINI_MODELS_EXCLUIDOS` | Modelos que no deben aparecer (admite prefijos con `*`, por ejemplo `gemini-2.5*`) |
| `GEMINI_MODELS` | (Opcional) Lista fija de modelos, en vez de preguntar a Google |
| `GEMINI_MODEL_DEFAULT` | (Opcional) Modelo seleccionado al abrir la web |

`preparar_paquetes.py` copia estos ajustes a los paquetes de los compañeros.

---

## Estructura

```
web/
├── app.py              Servidor Flask: recibe las peticiones de la web y valida los datos
├── gemini_lab.py       ⭐ Módulo REUTILIZABLE: consultar_gemini(prompt, modelo, temperatura, top_p)
├── analizador.py       Usa gemini_lab para clasificar correos y escribir respuestas
├── reglas.py           Clasificador "tradicional" con palabras clave (sin IA)
├── bandeja.py          Lee Gmail en solo lectura usando el código del compañero
├── prompts/            Instrucciones para Gemini (clasificar.txt, responder.txt)
├── datos/              correos_prueba.json: correos inventados con su categoría esperada
├── static/             index.html, style.css, app.js (la página)
├── iniciar.sh · parar.sh
├── obtener_token.sh · herramientas/      (preparación, solo ponentes)
├── docs/               Guías
└── Dockerfile · docker-compose.yml · docker-compose.herramientas.yml · requirements.txt · .env.example
```

Recorrido de una petición:

```
Navegador (app.js) → POST /api/clasificar → app.py → analizador.py → gemini_lab.py → API de Gemini
```

La clave de Gemini solo está en el servidor (`.env`). El navegador nunca la ve.

## Reutilizar el módulo en otro proyecto

```python
from gemini_lab import consultar_gemini

r = consultar_gemini(
    "Las hojas de mi tomatera están amarillas con manchas marrones. ¿Posibles causas?",
    modelo="(un modelo de la lista)",
    temperatura=0.3,
)
print(r["texto"], r["ms"], "ms")
```

---

## Ejercicios del taller

**Prueba A · Temperatura al clasificar**
Elige «Nómina de RR.HH.», tarea *Clasificar*, *Repetir 3 veces*. Ejecuta con temperatura 0 y después con 1.
→ La categoría suele mantenerse; la explicación cambia.

**Prueba B · Tarea creativa**
Elige «Fiesta de fin de curso», tarea *Escribir respuesta*, *Repetir 3 veces*. Temperatura 0 y luego 1.
→ Con 0 salen casi iguales; con 1, distintas cada vez.

**Reglas vs IA**
Pestaña 📊: pulsa *Evaluar Gemini*, retoca las reglas y pulsa *Probar mis reglas* (reto: llegar a 10/10).
Después pega un correo nuevo en el *Laboratorio* y comprueba si las reglas retocadas aciertan.

## Problemas frecuentes

| Mensaje | Solución |
|---|---|
| Falta la clave | Crea `web/.env` a partir de `.env.example` y reinicia |
| La clave no es válida | Vuelve a copiar la clave desde AI Studio |
| Tu clave no tiene permiso para usar este modelo | Elige otro modelo de la lista |
| Límite de peticiones | La capa gratuita limita peticiones por minuto: espera un poco |
| Gemini está saturado | Prueba otra vez o elige un modelo recomendado (★) |
| Gmail: no conectado | Falta `script/config/token.json` en este equipo |
| Gmail: error | El permiso ha caducado: `bash obtener_token.sh NOMBRE` y vuelve a crear el paquete |
