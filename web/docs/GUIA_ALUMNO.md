# Gemini en tu correo · Guía rápida

Tu ordenador ya está preparado: tu clave de Gemini y tu cuenta de Gmail del taller ya están configuradas.
Solo tienes que arrancar la web.

---

## Arrancar la web

Abre una terminal y escribe:

```bash
cd ~/Escritorio
bash taller-gemini/web/iniciar.sh
```

> Si en el Escritorio no está la carpeta `taller-gemini`, pero sí el archivo `taller-alumnoX.zip`,
> escribe antes `unzip taller-alumnoX.zip` (cambiando la X por tu número).

Se abrirá el navegador en **http://localhost:3000**. Si no se abre, escribe esa dirección tú.

Comprueba que arriba a la derecha salen **en verde**:

- **Gemini: conectado**
- **Gmail: tu-cuenta-del-taller@gmail.com**

## Parar la web (al terminar)

```bash
bash ~/Escritorio/taller-gemini/web/parar.sh
```

---

## Si algo falla

| Qué ves | Qué hacer |
|---|---|
| **Docker no responde o tu usuario no tiene permiso** | Avisa a los ponentes |
| **Falta el archivo web/.env** o **La clave de Gemini está vacía** | Avisa a los ponentes |
| **Gemini: falta la clave** o **Gemini: error** (rojo) | Avisa a los ponentes |
| **Gmail: no conectado** o **Gmail: error** | Avisa a los ponentes. Mientras, usa el *Laboratorio* y *Reglas vs IA* |
| «Has alcanzado el límite de peticiones» | Espera un minuto y vuelve a probar |
| «Gemini está saturado» o «Gemini ha tardado demasiado» | Vuelve a probar o elige otro modelo con ★ |
| «Tu clave no tiene permiso para usar este modelo» | Elige otro modelo con ★ |
| «No hay conexión con el servidor» | La web se ha parado: vuelve a ejecutar `iniciar.sh` |
| La página se ve antigua o rara | Recarga con **Ctrl + Mayús + R** |
| La Bandeja sale vacía | Los correos ya se han abierto en Gmail: avisa a los ponentes |
