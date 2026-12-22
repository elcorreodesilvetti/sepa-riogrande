# Precios de Río Grande (TDF) — prototipos

Seis prototipos web con precios reales del **SEPA – Precios Claros** (Secretaría de Comercio, datos abiertos CC‑BY 4.0)
para Río Grande, Tierra del Fuego: Carrefour y La Anónima (minoristas), Diarco y Maxiconsumo (mayoristas).

**Datos en verificación**: precios oficiales informados por los comercios, todavía sin contrastar en góndola.

- Portada: https://elcorreodesilvetti.github.io/sepa-riogrande/
- `p1/` canasta del mes · `p2/` buscador (Góndola) · `p3/` semáforo personal · `p4/` mayorista vs minorista · `p5/` tablero · `p6/` ¿es precio? (referencias, buscador y ofertas)
- `p7/` cinco propuestas visuales de todas las secciones: `nucleo.js` hace los cálculos, `1/` a `5/` sólo dibujan; `img/` son las capturas de la galería

Los precios se actualizan solos (`.github/workflows/diario.yml`, 15:37 y 19:37 de Argentina): baja el SEPA, guarda el día en la rama
`historia`, genera los JSON de `data/`, los controla (`scripts/verificar.py`) y publica. Los JSON no se guardan en `main`.

Regenerar en la computadora, con la rama `historia` bajada en `hist/`:

```
python scripts/sepa.py armar hist csv
python scripts/procesar.py csv/min.csv csv/may.csv csv/fechas.json
python scripts/diferencias.py --sin-red
python scripts/sepa.py serie hist data/historia.json
```

Prototipos sin relación con los comercios mencionados.
