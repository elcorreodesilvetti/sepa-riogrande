/* Motor común de las propuestas visuales (P7). Acá están los cálculos y el estado; cada propuesta sólo dibuja.
   Una propuesta define VISTAS = { es, buscar, ofertas, refs, semaforo, canasta, mayorista, tablero, lista }, y cada vista:
     fijo(): HTML que se dibuja al entrar (incluye los campos de texto)
     din():  { nombre: HTML } para los huecos <… data-din="nombre">, que se redibujan con cada cambio
   Los botones usan data-ir (cambiar de vista), data-set="clave=valor", data-alt="clave" y data-hacer="acción". */
"use strict";
const $ = id => document.getElementById(id);
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");
const leer = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch (e) { return d; } };
const escribir = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* navegación privada */ } };
const num = (n, d = 0) => Number(n).toLocaleString("es-AR", { maximumFractionDigits: d, minimumFractionDigits: d });
const fechaCorta = f => f ? f.split("-").reverse().slice(0, 2).join("/") : "";
const hoyLocal = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
const HOY = hoyLocal();
const DIA = f => ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"][new Date(f + "T12:00").getDay()];
const nroDec = s => { s = String(s).trim().replace(/[$\s]/g, ""); if (s.includes(",")) s = s.replace(/\./g, "").replace(",", "."); else if (/^\d{1,3}(\.\d{3})+$/.test(s)) s = s.replace(/\./g, ""); const n = Number(s); return s && isFinite(n) && n > 0 ? n : null; };
const mediana = a => { if (!a.length) return null; a = [...a].sort((x, y) => x - y); const m = a.length >> 1; return a.length % 2 ? a[m] : (a[m - 1] + a[m]) / 2; };
const porU = (v, b) => pesos(v) + (UNI_CORTA[b] || "");
const T = t => TIENDAS[t].n;
const esMay = t => TIENDAS[t].tipo === "mayorista";
const contar = (its, f) => { const c = {}; its.forEach(i => { const k = f(i); if (k) c[k] = (c[k] || 0) + 1; }); return Object.entries(c).sort((a, b) => b[1] - a[1]); };

let ITEMS = [], CATS = [], CAN = {}, OFE = {}, META = null, PORE = {}, TIPOS = {}, HIST = { dias: [], p: {} }, RANK = [], RES = null;

/* ---------- piezas de formulario ---------- */
const seg = (k, pares, cls = "seg") => `<div class="${cls}" role="group">${pares.map(([v, n]) => `<button data-set="${k}=${esc(v)}">${n}</button>`).join("")}</div>`;
const sel = (k, pares, rot) => `<select data-val="${k}" id="s-${k}" aria-label="${rot}">${pares.map(([v, n]) => `<option value="${v}">${n}</option>`).join("")}</select>`;
const campo = (k, ph, rot, tipo = "text") => `<input data-val="${k}" id="i-${k}" type="${tipo}" ${tipo === "search" ? "" : 'inputmode="decimal"'} placeholder="${ph}" aria-label="${rot}" autocomplete="off" value="${esc(S[k])}">`;
const chips = (k, fs) => fs.map(f => `<button data-set="${k}=${esc(f.k)}">${esc(f.n)} <small>${f.c}</small></button>`).join("");
const RUB_INI = `<button data-set="of_fam=">Lo del súper</button><button data-set="of_fam=*">Todo</button>`;
const QUIEN = [["", "Todos"], ["minorista", "Súper"], ["mayorista", "Mayoristas"]];
const MESES = [[1, "1 mes"], [3, "3 meses"], [6, "6 meses"], [12, "1 año"], [999, "Sin límite"]];
const NAV = { es: "¿Es precio?", buscar: "Buscar", ofertas: "Ofertas", refs: "Referencias", semaforo: "Semáforo", canasta: "Canasta", mayorista: "Mayorista", tablero: "Tablero", lista: "Mi lista" };
const nav = () => Object.entries(NAV).map(([k, n]) => `<button data-ir="${k}">${n}</button>`).join("");

/* ---------- estado ---------- */
const S = {
  quien: leer("p7_quien", ""),
  es_sel: "", es_precio: "", es_cont: "", es_uni: 0, es_foco: "es_precio",
  bu_q: "vino", bu_orden: "dif", bu_fam: "", bu_tipo: "", bu_n: 24,
  of_q: "", of_t: "", of_orden: "desc", of_una: false, of_ref: false, of_fam: "", of_n: 24,
  ca_pers: 4, ca_grupo: "", ma_meses: 6, ma_t: "", ma_orden: "ahMes", ma_n: 15,
  ta_v: "mapa", ta_modo: "todos", ta_medida: "pct", ta_mov: "baja", se_q: "", se_abierto: "",
};
const RESET = { bu_q: { bu_fam: "", bu_tipo: "", bu_n: 24 }, bu_fam: { bu_tipo: "", bu_n: 24 }, bu_tipo: { bu_n: 24 }, es_sel: { es_cont: "", es_uni: 0 }, of_q: { of_n: 24, of_fam: "" }, of_fam: { of_n: 24 }, of_t: { of_n: 24 } };
const ENTERA = new Set(["es_sel", "es_uni"]);
let REFS = [], LISTA = [], SEM = [], CANT = {};
const EJ_SEM = [
  { id: "e1", tipo: "exacto", nombre: "Aceite de oliva Cocinero lata 500 ml", eans: ["7790070231864", "7790070231871"], objetivo: 11000, base: "u" },
  { id: "e2", tipo: "categoria", nombre: "Tallarines de mis marcas", cat: "fideos", texto: "tallarin|spaghetti|cinta|fettucc", marcas: ["favorita", "knorr", "matarazzo"], objetivo: null, base: "kg" },
  { id: "e3", tipo: "categoria", nombre: "Tomate perita en lata", cat: "tomate_lata", marcas: [], objetivo: null, base: "kg" },
  { id: "e4", tipo: "categoria", nombre: "Yerba mate", cat: "yerba", marcas: [], objetivo: null, base: "kg" },
  { id: "e5", tipo: "categoria", nombre: "Leche entera", cat: "leche", marcas: [], objetivo: null, base: "l" },
  { id: "e6", tipo: "categoria", nombre: "Papel higiénico", cat: "papel_hig", marcas: [], objetivo: null, base: "m" },
  { id: "e7", tipo: "categoria", nombre: "Jabón líquido para ropa", cat: "jabon_liq_ropa", marcas: [], objetivo: null, base: "l" },
];

/* ---------- búsqueda ---------- */
const ABREV = { aceite: ["ac", "aceit"], jabon: ["jab"], shampoo: ["shamp", "sh"], acondicionador: ["acond"], galletita: ["gal", "gall"], jugo: ["jug"], chocolate: ["choc"], alfajor: ["alfaj"], bolsa: ["bols"], mermelada: ["merm"], limpiador: ["limp"], desodorante: ["des", "desod"], crema: ["cr"], edulcorante: ["edulc"], caramelo: ["car"], aperitivo: ["aperit"], papel: ["pap"] };
const tokens = s => normTxt(s).split(/[^a-z0-9]+/).filter(Boolean);
const raiz = w => w.length > 5 && /[nlrd]es$/.test(w) ? w.slice(0, -2) : w.length > 3 && w.endsWith("s") ? w.slice(0, -1) : w;
const VACIAS = new Set(["de", "del", "la", "el", "los", "las", "para", "con", "en", "y", "x", "por"]);
const palabras = q => tokens(q).filter(w => !VACIAS.has(w)).map(raiz);
const igual = (w, t) => t === w || raiz(t) === w || (w.length >= 5 && t.startsWith(w)) || (ABREV[w] || []).includes(t);
const famDe = i => i.g ? i.g.slice(0, i.g.lastIndexOf("-")) : "_" + (i.tk0[0] || i.tk[0] || "");
const rubroDe = i => i.g ? TIPOS[famDe(i)][1] : "Hogar y otros";
const nomFam = f => TIPOS[f] ? TIPOS[f][0] : TIPOS[f.slice(1)] ? "Otros con " + f.slice(1) : f.slice(1).replace(/^./, c => c.toUpperCase());
function buscar(q) {
  const ws = palabras(q);
  if (!ws.length) return { r: [], todos: [] };
  let todos = ITEMS.filter(i => i.e === q.trim() || ws.every(w => i.tk.some(t => igual(w, t))));
  if (!todos.length) todos = ITEMS.filter(i => ws.every(w => i.tk.some(t => t.startsWith(w))));
  const son = todos.filter(i => i.tk0.some(t => ws.some(w => igual(w, t) || t.startsWith(w))));
  if (!son.length) return { r: todos, todos };
  const con = son.filter(i => i.g), top = contar(con, famDe)[0];
  return { r: top && top[1] >= son.length * .6 ? con : son, todos };
}

/* ---------- precios, ofertas e historia ---------- */
const tiendasDe = i => ORDEN_T.filter(t => i[t] && (!S.quien || TIENDAS[t].tipo === S.quien));
const precios = i => tiendasDe(i).map(t => ({ t, p: i[t][0], pp: i.q ? i[t][0] / i.q : null, bulto: esMay(t) ? i[t][2] || 1 : 0 })).sort((a, b) => a.p - b.p);
const ofertasDe = i => Object.entries(OFE[i.e] || {}).filter(([t]) => i[t]).map(([t, o]) => ({ t, p: o[0], lista: i[t][0], cond: o[1], desde: o[2], hasta: o[3], ns: o[4], nt: o[5], desc: (1 - o[0] / i[t][0]) * 100, pp: i.q ? o[0] / i.q : null })).filter(o => o.p < o.lista && !(o.hasta && o.hasta < HOY)).sort((a, b) => b.desc - a.desc);
const COND = { "2u": "Llevando 2", todos: "Cualquier medio de pago", sd: "Condición no informada" };
const COND_LARGA = { "2u": "Sólo llevando 2 unidades", todos: "Con cualquier medio de pago", sd: "Condición no informada: preguntá en caja" };
/** Precios de los últimos días en un comercio: siempre una lista completa (si no cambió, el precio repetido). */
function serie(i, t) {
  const h = HIST.p[i.e] && HIST.p[i.e][t], n = HIST.dias.length || 1;
  if (!h) return Array(n).fill(i[t][0]);
  let u = h.find(x => x != null); return h.map(x => (u = x ?? u));
}
/** Cambio de precio en la ventana de historia: { d: %, antes, ahora, dia } o null si no cambió. */
function cambio(i, t) {
  if (!i[t]) return null;
  const s = serie(i, t), a = s[0], b = s[s.length - 1], d = (b / a - 1) * 100;
  if (Math.abs(d) < .5 || d > 150 || d < -65) return null; // saltos enormes: casi siempre error de carga
  let k = s.length - 1; while (k > 0 && s[k - 1] === b) k--;
  return { d, antes: a, ahora: b, dia: HIST.dias[k], t, serie: s };
}
/** Puntos de una línea para SVG: "x,y x,y…" dentro de un ancho y alto. */
function linea(s, w, h, m = 3) {
  const lo = Math.min(...s), hi = Math.max(...s), r = hi - lo;
  return s.map((v, k) => `${(m + k * (w - 2 * m) / Math.max(1, s.length - 1)).toFixed(1)},${(r ? h - m - (v - lo) / r * (h - 2 * m) : h / 2).toFixed(1)}`).join(" ");
}

/* ---------- referencias ---------- */
const valorRef = r => r.items.reduce((s, x) => s + x.p / x.q, 0) / r.items.length;
const VEREDICTOS = [[-10, "muybueno", "Muy buen precio"], [5, "bueno", "Es precio"], [15, "regular", "Un poco caro"], [Infinity, "malo", "Caro"]];
const veredicto = d => { const v = VEREDICTOS.find(x => d <= x[0]); return { c: v[1], t: v[2] }; };
const difTxt = d => Math.abs(d) < .5 ? "igual que" : `${Math.abs(d).toFixed(0)}% ${d < 0 ? "menos" : "más"} que`;
function baseComun(its) { const c = contar(its.filter(i => i.q), i => i.b)[0]; return c && c[0]; }
function parecidos(r) {
  const el = r.items.map(x => PORE[x.e]).filter(Boolean), k = ["c", "g"].find(k => el.length && el.every(i => i[k] && i[k] === el[0][k]));
  return (r.busq ? buscar(r.busq).r : []).filter(i => !k || i[k] === el[0][k]);
}
const prepararRefs = () => REFS.forEach(r => Object.defineProperty(r, "set", { value: new Set(parecidos(r).map(i => i.e)), configurable: true, enumerable: false }));
const refsDe = i => REFS.filter(r => r.base === i.b && i.q && (r.items.some(x => x.e === i.e) || r.set.has(i.e)));
const contraRef = (i, pp) => { const r = refsDe(i)[0]; if (!r || !pp) return null; const d = (pp / valorRef(r) - 1) * 100; return { r, d, ...veredicto(d) }; };
const guardarRefs = () => { escribir("p7_refs", REFS); prepararRefs(); };
const nuevoId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);

/* ---------- modelos de cada pantalla ---------- */
const UNIDADES = { l: [["ml", .001], ["L", 1]], kg: [["g", .001], ["kg", 1]], u: [["u", 1]], m: [["m", 1]] };
function elegido() {
  if (S.es_sel.startsWith("r:")) { const r = REFS.find(x => "r:" + x.id === S.es_sel); if (r) return { r, nombre: r.nombre, base: r.base, v: valorRef(r), items: [...r.set].map(e => PORE[e]).filter(Boolean) }; }
  const c = CAN[S.es_sel.slice(2)];
  return c && c.resumen.mediana_pp && { nombre: c.nombre, base: c.base, v: c.resumen.mediana_pp, items: c.productos.map(p => PORE[p.ean]).filter(Boolean) };
}
const tamanos = (its, base, n = 5) => contar(its.filter(i => i.q && i.b === base), i => i.q).slice(0, n).map(x => +x[0]).sort((a, b) => a - b);
function mEs() {
  if (!elegido()) S.es_sel = REFS.length ? "r:" + REFS[0].id : "c:aceite_girasol";
  const el = elegido(), us = UNIDADES[el.base]; if (S.es_uni >= us.length) S.es_uni = 0;
  const p = nroDec(S.es_precio), c = nroDec(S.es_cont), q = c && c * us[S.es_uni][1];
  let res = null;
  if (p && q) { const pp = p / q, d = (pp / el.v - 1) * 100; res = { p, q, pp, d, ...veredicto(d), equiv: el.v * q, ahorro: el.v * q - p }; }
  const baratos = el.items.flatMap(i => i.b === el.base && !i.x ? precios(i).filter(o => o.pp).map(o => ({ i, ...o })) : []).sort((a, b) => a.pp - b.pp).slice(0, 4);
  return { ...el, quien: el.r ? (el.r.ej ? "la referencia de ejemplo" : "tu referencia") : "el precio típico", unidades: us, res, baratos, tamanos: tamanos(el.items, el.base).map(q => ({ q, txt: cantTxt(q, el.base), tope: el.v * q })) };
}
const opcionesEs = () => `${REFS.length ? `<optgroup label="Mis referencias">${REFS.map(r => `<option value="r:${r.id}" ${S.es_sel === "r:" + r.id ? "selected" : ""}>${esc(r.nombre)}</option>`).join("")}</optgroup>` : ""}${[...new Set(CATS.map(c => c.grupo))].map(g => `<optgroup label="${g}">${CATS.filter(c => c.grupo === g && c.resumen.mediana_pp).map(c => `<option value="c:${c.id}" ${S.es_sel === "c:" + c.id ? "selected" : ""}>${esc(c.nombre)}</option>`).join("")}</optgroup>`).join("")}`;

function mBuscar() {
  const res = buscar(S.bu_q), corto = palabras(S.bu_q).join("").length < 2;
  const propias = contar(res.r, famDe), una = propias.length && propias[0][1] >= res.r.length * .8 ? propias[0][0] : "";
  let r = S.bu_fam === "*" ? res.todos : S.bu_fam ? res.todos.filter(i => famDe(i) === S.bu_fam) : res.r;
  const actual = S.bu_fam === "*" ? "" : S.bu_fam || una;
  const fams = contar(res.todos, famDe).filter(([f, n]) => f === actual || n > (f[0] === "_" ? 4 : 1)).sort((a, b) => (b[0] === una) - (a[0] === una)).slice(0, 10).map(([f, n]) => ({ k: f === una ? "" : f, n: nomFam(f), c: n, on: f === actual }));
  if (!una && fams.length) fams.unshift({ k: "", n: "Todo", c: res.r.length, on: !S.bu_fam });
  if (res.todos.length > res.r.length) fams.push({ k: "*", n: "Todo lo que lo nombra", c: res.todos.length, on: S.bu_fam === "*" });
  let tipos = TIPOS[actual] ? contar(r.filter(i => famDe(i) === actual), i => i.g).map(([k, c]) => ({ k, n: TIPOS[actual][2][k], c, on: S.bu_tipo === k })) : [];
  if (tipos.length > 1) tipos.unshift({ k: "", n: "Todos", c: r.length, on: !S.bu_tipo }); else tipos = [];
  if (S.bu_tipo) r = r.filter(i => i.g === S.bu_tipo);
  const base = baseComun(r), mezcla = !actual || (tipos.length && !S.bu_tipo);
  let fs = r.map(i => {
    const ps = precios(i); if (!ps.length) return null;
    const lo = ps[0], hi = ps[ps.length - 1], of = ofertasDe(i);
    return { i, ps, lo, hi, of, dif: ps.length > 1 ? (hi.p / lo.p - 1) * 100 : -1, plata: hi.p - lo.p, pp: i.b === base && lo.pp ? lo.pp : Infinity, d: of.length ? of[0].desc : -1, c: cambio(i, lo.t) };
  }).filter(Boolean);
  const med = mezcla ? null : mediana(fs.filter(f => f.pp < Infinity && !f.i.x).map(f => f.pp));
  if (S.bu_orden === "of") fs = fs.filter(f => f.d > 0);
  const o = { dif: (a, b) => b.dif - a.dif, plata: (a, b) => b.plata - a.plata, pp: (a, b) => a.pp - b.pp, of: (a, b) => b.d - a.d }[S.bu_orden];
  fs.sort((a, b) => (a.i.x || 0) - (b.i.x || 0) || o(a, b));
  return { corto, fams, tipos, total: fs.length, med, base, filas: fs.slice(0, S.bu_n), mas: fs.length > S.bu_n, tema: S.bu_tipo ? `${nomFam(actual)}: ${TIPOS[actual][2][S.bu_tipo].toLowerCase()}` : S.bu_q };
}
const SUGE = ["Vino", "Leche", "Yerba", "Aceite", "Fideos", "Café", "Queso", "Detergente", "Pañales", "Cerveza"];
const ORDENES = { dif: "Mayor diferencia en %", plata: "Mayor diferencia en $", pp: "Más barato por litro o kilo", of: "Mayor descuento en oferta" };

function mOfertas() {
  const its = palabras(S.of_q).length ? buscar(S.of_q).r : ITEMS.filter(i => OFE[i.e]);
  let fs = its.flatMap(i => ofertasDe(i).filter(o => !((S.of_t && o.t !== S.of_t) || (S.of_una && o.cond === "2u") || (S.of_ref && !refsDe(i).length))).map(o => ({ i, o })));
  const rubros = contar(fs, f => rubroDe(f.i)).map(([k, c]) => ({ k, n: k, c, on: S.of_fam === k }));
  // de entrada, lo del súper; bazar, ropa y electro quedan en "Todo" o al buscarlos
  if (S.of_fam !== "*" && (S.of_fam || !palabras(S.of_q).length)) fs = fs.filter(f => S.of_fam ? rubroDe(f.i) === S.of_fam : rubroDe(f.i) !== "Hogar y otros");
  const base = baseComun(fs.map(f => f.i)), pp = f => f.i.b === base && f.o.pp ? f.o.pp : Infinity;
  fs.sort(S.of_orden === "pp" ? (a, b) => pp(a) - pp(b) : S.of_orden === "plata" ? (a, b) => (b.o.lista - b.o.p) - (a.o.lista - a.o.p) : (a, b) => b.o.desc - a.o.desc);
  const filas = fs.slice(0, S.of_n).map(({ i, o }) => ({ i, o, otro: i.x ? null : ORDEN_T.filter(t => i[t] && t !== o.t && i[t][0] <= o.p).map(t => ({ t, p: i[t][0], bulto: i[t][2] || 0 }))[0], ref: i.x ? null : contraRef(i, o.pp), subio: (c => c && c.d > 3 ? c : null)(cambio(i, o.t)) }));
  return { total: fs.length, filas, rubros, mas: fs.length > S.of_n };
}

const hoyDe = x => { const i = PORE[x.e]; return i && x.t && i[x.t] ? i[x.t][0] : null; };
function mRefs() {
  return REFS.map(r => {
    const v = valorRef(r), its = [...r.set].map(e => PORE[e]).filter(i => i && i.b === r.base && i.q && !i.x);
    const marcas = new Set(r.items.map(x => PORE[x.e] && normTxt(PORE[x.e].m)).filter(Boolean));
    const ops = its.flatMap(i => [...precios(i).map(o => ({ i, ...o })), ...ofertasDe(i).map(o => ({ i, ...o, oferta: o }))]).filter(o => o.pp < v * .995).map(o => ({ ...o, mia: marcas.has(normTxt(o.i.m)), d: (1 - o.pp / v) * 100 })).sort((a, b) => b.mia - a.mia || a.pp - b.pp);
    return { r, v, ops, top: [...ops.filter(o => o.mia).slice(0, 3), ...ops.filter(o => !o.mia).slice(0, 3)], tamanos: tamanos(its, r.base, 4).map(q => ({ q, txt: cantTxt(q, r.base), tope: v * q })), cambio: r.items.some(x => { const h = hoyDe(x); return h && Math.abs(h - x.p) > .5; }) };
  });
}

function candidatos(it, conMarcas = true) {
  const ts = ORDEN_T.filter(t => !S.quien || TIENDAS[t].tipo === S.quien);
  if (it.tipo === "exacto") return it.eans.map(e => PORE[e]).filter(Boolean).flatMap(i => ts.filter(t => i[t] && !i.x).map(t => ({ i, t, v: i[t][0], p: i[t][0], bulto: esMay(t) ? i[t][2] || 1 : 0 })));
  const c = CAN[it.cat]; if (!c) return [];
  const re = it.texto ? new RegExp(it.texto, "i") : null;
  return c.productos.filter(p => PORE[p.ean] && (!re || re.test(normTxt(p.n))) && (!conMarcas || !it.marcas.length || it.marcas.some(m => normTxt(p.m + " " + p.n).includes(m))))
    .flatMap(p => ts.filter(t => p.o[t] && !p.o[t].err && p.o[t].pp != null).map(t => ({ i: PORE[p.ean], t, v: p.o[t].pp, p: p.o[t].p, bulto: esMay(t) ? p.o[t].bulto || 1 : 0 })));
}
const ESTADOS = { verde: "En tu precio", amarillo: "Cerca de tu precio", rojo: "Caro hoy", gris: "Sin objetivo", vacio: "Sin datos hoy" };
function mSemaforo() {
  const filas = SEM.map((it, k) => {
    const cs = candidatos(it).sort((a, b) => a.v - b.v), best = cs[0];
    if (!best) return { it, k, color: "vacio", cs };
    const med = mediana(cs.map(c => c.v)), r = it.objetivo ? best.v / it.objetivo : null;
    const color = !r ? "gris" : r <= 1 ? "verde" : r <= 1.1 ? "amarillo" : "rojo";
    let alt = null;
    if (it.tipo === "categoria" && it.marcas.length) { const b2 = candidatos(it, false).sort((a, b) => a.v - b.v)[0]; if (b2 && b2.v < best.v * .97) alt = { ...b2, d: (1 - b2.v / best.v) * 100 }; }
    return { it, k, color, cs, best, med, d: r ? (r - 1) * 100 : null, bajoMed: (1 - best.v / med) * 100, alt, uni: it.tipo === "exacto" ? " c/u" : UNI_CORTA[it.base], c: cambio(best.i, best.t) };
  });
  const orden = { verde: 0, amarillo: 1, gris: 2, rojo: 3, vacio: 4 };
  return { filas, orden: [...filas].sort((a, b) => orden[a.color] - orden[b.color]), n: Object.fromEntries(Object.keys(ESTADOS).map(c => [c, filas.filter(f => f.color === c).length])),
    halla: palabras(S.se_q).join("").length < 3 ? [] : buscar(S.se_q).r.filter(i => precios(i).length).slice(0, 6) };
}

function mCanasta() {
  const ts = ORDEN_T, f = S.ca_pers / 4, cats = CATS.map(c => ({ ...c, qty: CANT[c.id] ?? +(c.qty * f).toFixed(2) })).filter(c => c.qty > 0);
  const { porTienda, mixto } = costoCanasta(cats, ts), sup = costoCanasta(cats, ["car", "ano"]);
  const comunes = cats.filter(c => ts.every(t => porTienda[t].items[c.id])), enSuper = cats.filter(c => ["car", "ano"].every(t => porTienda[t].items[c.id]));
  const suma = (t, cs) => cs.reduce((s, c) => s + porTienda[t].items[c.id].costo, 0);
  const comp = ts.map(t => ({ t, total: suma(t, comunes), tiene: cats.length - porTienda[t].faltan.length })).sort((a, b) => a.total - b.total);
  const supers = ["car", "ano"].map(t => ({ t, total: suma(t, enSuper) })).sort((a, b) => a.total - b.total);
  const filas = cats.map(c => { const e = ts.map(t => porTienda[t].items[c.id] && { t, ...porTienda[t].items[c.id] }).filter(Boolean).sort((a, b) => a.costo - b.costo); return { c, e, lo: e[0], hi: e[e.length - 1] }; }).filter(x => x.lo);
  return { filas, grupos: [...new Set(filas.map(x => x.c.grupo))], comp, supers, comunes: comunes.length, enSuper: enSuper.length, total: cats.length, mixto: mixto.total, mixtoSuper: sup.mixto.total, porTiendaMixto: contar(Object.values(mixto.items), x => x.t) };
}

let FMAY = null;
function filasMayorista() {
  return FMAY || (FMAY = CATS.flatMap(c => c.productos.flatMap(p => {
    const min = ["car", "ano"].filter(t => p.o[t] && !p.o[t].err), may = ["dia", "max"].filter(t => p.o[t] && !p.o[t].err), i = PORE[p.ean];
    if (!i || !min.length || !may.length) return [];
    const tr = min.reduce((a, b) => p.o[b].p < p.o[a].p ? b : a);
    return may.map(tw => { const r = p.o[tr].p, w = p.o[tw].p, bulto = p.o[tw].bulto || 1, u = c.qty && p.q ? c.qty / p.q : null; return { i, c, tr, tw, r, w, ah: (1 - w / r) * 100, bulto, pb: p.o[tw].pb || w * bulto, meses: u ? bulto / u : null, ahMes: u ? (r - w) * u : null, ahBulto: (r - w) * bulto }; });
  })));
}
function mMayorista() {
  const todas = filasMayorista(), si = todas.filter(f => f.ah > 0), fs = todas.filter(f => f.ahMes > 0 && (!S.ma_t || f.tw === S.ma_t) && f.meses <= +S.ma_meses).sort((a, b) => S.ma_orden === "pb" ? a.pb - b.pb : b[S.ma_orden] - a[S.ma_orden]);
  return { todas, total: fs.length, filas: fs.slice(0, S.ma_n), mas: fs.length > S.ma_n, conviene: Math.round(si.length / todas.length * 100), ahMed: mediana(todas.map(f => f.ah)), bultoMed: mediana(todas.map(f => f.pb)), peores: todas.filter(f => f.ah <= 0).sort((a, b) => a.ah - b.ah).slice(0, 4), comp: RES.comparaciones };
}

function mTablero() {
  const mapa = CATS.filter(c => c.resumen.mediana_pp).map(c => { const e = ORDEN_T.map(t => c.resumen.tiendas[t] ? { t, v: c.resumen.tiendas[t].min_pp } : { t, v: null }), lo = Math.min(...e.filter(x => x.v).map(x => x.v)); return { c, e: e.map(x => ({ ...x, d: x.v ? (x.v / lo - 1) * 100 : null })) }; });
  const gana = contar(mapa.flatMap(m => m.e.filter(x => x.d === 0)), x => x.t);
  const rank = RANK.map(i => { const ts = ORDEN_T.filter(t => i[t] && (S.ta_modo === "todos" || !esMay(t))).map(t => ({ t, p: i[t][0], bulto: i[t][1] || 0 })).sort((a, b) => a.p - b.p); if (ts.length < 2) return null; const lo = ts[0], hi = ts[ts.length - 1]; return { i, lo, hi, ts, pct: (hi.p / lo.p - 1) * 100, plata: hi.p - lo.p }; }).filter(f => f && f.pct <= 150).sort((a, b) => b[S.ta_medida] - a[S.ta_medida]).slice(0, 20);
  const mov = MOV.filter(m => S.ta_mov === "baja" ? m.d < 0 : m.d > 0).filter(m => !S.quien || TIENDAS[m.t].tipo === S.quien).sort((a, b) => S.ta_mov === "baja" ? a.d - b.d : b.d - a.d).slice(0, 20);
  return { mapa, gana, rank, mov, suben: MOV.filter(m => m.d > 0).length, bajan: MOV.filter(m => m.d < 0).length, comp: RES.comparaciones, n: ITEMS.length, nOf: Object.keys(OFE).length, errores: RES.errores, dudosos: RES.n_sospechosos_catalogo };
}
let MOV = [];

function mLista() {
  const its = LISTA.map(e => PORE[e]).filter(Boolean), ts = ORDEN_T.map(t => ({ t, total: its.reduce((s, i) => s + (i[t] ? i[t][0] : 0), 0), tiene: its.filter(i => i[t]).length }));
  return { filas: its.map(i => ({ i, ps: ORDEN_T.filter(t => i[t]).map(t => ({ t, p: i[t][0], bulto: esMay(t) ? i[t][2] || 1 : 0 })).sort((a, b) => a.p - b.p) })), ts, mejor: its.reduce((s, i) => s + Math.min(...ORDEN_T.filter(t => i[t]).map(t => i[t][0])), 0) };
}

/* ---------- editor de referencias y ficha de producto (ventanas compartidas, cada propuesta les pone su piel) ---------- */
let E = null;
const enE = (e, t) => E.items.findIndex(x => x.e === e && x.t === t);
function abrirEditor(r, q = "", tipo = "") {
  E = r ? { id: r.id, nombre: r.nombre, busq: r.busq || r.nombre, base: r.base, items: r.items.map(x => ({ ...x })), n: 20 } : { id: null, nombre: q, busq: tipo ? S.bu_q : q, tipo, base: null, items: [], n: 20 };
  $("dlg").className = "editor";
  $("dlg").innerHTML = `<div class="dcab"><h2>${r ? "Editar referencia" : "Nueva referencia"}</h2><button class="cerrar" data-hacer="cerrar" aria-label="Cerrar">×</button></div><div class="dcuerpo">
    <label for="enom">Nombre</label><input id="enom" value="${esc(E.nombre)}" placeholder="Aceite de girasol" autocomplete="off">
    <label for="ebus">Buscar productos</label><input type="search" id="ebus" value="${esc(E.busq)}" autocomplete="off"><p class="nota">Tocá los precios que para vos son normales. Si elegís varios, los promedio por litro o kilo.</p><div id="elis"></div></div><div class="dpie" id="efoot"></div>`;
  pintarEditor(); if (!$("dlg").open) $("dlg").showModal();
}
function pintarEditor() {
  const r = buscar(E.busq)[E.tipo ? "todos" : "r"].filter(i => (!E.tipo || i.g === E.tipo) && i.q && !i.x && precios(i).length), base = E.base || baseComun(r), n = E.items.length;
  r.sort((a, b) => (b.b === base) - (a.b === base) || (precios(a)[0].pp - precios(b)[0].pp));
  $("elis").innerHTML = (n ? `<ul class="elegidos">${E.items.map((x, k) => `<li><span>${esc(x.n)}<small>${x.t ? T(x.t) : "Visto por mí"} · ${pesos(x.p)}</small></span><button data-hacer="quitarE" data-k="${k}">Quitar</button></li>`).join("")}</ul>` : "") + r.slice(0, E.n).map(i => `<div class="cand"><b>${esc(i.n)}</b><div>${precios(i).map(o => `<button data-hacer="elegirE" data-e="${i.e}" data-t="${o.t}" aria-pressed="${enE(i.e, o.t) >= 0}" ${E.base && i.b !== E.base ? "disabled" : ""}>${T(o.t)}<b>${pesos(o.p)}</b><small>${porU(o.pp, i.b)}</small></button>`).join("")}</div></div>`).join("") + (r.length > E.n ? `<button class="bt2" data-hacer="masE">Ver más</button>` : "");
  $("efoot").innerHTML = `<span>${n ? `${n > 1 ? `Promedio de ${n}` : "1 precio"}: <b>${porU(valorRef(E), E.base)}</b>` : "Elegí al menos un precio"}</span><button class="bt" data-hacer="guardarE" ${n ? "" : "disabled"}>Guardar</button>`;
}
function abrirFicha(e) {
  const i = PORE[e]; if (!i) return;
  const ps = ORDEN_T.filter(t => i[t]).map(t => ({ t, p: i[t][0], bulto: esMay(t) ? i[t][2] || 1 : 0, c: cambio(i, t), s: serie(i, t) })).sort((a, b) => a.p - b.p), of = ofertasDe(i), hi = ps[ps.length - 1].p;
  const vals = ps.flatMap(o => o.s), lo = Math.min(...vals), mx = Math.max(...vals), r = mx - lo || mx * .1, W = 600, H = 150, X = k => 6 + k * (W - 12) / Math.max(1, HIST.dias.length - 1), Y = v => H - 12 - (v - lo) / r * (H - 24);
  $("dlg").className = "ficha";
  $("dlg").innerHTML = `<div class="dcab"><h2>${esc(i.n)}</h2><button class="cerrar" data-hacer="cerrar" aria-label="Cerrar">×</button></div><div class="dcuerpo"><p class="nota">${esc(i.m)}${i.q ? " · " + cantTxt(i.q, i.b) : ""}${i.g ? " · " + esc(TIPOS[famDe(i)][0]) : ""} · código ${esc(i.e)}</p>
    ${i.x ? `<p class="duda">Dato dudoso: puede ser un pack contra una unidad.</p>` : ""}
    <ul class="fprecios">${ps.map(o => `<li><span class="fn"><i style="background:${TIENDAS[o.t].c}"></i>${T(o.t)}${o.bulto > 1 ? `<small>bulto de ${o.bulto}: ${pesos(o.p * o.bulto)}</small>` : ""}</span><span class="fb"><i style="width:${o.p / hi * 100}%"></i></span><b>${pesos(o.p)}</b><small class="fc">${o.c ? `${o.c.d > 0 ? "▲" : "▼"} ${Math.abs(o.c.d).toFixed(0)}%` : ""}</small></li>`).join("")}</ul>
    ${of.map(o => `<p class="fof"><b>${pesos(o.p)}</b> en oferta en ${T(o.t)} (−${o.desc.toFixed(0)}%). ${COND_LARGA[o.cond]}, hasta el ${fechaCorta(o.hasta)}.</p>`).join("")}
    <h3>Últimos ${HIST.dias.length} días</h3><svg class="fhist" viewBox="0 0 ${W} ${H}" role="img" aria-label="Evolución del precio">${ps.map(o => `<polyline points="${o.s.map((v, k) => X(k).toFixed(1) + "," + Y(v).toFixed(1)).join(" ")}" fill="none" stroke="${TIENDAS[o.t].c}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>`).join("")}</svg><div class="fdias"><span>${fechaCorta(HIST.dias[0])}</span><span>${ps.some(o => o.c) ? `entre ${pesos(lo)} y ${pesos(mx)}` : "sin cambios"}</span><span>${fechaCorta(HIST.dias[HIST.dias.length - 1])}</span></div></div>
    <div class="dpie"><button class="bt2" data-hacer="estrella" data-e="${i.e}">${LISTA.includes(i.e) ? "Quitar de mi lista" : "Agregar a mi lista"}</button><button class="bt" data-hacer="vigilar" data-e="${i.e}">Vigilar precio</button></div>`;
  if (!$("dlg").open) $("dlg").showModal();
}

/* ---------- acciones ---------- */
const HACER = {
  cerrar() { $("dlg").close(); }, ver(d) { abrirFicha(d.e); },
  estrella(d) { LISTA = LISTA.includes(d.e) ? LISTA.filter(x => x !== d.e) : [...LISTA, d.e]; escribir("p7_lista", LISTA); if ($("dlg").open) $("dlg").close(); pintar(); avisar(LISTA.includes(d.e) ? "Agregado a tu lista" : "Quitado de tu lista"); },
  vigilar(d) { const i = PORE[d.e]; if (!SEM.some(s => s.tipo === "exacto" && s.eans.includes(i.e))) { SEM.unshift({ id: nuevoId(), tipo: "exacto", nombre: i.n, eans: [i.e], objetivo: null, base: "u" }); escribir("p7_semaforo", SEM); } S.se_q = ""; if ($("dlg").open) $("dlg").close(); ir("semaforo"); },
  vigilarCat(d) { const c = CAN[d.c]; SEM.unshift({ id: nuevoId(), tipo: "categoria", nombre: c.nombre, cat: c.id, marcas: [], objetivo: null, base: c.base }); escribir("p7_semaforo", SEM); S.se_q = ""; ir("semaforo"); },
  soltar(d) { SEM.splice(+d.k, 1); escribir("p7_semaforo", SEM); pintar(); },
  sugerir(d) { const f = mSemaforo().filas[+d.k]; SEM[+d.k].objetivo = Math.round(f.med); escribir("p7_semaforo", SEM); pintar(); },
  buscar(d) { Object.assign(S, { bu_q: d.q }, RESET.bu_q); ir("buscar"); },
  tam(d) { const b = elegido().base, q = +d.q; S.es_uni = UNIDADES[b].length > 1 && q >= 1 ? 1 : 0; S.es_cont = String(+(q / UNIDADES[b][S.es_uni][1]).toFixed(3)).replace(".", ","); S.es_foco = "es_precio"; pintar(true); },
  tecla(d) { let v = S[S.es_foco]; v = d.k === "<" ? v.slice(0, -1) : d.k === "C" ? "" : v.length < 9 ? v + d.k : v; S[S.es_foco] = v; pintar(); },
  limpiar() { S.es_precio = S.es_cont = ""; pintar(true); },
  nueva(d) { abrirEditor(null, d.q || "", d.tipo || ""); }, editar(d) { abrirEditor(REFS.find(r => r.id === d.id)); },
  usar(d) { Object.assign(S, { es_sel: "r:" + d.id, es_precio: "" }, RESET.es_sel); ir("es"); },
  usarCat(d) { Object.assign(S, { es_sel: "c:" + d.c, es_precio: "" }, RESET.es_sel); ir("es"); },
  borrar(d) { const r = REFS.find(x => x.id === d.id); if (confirm(`¿Borrar la referencia «${r.nombre}»?`)) { REFS = REFS.filter(x => x !== r); guardarRefs(); pintar(); } },
  actualizar(d) { REFS.find(r => r.id === d.id).items.forEach(x => { const h = hoyDe(x); if (h) { x.p = h; x.f = esMay(x.t) ? META.fecha_mayorista : META.fecha_minorista; } }); guardarRefs(); pintar(); },
  sumar() { const m = mEs(); m.r.items.push({ n: `${m.nombre}, ${cantTxt(m.res.q, m.base)}`, p: m.res.p, q: m.res.q, f: HOY }); guardarRefs(); S.es_precio = S.es_cont = ""; ir("refs"); },
  quitarE(d) { E.items.splice(+d.k, 1); if (!E.items.length) E.base = null; pintarEditor(); }, masE() { E.n += 20; pintarEditor(); },
  elegirE(d) { const i = PORE[d.e], k = enE(d.e, d.t); if (k >= 0) { E.items.splice(k, 1); if (!E.items.length) E.base = null; } else { E.base = i.b; E.items.push({ e: i.e, t: d.t, n: i.n, p: i[d.t][0], q: i.q, f: esMay(d.t) ? META.fecha_mayorista : META.fecha_minorista }); } pintarEditor(); },
  guardarE() { const r = { id: E.id || nuevoId(), nombre: $("enom").value.trim() || E.busq.trim() || "Sin nombre", busq: E.busq.trim(), base: E.base, items: E.items }, k = REFS.findIndex(x => x.id === r.id); k >= 0 ? REFS[k] = r : REFS.push(r); guardarRefs(); S.es_sel = "r:" + r.id; $("dlg").close(); ir("refs"); },
  restaurarCanasta() { CANT = {}; escribir("p7_canasta", CANT); pintar(); },
};
function avisar(t) { let a = $("aviso7"); if (!a) { a = document.createElement("div"); a.id = "aviso7"; a.setAttribute("role", "status"); document.body.append(a); } a.textContent = t; a.classList.add("on"); clearTimeout(avisar.k); avisar.k = setTimeout(() => a.classList.remove("on"), 1800); }

/* ---------- dibujo y eventos ---------- */
let VISTAS = {}, vista = "es", alPintar = () => {};
function pintar(entera = false) {
  const v = VISTAS[vista], m = $("vista");
  if (entera) m.innerHTML = v.fijo();
  const d = v.din ? v.din() : {};
  Object.entries(d).forEach(([k, h]) => document.querySelectorAll(`[data-din="${k}"]`).forEach(n => { n.innerHTML = h; }));
  document.querySelectorAll("[data-set]").forEach(b => { const [k, x] = b.dataset.set.split("="); b.setAttribute("aria-pressed", String(S[k]) === x); });
  document.querySelectorAll("[data-alt]").forEach(b => b.setAttribute("aria-pressed", !!S[b.dataset.alt]));
  document.querySelectorAll("[data-val]").forEach(n => { if (n !== document.activeElement && n.value !== String(S[n.dataset.val])) n.value = S[n.dataset.val]; });
  alPintar(vista, entera);
}
function ir(v) {
  if (!META || !HIST.dias.length) return; // todavía cargando
  vista = VISTAS[v] ? v : Object.keys(VISTAS)[0];
  document.body.dataset.vista = vista;
  document.querySelectorAll("[data-ir]").forEach(b => b.dataset.ir === vista ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"));
  pintar(true); history.replaceState(null, "", "#" + vista); scrollTo(0, 0);
}
function poner(k, x) { if (typeof S[k] === "number") x = +x; S[k] = x; Object.assign(S, RESET[k] || {}); if (k === "quien") escribir("p7_quien", x); pintar(ENTERA.has(k)); }
document.addEventListener("click", ev => {
  const b = ev.target.closest("button,[data-hacer],[data-ir]"); if (!b) return; const d = b.dataset;
  if (d.ir) { ev.preventDefault(); ir(d.ir); }
  else if (d.set) { const k = d.set.indexOf("="); poner(d.set.slice(0, k), d.set.slice(k + 1)); }
  else if (d.alt) poner(d.alt, !S[d.alt]);
  else if (d.mas) { S[d.mas] += 24; pintar(); }
  else if (d.hacer) HACER[d.hacer](d);
});
let demora; const luego = f => { clearTimeout(demora); demora = setTimeout(f, 160); };
document.addEventListener("input", ev => {
  const t = ev.target, k = t.dataset.val;
  if (t.id === "ebus") { E.busq = t.value; E.tipo = ""; E.n = 20; luego(pintarEditor); }
  else if (k) { if (t.tagName === "SELECT") poner(k, t.value); else { S[k] = t.value; Object.assign(S, RESET[k] || {}); luego(() => pintar()); } }
});
document.addEventListener("change", ev => {
  const d = ev.target.dataset, v = nroDec(ev.target.value);
  if (d.obj !== undefined) { SEM[+d.obj].objetivo = v; escribir("p7_semaforo", SEM); pintar(); }
  if (d.cant) { CANT[d.cant] = v || 0; escribir("p7_canasta", CANT); pintar(); }
});
document.addEventListener("focusin", ev => { if (ev.target.dataset.val === "es_precio" || ev.target.dataset.val === "es_cont") S.es_foco = ev.target.dataset.val; });

/** Punto de entrada de cada propuesta. */
async function arrancar(vistas, cb) {
  VISTAS = vistas; if (cb) alPintar = cb;
  const dlg = document.createElement("dialog"); dlg.id = "dlg"; document.body.append(dlg);
  dlg.addEventListener("click", e => { if (e.target === dlg) dlg.close(); });
  try {
    const [cat, can, of, dif, res, his] = await Promise.all(["catalogo", "canasta", "ofertas", "diferencias", "resumen", "historia"].map(n => cargar(n, "../../data/")));
    META = cat.meta; TIPOS = cat.tipos; OFE = of.items; CATS = can.categorias; RES = res; HIST = his; RANK = dif.items;
    const en = {}; CATS.forEach(c => { CAN[c.id] = c; c.productos.forEach(p => en[p.ean] = { p, c }); });
    cat.items.forEach(i => {
      const k = en[i.e];
      if (k && k.p.q) { i.b = k.c.base; i.q = k.p.q; }
      else if (i.q) {
        let [v, u] = i.q; const m = normTxt(i.n).match(/\d\s?(ml|cc|cm3|lts?|l|g|grs?|kgs?)\b\.?\s*$/);
        if (m && u !== "u") u = /^(ml|cc|cm3|l)/.test(m[1]) ? "ml" : "g";
        i.b = u === "g" ? "kg" : u === "ml" ? "l" : "u"; i.q = u === "u" ? v : v / 1000; if (!(i.q > 0)) i.q = null;
      } else i.q = null;
      if (k && Object.values(k.p.o).some(o => o.err)) i.x = 1;
      i.tk = tokens(i.n + " " + i.m + " " + (k ? k.c.nombre : "")); i.tk0 = /\b\d{1,2}w\b|hornillo|\bmotor/i.test(i.n) ? [] : [tokens(i.n)[0] || ""];
      if (k) i.tk0.push(tokens(k.c.nombre)[0]);
      PORE[i.e] = i;
    });
    ITEMS = cat.items;
    MOV = Object.entries(HIST.p).flatMap(([e, ts]) => PORE[e] && !PORE[e].x ? Object.keys(ts).map(t => ({ i: PORE[e], ...cambio(PORE[e], t) })).filter(m => m.t) : []);
    // la primera vez parte de lo que ya armaste en P6 y P3; después cada cosa se guarda aparte y no toca esos prototipos
    REFS = leer("p7_refs", null) || leer("p6_refs_v1", []); SEM = leer("p7_semaforo", null) || leer("p3_items_v1", null) || EJ_SEM; LISTA = leer("p7_lista", []); CANT = leer("p7_canasta", {});
    if (!REFS.length && !leer("p7_refs", null)) REFS = refsDeEjemplo();
    if (/[?&]demo/.test(location.search)) { // estado de muestra para las capturas; no se guarda
      Object.assign(S, { es_precio: "3500", es_cont: "900" }); REFS = refsDeEjemplo(); LISTA = ["leche", "yerba", "aceite_girasol", "fideos"].map(c => CAN[c].productos.filter(p => Object.keys(p.o).length > 2 && PORE[p.ean] && !PORE[p.ean].x).map(p => p.ean)[0]).filter(Boolean);
      SEM = EJ_SEM.map((x, k) => { const c = candidatos(x).map(o => o.v).sort((a, b) => a - b); return { ...x, objetivo: Math.round((c[0] || 0) * [1.05, .8, .95, 1.1, 1, .85, 1.02][k]) || null }; });
    }
    prepararRefs();
    document.body.classList.add("listo"); ir(location.hash.slice(1));
  } catch (e) { console.error(e); $("vista").innerHTML = `<p style="padding:24px">No se pudieron cargar los precios. Revisá la conexión y volvé a abrir la página.</p>`; }
}
/** Sin referencias propias, dos de muestra (marcadas) para que la pantalla no arranque vacía. */
function refsDeEjemplo() {
  return [["aceite_girasol", "Aceite de girasol", "aceite girasol"], ["yerba", "Yerba", "yerba"]].map(([c, nombre, busq]) => {
    const ps = CAN[c].productos.filter(p => p.q && p.o.car && !p.o.car.err && p.o.ano && !p.o.ano.err && PORE[p.ean]).slice(2, 5);
    return { id: "ej" + c.replace(/_/g, ""), nombre, busq, base: CAN[c].base, ej: true, items: ps.map(p => ({ e: p.ean, t: "car", n: PORE[p.ean].n, p: p.o.car.p, q: p.q, f: META.fecha_minorista })) };
  }).filter(r => r.items.length);
}
const LEGAL = () => `Precios informados al SEPA (Secretaría de Comercio, CC‑BY 4.0) al ${fechaCorta(META.fecha_minorista)}, mayoristas al ${fechaCorta(META.fecha_mayorista)}. En verificación: todavía sin contrastar en góndola. Diarco informa con IVA, a confirmar. Los mayoristas informan el precio por unidad comprando el bulto cerrado. Sin relación con los comercios.`;
/** Código de barras EAN-13 real (se puede escanear). Devuelve "" si el código no es EAN-13 válido. */
function barras(ean, alto = 44) {
  const s = String(ean).padStart(13, "0"); if (!/^\d{13}$/.test(s)) return "";
  const L = ["0001101", "0011001", "0010011", "0111101", "0100011", "0110001", "0101111", "0111011", "0110111", "0001011"], PAR = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG", "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"];
  if ((10 - [...s.slice(0, 12)].reduce((a, c, k) => a + c * (k % 2 ? 3 : 1), 0) % 10) % 10 !== +s[12]) return "";
  const inv = x => [...x].map(c => c === "1" ? "0" : "1").join(""), rev = x => [...x].reverse().join("");
  const b = "101" + [...s.slice(1, 7)].map((d, k) => PAR[s[0]][k] === "L" ? L[d] : rev(inv(L[d]))).join("") + "01010" + [...s.slice(7)].map(d => inv(L[d])).join("") + "101";
  let r = ""; for (let k = 0; k < 95;) { if (b[k] === "1") { let n = 1; while (b[k + n] === "1") n++; r += `<rect x="${k + 11}" width="${n}" height="${alto}"/>`; k += n; } else k++; }
  return `<svg class="barras" viewBox="0 0 117 ${alto}" preserveAspectRatio="none" role="img" aria-label="Código ${s}" shape-rendering="crispEdges">${r}</svg>`;
}
