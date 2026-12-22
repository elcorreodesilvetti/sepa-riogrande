// Utilidades compartidas por los prototipos. Sin dependencias externas.
const TIENDAS = {
  car: { n: "Carrefour", tipo: "minorista", c: "#257de0", cd: "#338ced" },
  ano: { n: "La Anónima", tipo: "minorista", c: "#f47230", cd: "#e76624" },
  dia: { n: "Diarco", tipo: "mayorista", c: "#00b894", cd: "#00a888" },
  max: { n: "Maxiconsumo", tipo: "mayorista", c: "#f2a600", cd: "#d28e05" },
};
const ORDEN_T = ["car", "ano", "dia", "max"];
const UNI = { kg: "kg", l: "L", u: "unidad", m: "metro" };
const UNI_CORTA = { kg: "/kg", l: "/L", u: "/u", m: "/m" };

const _fmt0 = new Intl.NumberFormat("es-AR", { maximumFractionDigits: 0 });
const _fmt2 = new Intl.NumberFormat("es-AR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
function pesos(v) {
  if (v == null || isNaN(v)) return "—";
  return "$" + (Math.abs(v) < 100 ? _fmt2.format(v) : _fmt0.format(v));
}
function pct(v, dec = 0) {
  if (v == null || isNaN(v)) return "—";
  return (v > 0 ? "+" : "") + v.toFixed(dec).replace(".", ",") + "%";
}
function cantTxt(q, base) {
  if (!q) return "";
  if (base === "kg") return q >= 1 ? `${_fmt2.format(q).replace(",00", "")} kg` : `${_fmt0.format(q * 1000)} g`;
  if (base === "l") return q >= 1 ? `${_fmt2.format(q).replace(",00", "")} L` : `${_fmt0.format(q * 1000)} ml`;
  if (base === "u") return `${_fmt0.format(q)} u`;
  if (base === "m") return `${_fmt0.format(q)} m`;
  return "";
}
function normTxt(s) {
  return (s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}
async function cargar(nombre, prefijo = "../data/") {
  const r = await fetch(prefijo + nombre + ".json");
  if (!r.ok) throw new Error("No se pudo cargar " + nombre);
  return r.json();
}

// Aviso obligatorio en todas las páginas.
function bannerVerificacion(meta) {
  const fmin = meta ? meta.fecha_minorista.split("-").reverse().join("/") : "20/12/2026";
  const fmay = meta ? meta.fecha_mayorista.split("-").reverse().join("/") : "18/12/2026";
  return `<div class="aviso-verif" role="note">
    <strong>⚠ Datos en verificación.</strong> Precios oficiales informados al SEPA (no inventados), todavía sin contrastar en góndola.
    Minoristas: ${fmin} · Mayoristas: ${fmay} · Río Grande, TDF.
    <details><summary>Más detalles</summary>
      <ul>
        <li>Fuente: SEPA – Precios Claros, Secretaría de Comercio. Datos abiertos, licencia CC‑BY 4.0 (datos.produccion.gob.ar).</li>
        <li><b>Diarco</b> informa sus precios <b>con IVA 21%</b>; Maxiconsumo, sin IVA (régimen fueguino). Qué precio cobra Diarco en caja está <b>a confirmar</b>: se muestra tal como lo informa.</li>
        <li>Los <b>mayoristas</b> informan el precio por unidad <b>comprando el bulto cerrado</b>. Cuando el bulto es mayor a 1, se indica el desembolso total.</li>
        <li>Se descartan o marcan errores de carga: precio por kilo/litro fuera de escala, contenido de la descripción distinto del informado, y mismo código con precios muy distintos entre comercios.</li>
      </ul>
    </details>
  </div>`;
}
const CSS_AVISO = `.aviso-verif{background:#fff4d6;color:#4a3800;border:1px solid #f2c94c;border-radius:10px;padding:10px 14px;font-size:13.5px;line-height:1.45;margin:12px 0}
.aviso-verif details{margin-top:4px}.aviso-verif summary{cursor:pointer;text-decoration:underline}
.aviso-verif ul{margin:6px 0 0 18px;padding:0}`;
(function () {
  const st = document.createElement("style");
  st.textContent = CSS_AVISO;
  document.head.appendChild(st);
})();

// Texto de condiciones de compra mayorista.
function notaMayorista(t, o) {
  if (TIENDAS[t].tipo !== "mayorista") return "";
  let s = o.bulto > 1 ? `Sólo por bulto de ${o.bulto}: pagás ${pesos(o.pb)}` : "Se vende por unidad";
  if (t === "dia") s += ` · IVA a confirmar${o.p_sin_iva ? ` (informa sin IVA: ${pesos(o.p_sin_iva)})` : ""}`;
  return s;
}
const ERR_TXT = {
  atipico: "Precio por kilo/litro fuera de escala: probable error de carga",
  contenido_inconsistente: "El contenido informado no coincide con la descripción",
  dif_entre_comercios: "Mismo código con precio muy distinto entre comercios (¿pack vs unidad?)",
};

// Mejor oferta de un producto de la canasta (opcionalmente limitada a ciertas tiendas).
function mejorOferta(prod, tiendas = ORDEN_T, campo = "pp") {
  let best = null;
  for (const t of tiendas) {
    const o = prod.o[t];
    if (!o || o.err || o[campo] == null) continue;
    if (!best || o[campo] < best.o[campo]) best = { t, o };
  }
  return best;
}

// Costo de la canasta: para cada categoría, el producto más barato por kg/L en cada tienda.
function costoCanasta(categorias, tiendas, factor = 1) {
  const porTienda = {};
  for (const t of tiendas) porTienda[t] = { total: 0, faltan: [], items: {} };
  const mixto = { total: 0, items: {}, faltan: [] };
  for (const c of categorias) {
    const qty = c.qty * factor;
    if (!qty) continue;
    let mejorCat = null;
    for (const t of tiendas) {
      let best = null;
      for (const p of c.productos) {
        const o = p.o[t];
        if (!o || o.err || o.pp == null) continue;
        if (!best || o.pp < best.o.pp) best = { p, o };
      }
      if (best) {
        const costo = best.o.pp * qty;
        porTienda[t].total += costo;
        porTienda[t].items[c.id] = { ...best, costo };
        if (!mejorCat || costo < mejorCat.costo) mejorCat = { ...best, t, costo };
      } else porTienda[t].faltan.push(c.id);
    }
    if (mejorCat) {
      mixto.total += mejorCat.costo;
      mixto.items[c.id] = mejorCat;
    } else mixto.faltan.push(c.id);
  }
  return { porTienda, mixto };
}

function pie() {
  return `<footer class="pie">Prototipo hecho con datos abiertos del SEPA (Precios Claros, Secretaría de Comercio, CC‑BY 4.0).
  Sin relación con los comercios mencionados. <a href="../">Ver todos los prototipos</a></footer>`;
}
