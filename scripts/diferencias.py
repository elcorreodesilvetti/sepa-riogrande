"""Ranking de mayores diferencias de precio por mismo código de barras (EAN).

Lee data/catalogo.json (generado por procesar.py) y escribe data/diferencias.json.
Fotos: Open Food Facts / Open Beauty Facts / Open Products Facts (datos abiertos, ODbL/CC-BY-SA)
y, si no hay, las tiendas online de Carrefour, Jumbo y Masonline (sólo con código idéntico).
Las de tiendas se enlazan con su fuente, no se copian: son de los comercios o las marcas.
Sólo para los ~100 productos del ranking; no usar para bajar el catálogo entero.
Las búsquedas se guardan en data/imagenes_cache.json para no repetirlas.

Uso: python scripts/diferencias.py [--sin-red]
--sin-red: usa sólo las fotos ya guardadas (así corre el proceso diario)
"""
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "data"
T_TODAS = ["car", "ano", "dia", "max"]
MODOS = {"todos": T_TODAS, "minoristas": ["car", "ano"], "mayoristas_vs_super": T_TODAS}
TOP = 20
LIMITE_DUDOSO = 2.5  # más de 2,5 veces: casi siempre pack vs. unidad mal cargado
FUENTES = [
    ("Open Food Facts", "https://world.openfoodfacts.org"),
    ("Open Beauty Facts", "https://world.openbeautyfacts.org"),
    ("Open Products Facts", "https://world.openproductsfacts.org"),
]
TIENDAS_ONLINE = [
    ("Carrefour", "https://www.carrefour.com.ar"),
    ("Jumbo", "https://www.jumbo.com.ar"),
    ("Masonline", "https://www.masonline.com.ar"),
]
LOTE = 20  # códigos por consulta a cada tienda
UA = "sepa-riogrande-prototipo/0.1 (datos abiertos SEPA)"


def metricas(fila, tiendas):
    ps = {t: fila[t][0] for t in tiendas if t in fila}
    if len(ps) < 2:
        return None
    lo = min(ps, key=ps.get)
    hi = max(ps, key=ps.get)
    return {"lo": lo, "hi": hi, "pct": ps[hi] / ps[lo] - 1, "abs": ps[hi] - ps[lo], "ratio": ps[hi] / ps[lo]}


def candidatos(items):
    """Unión de los top de cada combinación modo × orden × (con/sin dudosos)."""
    elegidos = {}
    for modo, tiendas in MODOS.items():
        filas = []
        for f in items:
            m = metricas(f, tiendas)
            if not m:
                continue
            if modo == "mayoristas_vs_super":
                tipos = {m["lo"] in ("dia", "max"), m["hi"] in ("dia", "max")}
                if tipos != {True, False}:
                    continue
            filas.append((f, m))
        for orden in ("pct", "abs"):
            for con_dudosos in (False, True):
                sel = [x for x in filas if con_dudosos or x[1]["ratio"] <= LIMITE_DUDOSO]
                sel.sort(key=lambda x: -x[1][orden])
                for f, _ in sel[:TOP]:
                    elegidos[f["e"]] = f
    return list(elegidos.values())


def buscar_foto(ean, cache):
    if ean in cache:
        return cache[ean]
    res = None
    if ean.isdigit() and len(ean) in (8, 12, 13, 14):
        for nombre, base in FUENTES:
            url = f"{base}/api/v2/product/{ean}.json?fields=image_front_small_url,image_front_url"
            d = None
            for intento in range(4):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": UA})
                    with urllib.request.urlopen(req, timeout=20) as r:
                        d = json.load(r)
                    break
                except urllib.error.HTTPError as e:
                    if e.code == 404:  # no está en esta base
                        d = {}
                        break
                    if e.code == 429:  # demasiadas consultas: esperar y reintentar
                        time.sleep(30 * (intento + 1))
                        continue
                    print("  error", ean, nombre, e)
                    return None
                except Exception as e:  # red caída: no cachear, reintentar otro día
                    print("  error", ean, nombre, e)
                    return None
            if d is None:
                print("  sin respuesta (límite)", ean, nombre)
                return None
            time.sleep(2)  # ir despacio para no saturar el servicio
            p = d.get("product") or {}
            img = p.get("image_front_small_url") or p.get("image_front_url")
            if d.get("status") == 1 and img:
                res = {"u": img, "f": nombre, "l": f"{base}/product/{ean}"}
                break
    cache[ean] = res
    return res


def buscar_en_tiendas(eans, cache):
    """Completa las fotos que faltan. En cache: None = falta mirar en tiendas; False = no está en ninguna."""
    faltan = [e for e in eans if e in cache and cache[e] is None and e.isdigit() and len(e) in (8, 12, 13, 14)]
    completo = True
    for nombre, base in TIENDAS_ONLINE:
        hallados = 0
        for i in range(0, len(faltan), LOTE):
            lote = set(faltan[i:i + LOTE])
            fq = ",".join(f"alternateIds_Ean:{e}" for e in sorted(lote))
            url = f"{base}/api/catalog_system/pub/products/search?_from=0&_to=49&fq={fq}"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=20) as r:
                    productos = json.load(r)
            except Exception as e:  # no marcar como inexistente: se reintenta la próxima vez
                print("  error", nombre, e)
                completo = False
                continue
            for p in productos:
                for sku in p.get("items", []):
                    ean = sku.get("ean")
                    if ean in lote and not cache[ean] and sku.get("images"):
                        # pedir la versión de 200 px en vez de la original
                        img = re.sub(r"/ids/(\d+)/", r"/ids/\1-200-200/", sku["images"][0]["imageUrl"])
                        cache[ean] = {"u": img, "f": nombre, "l": p["link"]}
                        hallados += 1
            time.sleep(1.5)
        faltan = [e for e in faltan if not cache[e]]
        print(f"  {nombre}: {hallados} fotos; faltan {len(faltan)}")
    if completo:
        for e in faltan:
            cache[e] = False


def main():
    sin_red = "--sin-red" in sys.argv
    cat = json.loads((DATA / "catalogo.json").read_text(encoding="utf-8"))
    items = candidatos(cat["items"])
    cache_p = DATA / "imagenes_cache.json"
    cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
    salida = []
    for i, f in enumerate(items):
        fila = {k: f[k] for k in ("e", "n", "m") if k in f}
        if "q" in f:
            fila["q"] = f["q"]
        for t in T_TODAS:
            if t in f:
                fila[t] = [f[t][0]] + ([f[t][2]] if len(f[t]) > 2 else [])  # precio [, bulto]
        if not sin_red:
            buscar_foto(f["e"], cache)
        salida.append(fila)
        if (i + 1) % 20 == 0:
            print(f"  {i + 1}/{len(items)}")
            cache_p.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8") if not sin_red else None
    if not sin_red:
        buscar_en_tiendas([x["e"] for x in salida], cache)
        cache_p.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    for x in salida:
        if cache.get(x["e"]):
            x["img"] = cache[x["e"]]
    out = {"meta": cat["meta"], "top": TOP, "limite_dudoso": LIMITE_DUDOSO, "items": salida}
    (DATA / "diferencias.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    con = sum(1 for x in salida if x.get("img"))
    print(f"candidatos: {len(salida)}, con foto: {con}")


if __name__ == "__main__":
    main()
