// =====================================================================
//  Frontend del taller. Habla SOLO con nuestro servidor (/api/...),
//  nunca directamente con Gemini: la clave está en el servidor.
// =====================================================================

const $ = (id) => document.getElementById(id);
let ejemplos = [];
let tarea = "clasificar";

const AYUDAS = {
  clasificar: "Gemini decide la categoría y explica por qué. Debajo verás qué diría un programa con reglas (sin IA).",
  responder: "Tarea creativa: Gemini redacta una respuesta. Repite 3 veces con temperatura 0 y luego con 1, y compara.",
  libre: "Escribe cualquier instrucción. Ejemplo: «Explica en 3 frases cómo reconocer un correo de phishing».",
};

// ---------- utilidades ----------

// Crea elementos con textContent (nunca innerHTML con datos): así un correo
// con <script> no puede ejecutar nada en la página.
function el(etiqueta, atributos = {}, ...hijos) {
  const nodo = document.createElement(etiqueta);
  for (const [clave, valor] of Object.entries(atributos)) {
    if (clave === "class") nodo.className = valor;
    else if (clave.startsWith("on")) nodo.addEventListener(clave.slice(2), valor);
    else nodo.setAttribute(clave, valor);
  }
  for (const hijo of hijos.flat()) {
    if (hijo === null || hijo === undefined || hijo === false) continue;
    nodo.append(hijo instanceof Node ? hijo : document.createTextNode(String(hijo)));
  }
  return nodo;
}

async function llamar(url, datos) {
  const opciones = datos === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  };
  let respuesta;
  try {
    respuesta = await fetch(url, opciones);
  } catch {
    throw new Error("No hay conexión con el servidor. ¿Está arrancado (docker compose up)?");
  }
  const json = await respuesta.json().catch(() => ({}));
  if (!respuesta.ok) throw new Error(json.error || `Error ${respuesta.status}`);
  return json;
}

const esperar = (ms) => new Promise((r) => setTimeout(r, ms));

function normalizar(texto) {
  return String(texto || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").trim();
}

function insigniaCategoria(categoria, pequena = false) {
  const clase = "cat-" + normalizar(categoria).split(/[\s/]/)[0];
  return el("span", { class: `categoria ${clase}${pequena ? " pequena" : ""}` }, categoria || "¿?");
}

function configuracion() {
  return {
    modelo: $("modelo").value,
    temperatura: parseFloat($("temperatura").value),
    top_p: parseFloat($("topp").value),
  };
}

function mostrarAviso(mensaje) {
  const aviso = $("aviso-global");
  aviso.textContent = mensaje;
  aviso.classList.toggle("oculto", !mensaje);
}

// ---------- tarjetas de resultado ----------

function tarjetaClasificacion(r, texto) {
  const a = r.analisis;
  // Si conocemos el texto, usamos las reglas tal como estén ahora en el editor (pueden estar retocadas).
  const resultadoReglas = (texto && clasificarConReglas(texto)) || r.reglas;
  const contenido = a
    ? [
        el("div", {}, insigniaCategoria(a.categoria), a.confianza ? el("span", { class: "chip", style: "margin-left:.5rem" }, "confianza ", el("b", {}, a.confianza)) : null),
        a.resumen ? el("p", {}, el("b", {}, "Resumen: "), a.resumen) : null,
        a.senales.length ? el("div", {}, el("b", {}, "Señales:"), el("ul", {}, a.senales.map((s) => el("li", {}, s)))) : null,
        a.recomendacion ? el("p", {}, el("b", {}, "Recomendación: "), a.recomendacion) : null,
      ]
    : [el("p", { class: "fallo" }, r.aviso), el("div", { class: "texto-libre" }, r.texto)];

  const reglas = resultadoReglas
    ? el("div", { class: "reglas" }, "Sin IA (reglas): ", insigniaCategoria(resultadoReglas.categoria, true),
        resultadoReglas.palabras.length ? ` · encontró: «${resultadoReglas.palabras.join("», «")}»` : " · no encontró ninguna palabra clave")
    : null;

  return el("div", { class: "resultado" }, contenido, reglas, pie(r));
}

function tarjetaTexto(r) {
  return el("div", { class: "resultado" }, el("div", { class: "texto-libre" }, r.texto), pie(r));
}

function pie(r) {
  return el("div", { class: "pie" }, el("span", {}, r.modelo), el("span", {}, `⏱ ${(r.ms / 1000).toFixed(2)} s`));
}

function tarjetaError(mensaje) {
  return el("div", { class: "resultado error" }, "⚠ " + mensaje);
}

// ---------- laboratorio ----------

function cambiarTarea(nueva) {
  // Al entrar o salir de «Prompt libre» se vacía el cuadro, para no enviar un correo
  // como si fuera una instrucción (ni al revés). Entre Clasificar y Escribir respuesta se conserva.
  if ((nueva === "libre") !== (tarea === "libre")) {
    $("texto").value = "";
    $("ejemplo").value = "";
  }
  tarea = nueva;
  document.querySelectorAll("#tarea button").forEach((b) => b.classList.toggle("activo", b.dataset.tarea === nueva));
  $("ayuda-tarea").textContent = AYUDAS[nueva];
  $("bloque-ejemplo").classList.toggle("oculto", nueva === "libre");
  $("etiqueta-texto").textContent = nueva === "libre" ? "Prompt" : "Correo";
  $("texto").placeholder = nueva === "libre"
    ? "Escribe aquí tu instrucción para Gemini…"
    : "Pega aquí el texto de un correo inventado…";
}

async function ejecutar() {
  const texto = $("texto").value.trim();
  if (!texto) { $("texto").focus(); return; }
  const conf = configuracion();
  if (!conf.modelo) { mostrarAviso("No hay ningún modelo disponible. Revisa tu clave en web/.env."); return; }
  const veces = parseInt($("repeticiones").value, 10);
  const nombres = { clasificar: "Clasificar", responder: "Escribir respuesta", libre: "Prompt libre" };

  const lista = $("lista-resultados");
  lista.querySelector(".vacio")?.remove();

  const rejilla = el("div", { class: "rejilla" });
  const tanda = el("div", { class: "tanda" },
    el("div", { class: "tanda-cabecera" },
      el("span", { class: "chip" }, el("b", {}, nombres[tarea])),
      el("span", { class: "chip" }, "modelo ", el("b", {}, conf.modelo)),
      el("span", { class: "chip" }, "temperatura ", el("b", {}, conf.temperatura)),
      el("span", { class: "chip" }, "top P ", el("b", {}, conf.top_p)),
      el("span", { class: "chip" }, "«", texto.replace(/\s+/g, " ").slice(0, 45), "…»")),
    rejilla);
  lista.prepend(tanda);

  $("ejecutar").disabled = true;
  const tareaActual = tarea;
  for (let i = 0; i < veces; i++) {
    const hueco = el("div", { class: "resultado cargando" }, `Ejecución ${i + 1}: esperando a Gemini…`);
    rejilla.append(hueco);
    try {
      const r = await llamar(`/api/${tareaActual}`, { texto, ...conf });
      hueco.replaceWith(tareaActual === "clasificar" ? tarjetaClasificacion(r, texto) : tarjetaTexto(r));
    } catch (err) {
      hueco.replaceWith(tarjetaError(err.message));
    }
  }
  $("ejecutar").disabled = false;
}

// ---------- bandeja del taller (Gmail) ----------

let correosBandeja = [];
const resultadosBandeja = {};

async function cargarBandeja() {
  const lista = $("lista-bandeja");
  lista.replaceChildren(el("p", { class: "vacio" }, "Leyendo Gmail…"));
  try {
    const datos = await llamar("/api/bandeja?max=15");
    correosBandeja = datos.correos;
    pintarBandeja();
  } catch (err) {
    lista.replaceChildren(tarjetaError(err.message));
  }
}

function pintarBandeja() {
  const lista = $("lista-bandeja");
  if (!correosBandeja.length) {
    lista.replaceChildren(el("p", { class: "vacio tarjeta" }, "No hay correos sin leer. ¡Enviad alguno a la cuenta del taller!"));
    pintarMarcadorBandeja();
    return;
  }
  lista.replaceChildren(...correosBandeja.map((c) => {
    const zona = el("div", { class: "zona", id: `zona-${c.id}` });
    if (resultadosBandeja[c.id]) zona.append(tarjetaClasificacion(resultadosBandeja[c.id], textoCorreo(c)));
    return el("article", { class: "tarjeta correo" },
      el("div", { class: "correo-cabecera" },
        el("div", {}, el("div", { class: "correo-asunto" }, c.asunto), el("div", { class: "correo-meta" }, c.remitente, " · ", c.fecha)),
        el("div", { class: "acciones" },
          el("button", { class: "boton secundario pequeno", onclick: () => analizarCorreo(c) }, "Analizar"),
          el("button", { class: "boton secundario pequeno", onclick: () => responderCorreo(c) }, "Sugerir respuesta"))),
      el("details", {}, el("summary", {}, "Ver correo"), el("pre", {}, c.cuerpo)),
      zona);
  }));
  pintarMarcadorBandeja();
}

function textoCorreo(c) {
  return `De: ${c.remitente}\nAsunto: ${c.asunto}\n\n${c.cuerpo}`;
}

async function analizarCorreo(c) {
  const zona = $(`zona-${c.id}`);
  const hueco = el("div", { class: "resultado cargando" }, "Analizando con Gemini…");
  zona.replaceChildren(hueco);
  try {
    const r = await llamar("/api/clasificar", { texto: textoCorreo(c), modelo: $("modelo").value, temperatura: 0.2, top_p: 0.95 });
    resultadosBandeja[c.id] = r;
    hueco.replaceWith(tarjetaClasificacion(r, textoCorreo(c)));
  } catch (err) {
    hueco.replaceWith(tarjetaError(err.message));
  }
  pintarMarcadorBandeja();
}

async function responderCorreo(c) {
  const zona = $(`zona-${c.id}`);
  const hueco = el("div", { class: "resultado cargando" }, "Redactando respuesta…");
  zona.append(hueco);
  try {
    const r = await llamar("/api/responder", { texto: textoCorreo(c), modelo: $("modelo").value, temperatura: 0.9, top_p: 0.95 });
    hueco.replaceWith(el("div", { class: "resultado" }, el("b", {}, "Borrador sugerido (no se envía):"), el("div", { class: "texto-libre" }, r.texto), pie(r)));
  } catch (err) {
    hueco.replaceWith(tarjetaError(err.message));
  }
}

async function analizarTodos() {
  $("analizar-todos").disabled = true;
  for (const c of correosBandeja) {
    if (!resultadosBandeja[c.id]) {
      await analizarCorreo(c);
      await esperar(800); // pequeña pausa para no agotar el límite de peticiones
    }
  }
  $("analizar-todos").disabled = false;
}

function pintarMarcadorBandeja() {
  // Solo cuenta los correos que están ahora en la lista (no los que ya se leyeron en Gmail).
  const cuenta = {};
  for (const c of correosBandeja) {
    const r = resultadosBandeja[c.id];
    if (!r) continue;
    const cat = r.analisis?.categoria || "Sin formato";
    cuenta[cat] = (cuenta[cat] || 0) + 1;
  }
  $("marcador-bandeja").replaceChildren(...Object.entries(cuenta).map(([cat, n]) =>
    el("span", { class: "chip" }, insigniaCategoria(cat, true), " ", el("b", {}, n))));
}

// ---------- reglas vs IA ----------

function coincide(obtenida, esperada) {
  return normalizar(obtenida).startsWith(normalizar(esperada));
}

function marca(categoria, esperada) {
  if (!categoria) return "–";
  const ok = coincide(categoria, esperada);
  return el("span", {}, insigniaCategoria(categoria, true), " ", el("span", { class: ok ? "acierto" : "fallo" }, ok ? "✔" : "✘"));
}

function pintarBanco() {
  $("tabla-banco").replaceChildren(...ejemplos.map((e, i) =>
    el("tr", { class: e.evaluar ? "" : "fila-off" },
      el("td", {}, e.titulo),
      el("td", {}, insigniaCategoria(e.esperado, true)),
      el("td", { id: `reglas-${i}` }, e.evaluar ? "–" : "no puntúa"),
      el("td", { id: `gemini-${i}` }, e.evaluar ? "–" : "no puntúa"))));
}

// Reglas editables. Se calculan aquí, en el navegador: no llaman a Gemini ni gastan cuota.
// Las originales vienen de reglas.py (servidor), que es el mismo código explicado en el taller.
let reglasOriginales = { reglas: [], por_defecto: "Importante" };
let reglasActuales = null;

function clasificarConReglas(texto) {
  if (!reglasActuales) return null;
  const t = normalizar(texto);
  for (const regla of reglasActuales.reglas) {
    const encontradas = regla.palabras.filter((p) => t.includes(normalizar(p)));
    if (encontradas.length) return { categoria: regla.categoria, palabras: encontradas };
  }
  return { categoria: reglasActuales.por_defecto, palabras: [] };
}

function pintarEditorReglas(config) {
  $("editor-reglas").replaceChildren(...config.reglas.map((r) =>
    el("div", { class: "fila-regla" },
      insigniaCategoria(r.categoria),
      el("textarea", { rows: "2", "data-categoria": r.categoria, spellcheck: "false" }, r.palabras.join(", ")))));
  $("regla-defecto").replaceChildren(insigniaCategoria(config.por_defecto, true));
}

function leerEditorReglas() {
  const reglas = [...document.querySelectorAll("#editor-reglas textarea")].map((t) => ({
    categoria: t.dataset.categoria,
    palabras: t.value.split(",").map((p) => p.trim()).filter(Boolean),
  }));
  return { reglas, por_defecto: reglasOriginales.por_defecto };
}

function evaluarReglas() {
  let aciertos = 0, total = 0;
  for (const [i, e] of ejemplos.entries()) {
    if (!e.evaluar) continue;
    const r = clasificarConReglas(e.texto);
    total++;
    if (coincide(r.categoria, e.esperado)) aciertos++;
    const celda = $(`reglas-${i}`);
    celda.replaceChildren(marca(r.categoria, e.esperado));
    celda.title = r.palabras.length ? `Encontró: ${r.palabras.join(", ")}` : "No encontró ninguna palabra clave";
  }
  $("marcador-reglas").textContent = `${aciertos} / ${total}`;
}

function probarMisReglas() {
  reglasActuales = leerEditorReglas();
  evaluarReglas();
}

function restaurarReglas() {
  reglasActuales = structuredClone(reglasOriginales);
  pintarEditorReglas(reglasActuales);
  evaluarReglas();
}

async function evaluarGemini() {
  const conf = configuracion();
  if (!conf.modelo) { mostrarAviso("No hay ningún modelo disponible. Revisa tu clave en web/.env."); return; }
  $("evaluar-gemini").disabled = true;
  let aciertos = 0, total = 0;
  for (const [i, e] of ejemplos.entries()) {
    if (!e.evaluar) continue;
    const celda = $(`gemini-${i}`);
    celda.textContent = "…";
    try {
      const r = await llamar("/api/clasificar", { texto: e.texto, ...conf });
      const cat = r.analisis?.categoria;
      total++;
      if (cat && coincide(cat, e.esperado)) aciertos++;
      celda.replaceChildren(cat ? marca(cat, e.esperado) : el("span", { class: "fallo" }, "formato no válido"));
    } catch (err) {
      celda.replaceChildren(el("span", { class: "fallo", title: err.message }, "error"));
      mostrarAviso(err.message);
    }
    $("marcador-gemini").textContent = `${aciertos} / ${total}`;
    await esperar(800);
  }
  $("evaluar-gemini").disabled = false;
}

// ---------- arranque ----------

function cambiarPanel(id) {
  document.querySelectorAll(".pestana").forEach((p) => p.classList.toggle("activa", p.dataset.panel === id));
  document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("activo", p.id === id));
}

async function iniciar() {
  document.querySelectorAll(".pestana").forEach((p) => p.addEventListener("click", () => cambiarPanel(p.dataset.panel)));
  document.querySelectorAll("#tarea button").forEach((b) => b.addEventListener("click", () => cambiarTarea(b.dataset.tarea)));
  $("temperatura").addEventListener("input", (e) => ($("valor-temperatura").textContent = e.target.value));
  $("topp").addEventListener("input", (e) => ($("valor-topp").textContent = e.target.value));
  $("ejemplo").addEventListener("change", (e) => { if (e.target.value !== "") $("texto").value = ejemplos[e.target.value].texto; });
  $("ejecutar").addEventListener("click", ejecutar);
  $("limpiar").addEventListener("click", () => $("lista-resultados").replaceChildren(el("p", { class: "vacio" }, "Sin resultados.")));
  $("cargar-bandeja").addEventListener("click", cargarBandeja);
  $("analizar-todos").addEventListener("click", analizarTodos);
  $("probar-reglas").addEventListener("click", probarMisReglas);
  $("restaurar-reglas").addEventListener("click", restaurarReglas);
  $("evaluar-gemini").addEventListener("click", evaluarGemini);
  cambiarTarea("clasificar");

  try {
    ejemplos = await llamar("/api/ejemplos");
    ejemplos.forEach((e, i) => $("ejemplo").append(el("option", { value: i }, e.titulo)));
    pintarBanco();
    reglasOriginales = await llamar("/api/reglas");
    restaurarReglas(); // pinta el editor y calcula el marcador de las reglas al instante
  } catch (err) {
    mostrarAviso(err.message);
  }

  try {
    const estado = await llamar("/api/estado");
    const pg = $("estado-gemini");
    pg.textContent = estado.gemini ? (estado.error ? "Gemini: error" : "Gemini: conectado") : "Gemini: falta la clave";
    pg.className = "pastilla " + (estado.gemini && !estado.error ? "ok" : "mal");
    if (!estado.gemini) mostrarAviso("Falta tu clave de Gemini: copia .env.example como .env, pon tu GEMINI_API_KEY y reinicia.");
    else if (estado.error) mostrarAviso(estado.error);

    const recomendados = estado.recomendados || [];
    const otros = estado.modelos.filter((m) => !recomendados.includes(m));
    if (recomendados.length) {
      $("modelo").append(
        el("optgroup", { label: "★ Recomendados (probados)" },
          recomendados.map((m) => el("option", { value: m }, "★ " + m))),
        el("optgroup", { label: "Otros (pueden dar errores o ir lentos)" },
          otros.map((m) => el("option", { value: m }, m))));
    } else {
      estado.modelos.forEach((m) => $("modelo").append(el("option", { value: m }, m)));
    }
    if (estado.modelo_por_defecto) $("modelo").value = estado.modelo_por_defecto;

    const pm = $("estado-gmail");
    if (!estado.gmail) {
      pm.textContent = "Gmail: no conectado";
      pm.className = "pastilla";
    } else if (estado.gmail_error) {
      pm.textContent = "Gmail: error";
      pm.className = "pastilla mal";
      mostrarAviso(estado.gmail_error);
    } else {
      pm.textContent = "Gmail: " + (estado.gmail_cuenta || "conectado");
      pm.className = "pastilla ok";
    }
    $("bandeja-activa").classList.toggle("oculto", !estado.gmail);
    $("bandeja-desactivada").classList.toggle("oculto", estado.gmail);
  } catch (err) {
    mostrarAviso(err.message);
  }
}

iniciar();
