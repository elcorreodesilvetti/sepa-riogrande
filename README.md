# Precios de Río Grande (TDF) — prototipos

Seis prototipos web con precios reales del **SEPA – Precios Claros** (Secretaría de Comercio, datos abiertos CC‑BY 4.0)
para Río Grande, Tierra del Fuego: Carrefour y La Anónima (minoristas), Diarco y Maxiconsumo (mayoristas).

**Datos en verificación**: precios oficiales informados por los comercios, todavía sin contrastar en góndola.

- Portada: https://elcorreodesilvetti.github.io/sepa-riogrande/
- `p1/` canasta del mes · `p2/` buscador (Góndola) · `p3/` semáforo personal · `p4/` mayorista vs minorista · `p5/` tablero · `p6/` ¿es precio? (referencias, buscador y ofertas)
- `data/` JSON generados · `scripts/procesar.py` genera los JSON desde los extractos CSV de Río Grande · `comun.js` utilidades comunes

Regenerar los datos:

```
python scripts/procesar.py <csv_minorista_rio_grande> <csv_mayorista_rio_grande>
```

Prototipos sin relación con los comercios mencionados.
