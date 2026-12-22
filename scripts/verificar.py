"""Último control antes de publicar: si los datos armados no son razonables, corta y la página queda como estaba."""
import json
from pathlib import Path

D = Path(__file__).resolve().parent.parent / "data"
leer = lambda n: json.loads((D / f"{n}.json").read_text(encoding="utf-8"))

cat, can, ofe, dif = leer("catalogo"), leer("canasta"), leer("ofertas"), leer("diferencias")
items = cat["items"]
controles = {
    "más de 10.000 productos": len(items) > 10000,
    "los cuatro comercios con precios": all(sum(t in i for i in items) > 500 for t in ("car", "ano", "dia", "max")),
    "más de 40 categorías con precio típico": sum(bool(c["resumen"]["mediana_pp"]) for c in can["categorias"]) > 40,
    "más de la mitad de los productos con tipo": sum("g" in i for i in items) > len(items) / 2,
    "hay ranking de diferencias": len(dif["items"]) > 20,
    "ningún precio en cero": all(i[t][0] > 0 for i in items for t in ("car", "ano", "dia", "max") if t in i),
}
for k, ok in controles.items():
    print("ok   " if ok else "FALLA", k)
print(f"{len(items)} productos, {len(ofe['items'])} con oferta, datos: {cat['meta']['fechas']}")
if not all(controles.values()):
    raise SystemExit(1)
