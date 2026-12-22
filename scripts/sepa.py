"""Baja los ZIP diarios de SEPA, se queda con Río Grande y guarda la historia.

La historia (carpeta HIST, rama `historia` del repositorio) tiene:
  AAAA/AAAA-MM-DD_min.csv.gz  precios minoristas del día (comercio, sucursal, código, precio, oferta)
  AAAA/AAAA-MM-DD_may.csv.gz  precios mayoristas del día
  productos/AAAA-MM-DD_*.csv.gz  sólo los productos nuevos o cuya descripción cambió ese día
  indice.json                 cantidad de precios por comercio y día

Uso:
  python scripts/sepa.py bajar HIST [--zip min|may ARCHIVO]   baja los días que falten (o lee un ZIP local)
  python scripts/sepa.py armar HIST DESTINO                   arma los CSV para procesar.py con el último día bueno
  python scripts/sepa.py serie HIST ARCHIVO.json              evolución de los últimos 30 días (sólo lo que cambió)
"""
import csv
import datetime as dt
import gzip
import io
import json
import os
import re
import statistics
import sys
import tempfile
import time
import unicodedata
import urllib.request
import zipfile
from pathlib import Path

API = "https://datos.produccion.gob.ar/api/3/action/package_show?id="
FUENTES = {"min": "sepa-precios", "may": "precios-claros-sepa-mayoristas"}
DIAS = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
COMERCIOS = {"min": {"10": "car", "2": "ano"}, "may": {"65": "dia", "63": "max"}}
UA = {"User-Agent": "sepa-riogrande/1.0 (datos abiertos)"}
MINIMO = 0.6  # un comercio con menos del 60% de sus precios habituales se considera incompleto
ART = dt.timezone(dt.timedelta(hours=-3))

COLS = {
    "min": {"precio": ["id_comercio", "id_sucursal", "id_producto", "productos_precio_lista",
                       "productos_precio_unitario_promo1", "productos_leyenda_promo1",
                       "productos_precio_unitario_promo2", "productos_leyenda_promo2"],
            "prod": ["id_comercio", "id_producto", "productos_ean", "productos_descripcion", "productos_marca",
                     "productos_cantidad_presentacion", "productos_unidad_medida_presentacion",
                     "productos_cantidad_referencia", "productos_unidad_medida_referencia"]},
    "may": {"precio": ["id_comercio", "id_sucursal", "id_producto", "precio_unitario_bulto_por_unidad_venta_con_iva",
                       "precio_unitario_bulto_por_unidad_venta_sin_iva", "unidad_venta", "precio_bulto_con_iva",
                       "productos_precio_unitario_con_iva_promo1", "productos_leyenda_promo1"],
            "prod": ["id_comercio", "id_producto", "productos_ean", "productos_descripcion", "productos_marca"]},
}
PRECIO = {"min": "productos_precio_lista", "may": "precio_unitario_bulto_por_unidad_venta_con_iva"}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).upper().strip()


# ------------------------------------------------------------------ lectura de los ZIP
def leer_csv(z, nombre):
    """Filas de un CSV de SEPA (separador |). Las líneas finales de control tienen otra cantidad de columnas."""
    arch = next((i for i in z.namelist() if i.lower().split("/")[-1] == nombre), None)
    if not arch:
        return
    with io.TextIOWrapper(z.open(arch), encoding="utf-8-sig", errors="replace", newline="") as f:
        cab = None
        for linea in f:
            celdas = [c.strip().strip('"') for c in linea.rstrip("\r\n").split("|")]
            if cab is None:
                cab = [c.lower() for c in celdas]
            elif len(celdas) == len(cab):
                yield dict(zip(cab, celdas))


def es_rio_grande(s):
    if s["sucursales_provincia"].upper() not in ("AR-V", "V"):
        return False
    if "RIO GRANDE" in norm(s["sucursales_localidad"]):
        return True
    try:  # localidad mal escrita: decidir por coordenadas (Tolhuin y Ushuaia están más al sur)
        return -54.1 < float(s["sucursales_latitud"].replace(",", ".")) < -53.4
    except ValueError:
        return False


def extraer(ruta, tipo):
    """(fecha, filas) de Río Grande en un ZIP nacional."""
    filas, fecha = [], None
    with zipfile.ZipFile(ruta) as z:
        for i in z.infolist():
            if not i.filename.endswith(".zip"):
                continue
            m = re.search(r"\d{4}-\d{2}-\d{2}", i.filename)
            fecha = fecha or (m and m.group(0))
            with z.open(i) as crudo:
                try:
                    y = zipfile.ZipFile(io.BytesIO(crudo.read()))
                except zipfile.BadZipFile:
                    print(f"  aviso: ZIP interno dañado {i.filename}")
                    continue
            sucs = {(s["id_comercio"], s["id_bandera"], s["id_sucursal"]) for s in leer_csv(y, "sucursales.csv") if es_rio_grande(s)}
            if not sucs:
                continue
            n = 0
            for r in leer_csv(y, "productos.csv"):
                if (r["id_comercio"], r["id_bandera"], r["id_sucursal"]) in sucs:
                    filas.append(r)
                    n += 1
            print(f"  comercio {next(iter(sucs))[0]}: sucursales {sorted(s[2] for s in sucs)}, {n} precios")
    if not fecha:
        raise ValueError("el ZIP no trae fecha")
    return fecha, filas


# ------------------------------------------------------------------ historia
def leer_gz(p):
    with gzip.open(p, "rt", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def escribir_gz(p, cols, filas):
    p.parent.mkdir(parents=True, exist_ok=True)
    b = io.StringIO()
    w = csv.writer(b, lineterminator="\n")
    w.writerow(cols)
    w.writerows(filas)
    p.write_bytes(gzip.compress(b.getvalue().encode("utf-8"), 9, mtime=0))


def productos_al(hist, tipo, hasta="9999"):
    """Descripción de cada producto según lo último informado hasta esa fecha."""
    d = {}
    for p in sorted((hist / "productos").glob(f"*_{tipo}.csv.gz")):
        if p.name[:10] <= hasta:
            for r in leer_gz(p):
                d[(r["id_comercio"], r["id_producto"])] = r
    return d


def leer_indice(hist):
    p = hist / "indice.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"min": {}, "may": {}}


def guardar(hist, tipo, fecha, filas):
    cp, cd = COLS[tipo]["precio"], COLS[tipo]["prod"]
    filas = sorted(filas, key=lambda r: (r["id_comercio"], r["id_sucursal"], r["id_producto"]))
    escribir_gz(hist / fecha[:4] / f"{fecha}_{tipo}.csv.gz", cp, sorted({tuple(r.get(c, "") for c in cp) for r in filas}))
    antes, nuevos = productos_al(hist, tipo, fecha), {}
    for r in filas:
        k = (r["id_comercio"], r["id_producto"])
        if k in nuevos:
            continue
        v = tuple(r.get(c, "") for c in cd)
        if k not in antes or tuple(antes[k][c] for c in cd) != v:
            nuevos[k] = v
    if nuevos:
        escribir_gz(hist / "productos" / f"{fecha}_{tipo}.csv.gz", cd, [nuevos[k] for k in sorted(nuevos)])
    ind = leer_indice(hist)
    cuenta = {}
    for r in filas:
        cuenta[r["id_comercio"]] = cuenta.get(r["id_comercio"], 0) + 1
    ind[tipo][fecha] = cuenta
    ind[tipo] = dict(sorted(ind[tipo].items()))
    (hist / "indice.json").write_text(json.dumps(ind, indent=1) + "\n", encoding="utf-8")
    print(f"  guardado {fecha} {tipo}: {len(filas)} precios, {len(nuevos)} productos nuevos o cambiados")


# ------------------------------------------------------------------ descarga
def pedir(url, destino=None, intentos=4):
    for k in range(intentos):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                if destino is None:
                    return r.read()
                total, n = int(r.headers.get("Content-Length") or 0), 0
                with open(destino, "wb") as f:
                    while b := r.read(1 << 20):
                        f.write(b)
                        n += len(b)
                if total and n != total:
                    raise OSError(f"descarga cortada: {n} de {total} bytes")
                return n
        except Exception as e:
            print(f"  intento {k + 1} falló: {e}", flush=True)
            if k == intentos - 1:
                raise
            time.sleep(20 * (k + 1))


def publicados(tipo):
    """[(fecha de publicación, url)] de los 7 días disponibles."""
    d = json.loads(pedir(API + FUENTES[tipo]))["result"]["resources"]
    res = []
    for r in d:
        if norm(r["name"]).lower() in DIAS and r["url"].endswith(".zip"):
            f = dt.datetime.fromisoformat(r.get("last_modified") or r["created"]).replace(tzinfo=dt.timezone.utc)
            res.append((f.astimezone(ART).date().isoformat(), r["url"]))
    return sorted(res)


def bajar(hist):
    errores = []
    for tipo in ("min", "may"):
        try:
            lista = publicados(tipo)
        except Exception as e:
            errores.append(f"no se pudo consultar la lista {tipo}: {e}")
            continue
        for fecha, url in lista:
            if fecha in leer_indice(hist)[tipo]:
                continue
            print(f"{tipo} {fecha}: bajando", flush=True)
            tmp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
            tmp.close()
            try:
                t0 = time.time()
                n = pedir(url, tmp.name)
                print(f"  {n / 1e6:.0f} MB en {time.time() - t0:.0f} s", flush=True)
                f, filas = extraer(tmp.name, tipo)
                if f in leer_indice(hist)[tipo]:
                    print(f"  el archivo es del {f}, que ya estaba guardado")
                elif not filas:
                    errores.append(f"{tipo} {f}: sin precios de Río Grande")
                else:
                    guardar(hist, tipo, f, filas)
            except Exception as e:
                errores.append(f"{tipo} {fecha}: {e}")
            finally:
                os.unlink(tmp.name)
    return errores


# ------------------------------------------------------------------ último día bueno
def precios_de(hist, tipo, fecha, com):
    return [r for r in leer_gz(hist / fecha[:4] / f"{fecha}_{tipo}.csv.gz") if r["id_comercio"] == com]


def salto(tipo, a, b):
    """Mediana de precio nuevo / precio viejo en los productos en común (detecta errores de escala)."""
    def tabla(fs):
        d = {}
        for r in fs:
            try:
                d[(r["id_sucursal"], r["id_producto"])] = float(r[PRECIO[tipo]].replace(",", "."))
            except ValueError:
                pass
        return d
    a, b = tabla(a), tabla(b)
    rs = [b[k] / a[k] for k in b if a.get(k, 0) > 0 and b[k] > 0]
    return statistics.median(rs) if len(rs) >= 50 else 1.0


def dia_bueno(hist, tipo, com, avisos):
    ind = leer_indice(hist)[tipo]
    fechas = sorted(ind)
    for k in range(len(fechas) - 1, -1, -1):
        f, n = fechas[k], ind[fechas[k]].get(com, 0)
        previos = [ind[x].get(com, 0) for x in fechas[max(0, k - 14):k]]
        habitual = statistics.median(previos) if previos else 0
        if not n or n < MINIMO * habitual:
            avisos.append(f"{COMERCIOS[tipo][com]} {f}: {n} precios, lo habitual es {habitual:.0f}; se usa un día anterior")
            continue
        filas = precios_de(hist, tipo, f, com)
        ant = next((x for x in reversed(fechas[:k]) if ind[x].get(com, 0) >= MINIMO * habitual and ind[x].get(com)), None)
        if ant:
            s = salto(tipo, precios_de(hist, tipo, ant, com), filas)
            if not 0.6 < s < 1.7:
                avisos.append(f"{COMERCIOS[tipo][com]} {f}: los precios saltaron x{s:.2f} de un día al otro; se usa un día anterior")
                continue
        return f, filas
    raise SystemExit(f"No hay ningún día bueno de {COMERCIOS[tipo][com]}")


def armar(hist, destino):
    destino.mkdir(parents=True, exist_ok=True)
    avisos, fechas = [], {}
    for tipo in ("min", "may"):
        cp, cd = COLS[tipo]["precio"], COLS[tipo]["prod"]
        cols = cp + [c for c in cd if c not in cp]
        with open(destino / f"{tipo}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, cols)
            w.writeheader()
            for com, t in COMERCIOS[tipo].items():
                fechas[t], filas = dia_bueno(hist, tipo, com, avisos)
                prod = productos_al(hist, tipo, fechas[t])
                for r in filas:
                    w.writerow({**prod[(com, r["id_producto"])], **r})
    hoy = dt.datetime.now(ART).date()
    for t, f in fechas.items():
        if (hoy - dt.date.fromisoformat(f)).days > 2:
            avisos.append(f"{t}: el último dato bueno es del {f}")
    dias = len(leer_indice(hist)["min"])
    (destino / "fechas.json").write_text(json.dumps({"comercios": fechas, "dias_historia": dias, "avisos": avisos}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("fechas:", fechas, "| días de historia:", dias)
    return avisos


def serie(hist, archivo, dias=30):
    """Precio más bajo de cada comercio por día, sólo de los productos que cambiaron. null = ese día no informó."""
    ind = leer_indice(hist)
    fechas = sorted(set(ind["min"]) | set(ind["may"]))[-dias:]
    d = {}
    for k, f in enumerate(fechas):
        for tipo in ("min", "may"):
            if f not in ind[tipo]:
                continue
            for r in leer_gz(hist / f[:4] / f"{f}_{tipo}.csv.gz"):
                t = COMERCIOS[tipo].get(r["id_comercio"])
                try:
                    p = float(r[PRECIO[tipo]].replace(",", "."))
                except ValueError:
                    continue
                if t and p > 0:
                    v = d.setdefault(r["id_producto"], {}).setdefault(t, [None] * len(fechas))
                    v[k] = round(p, 2) if v[k] is None else min(v[k], round(p, 2))
    out = {}
    for ean, ts in d.items():
        cambio = {t: v for t, v in ts.items() if len({x for x in v if x is not None}) > 1}
        if cambio:
            out[ean] = cambio
    archivo.write_text(json.dumps({"dias": fechas, "p": out}, separators=(",", ":")), encoding="utf-8")
    print(f"serie: {len(fechas)} días, {len(out)} productos con cambios")
    return []


def main():
    orden, hist = sys.argv[1], Path(sys.argv[2])
    hist.mkdir(parents=True, exist_ok=True)
    if orden == "bajar":
        if "--zip" in sys.argv:
            k = sys.argv.index("--zip")
            tipo = sys.argv[k + 1]
            guardar(hist, tipo, *extraer(sys.argv[k + 2], tipo))
            return
        problemas = bajar(hist)
    elif orden == "armar":
        problemas = armar(hist, Path(sys.argv[3]))
    elif orden == "serie":
        problemas = serie(hist, Path(sys.argv[3]))
    else:
        raise SystemExit(__doc__)
    for p in problemas:
        print(f"::warning::{p}")
    # el paso final del proceso diario lee este archivo y avisa por mail si hubo problemas
    if problemas and os.environ.get("PROBLEMAS"):
        with open(os.environ["PROBLEMAS"], "a", encoding="utf-8") as f:
            f.writelines(p + "\n" for p in problemas)


if __name__ == "__main__":
    main()
