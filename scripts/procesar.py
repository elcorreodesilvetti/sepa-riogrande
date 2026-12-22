"""Procesa los extractos SEPA de Río Grande y genera los JSON de los prototipos.

Entrada (no se modifica): CSV de Río Grande ya extraídos (minorista y mayorista).
Salida: data/canasta.json, data/catalogo.json, data/resumen.json, data/ofertas.json

Uso: python scripts/procesar.py <csv_minorista> <csv_mayorista> [fechas.json]
(los tres los genera `python scripts/sepa.py armar`; fechas.json dice de qué día es cada comercio)
"""
import csv
import json
import math
import re
import statistics
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import tipos

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "data"

TIENDAS = {
    "car": {"nombre": "Carrefour", "tipo": "minorista", "id": "10"},
    "ano": {"nombre": "La Anónima", "tipo": "minorista", "id": "2"},
    "dia": {"nombre": "Diarco", "tipo": "mayorista", "id": "65"},
    "max": {"nombre": "Maxiconsumo", "tipo": "mayorista", "id": "63"},
}
ID2T = {v["id"]: k for k, v in TIENDAS.items()}

# ---------------------------------------------------------------------------
# Canasta familiar. base: kg | l | u (unidad) | m (metro).
# qty: cantidad orientativa por mes para una familia de 4 (SUPUESTO, editable en la página).
# pat: regex sobre la descripción minorista (mayúsculas, sin acentos).
# may: regex alternativa para descripciones mayoristas (abreviadas).
# ex: regex de exclusión. peso: True = sólo productos vendidos por peso (verdulería, carnicería).
# ---------------------------------------------------------------------------
CANASTA = [
    # Carnes
    dict(id="picada", nombre="Carne picada", grupo="Carnes", base="kg", qty=2,
         pat=r"^(CARNE PICADA|PICADA (ESPECIAL|COMUN))", ex=r"POLLO|CONGELAD|SOJA|VEGETAL"),
    dict(id="asado", nombre="Asado", grupo="Carnes", base="kg", qty=2,
         pat=r"^(ASADO|TIRA DE ASADO)", ex=r"CONGEL|ADEREZO|SABOR"),
    dict(id="nalga", nombre="Nalga / cuadrada / bola de lomo", grupo="Carnes", base="kg", qty=2,
         pat=r"^(NALGA|TAPA DE NALGA|CUADRADA|BOLA DE LOMO|PECETO|CARNE (P/ )?MILANESA)", ex=r"MILANESA DE|REBOZAD|SIN GLUTEN|CERDO|POLLO|PAVO"),
    dict(id="pollo", nombre="Pollo entero", grupo="Carnes", base="kg", qty=4,
         pat=r"^POLLO( A| ENTERO| FRESCO| X KG| CONGELADO| REFRIG|,| \()", ex=r"ALIMENTO|ARROZ|PATA|ALITA|MEDALL|BOCADI|NUGGET|HAMBUR|CALDO|SOPA|SABOR"),
    dict(id="pechuga", nombre="Pechuga / suprema", grupo="Carnes", base="kg", qty=1.5,
         pat=r"^(PECHUGA|SUPREMA)", ex=r"REBOZAD|RELLEN|MILANESA|BOCADI|NUGGET|FETEAD|PAVITA|PAVO"),
    # Lácteos y huevos
    dict(id="leche", nombre="Leche entera", grupo="Lácteos y huevos", base="l", qty=20,
         pat=r"^LECHE .*ENTERA|^LECHE ENTERA", may=r"^LECHE.*(ENT|SACHET)",
         ex=r"POLVO|NAN|ETAPA|CHOCOLAT|CAFE|SABOR|FRUTILLA|VAINILLA|CONDENS|BEBIBLE|200 ?CC|190 ?CC|NIDO|INFANT|DESLACT|ZERO"),
    dict(id="queso_cremoso", nombre="Queso cremoso", grupo="Lácteos y huevos", base="kg", qty=1,
         pat=r"^QUESO CREMOSO", may=r"^QUESO.*CREMOSO|^Q\.? ?CREMOSO", ex=r"PROCESADO|UNTABLE|RALLADO"),
    dict(id="manteca", nombre="Manteca", grupo="Lácteos y huevos", base="kg", qty=0.4,
         pat=r"^MANTECA", ex=r"MANI|CACAO|KARITE|CORPORAL|LABIAL"),
    dict(id="ddl", nombre="Dulce de leche", grupo="Lácteos y huevos", base="kg", qty=0.8,
         pat=r"^DULCE DE LECHE", may=r"^(DULCE DE LECHE|D\.? ?LECHE)", ex=r"ALFAJOR|GALLET|OBLEA|BOMBON|HELADO|CARAMEL"),
    dict(id="huevos", nombre="Huevos", grupo="Lácteos y huevos", base="u", qty=60,
         pat=r"^HUEVOS? (BLANCO|COLOR|DE CAMPO|FRESCO|GRANDE|MEDIANO|EXTRA|X|EN MAPLE|MAPLE|ORGANIC|CAMPO)|^MAPLE DE HUEVO", ex=r"PASCUA|CHOCOLATE|KINDER|SORPRESA|CODORNIZ|POLVO"),
    # Panificados
    dict(id="pan_lactal", nombre="Pan lactal", grupo="Panificados", base="kg", qty=2,
         pat=r"^PAN (LACTAL|BLANCO|DE MOLDE|MOLDE|DE MESA)", ex=r"SIN GLUTEN|SIN TACC|INTEGRAL|SALVADO|SEMILLA|HAMBU|PANCHO|DULCE|RALLADO|BRIOCHE|MASA MADRE|ARTESANO"),
    dict(id="pan_frances", nombre="Pan francés (panadería)", grupo="Panificados", base="kg", qty=6, peso=True,
         pat=r"^PAN (FRANCES|FELIPE|FLAUTA|MI[NÑ]ON|CASERO)", ex=r"RALLADO|CONGEL"),
    dict(id="galletitas_agua", nombre="Galletitas de agua", grupo="Panificados", base="kg", qty=1.5,
         pat=r"^GALLETITAS? (DE )?AGUA|^GALLETITAS? CRACKER|^CRACKERS?", may=r"^GAL(LETITAS?|L?\.)? .*(AGUA|CRACKER)", ex=r"SIN GLUTEN|SIN TACC|SALVADO|INTEGRAL|SEMILLA"),
    # Almacén
    dict(id="aceite_girasol", nombre="Aceite de girasol", grupo="Almacén", base="l", qty=3,
         pat=r"^ACEITE (DE )?GIRASOL", may=r"^ACEITE.*GIRASOL", ex=r"AEROSOL|SPRAY|ALTO OLEICO|ROCIO"),
    dict(id="aceite_mezcla", nombre="Aceite mezcla", grupo="Almacén", base="l", qty=0,
         pat=r"^ACEITE (DE )?MEZCLA", may=r"^ACEITE.*MEZCLA", ex=r"AEROSOL|SPRAY"),
    dict(id="aceite_oliva", nombre="Aceite de oliva", grupo="Almacén", base="l", qty=0.5,
         pat=r"^ACEITE (DE )?OLIVA", may=r"^ACEITE.*OLIVA", ex=r"AEROSOL|SPRAY|ATUN|SARDINA|CABALLA"),
    dict(id="yerba", nombre="Yerba mate", grupo="Almacén", base="kg", qty=3,
         pat=r"^YERBA", ex=r"SAQUITO|COCIDO|SACAYERBA|ENSOBRADA|MATE COCIDO|X ?(20|25|50|100) ?(SAQ|SOB)"),
    dict(id="azucar", nombre="Azúcar", grupo="Almacén", base="kg", qty=3,
         pat=r"^AZUCAR( |,)", ex=r"IMPALPABLE|MASCABO|NEGRA|RUBIA|ORGANIC|LIGHT|STEVIA|SOBRE|DIET|GLAS|INTEGRAL|MORENA|SIN AZUCAR|X ?\d+ ?(SOB|U)"),
    dict(id="harina", nombre="Harina de trigo 000/0000", grupo="Almacén", base="kg", qty=3,
         pat=r"^HARINA (DE TRIGO )?(000|0000|TRIGO)", may=r"^HARINA.*(000|0000)", ex=r"LEVADURA|LEUDANTE|INTEGRAL|PIZZA|SIN TACC|GARBANZO|ARROZ|MAIZ"),
    dict(id="fideos", nombre="Fideos secos", grupo="Almacén", base="kg", qty=4,
         pat=r"^(FIDEOS|TALLARINES|SPAGHETTI|SPAGUETTI|MOSTACHOL|TIRABUZON|MO[NÑ]ITOS|CODITOS)", may=r"^(FIDEOS?|FID\.)",
         ex=r"FRESCO|INSTANT|RAMEN|YAKISOBA|SOPA|SIN GLUTEN|SIN TACC|ARROZ|CAPELL|RAVIOL|SORRENT|NOQUI|LASA[NG]|LISTO|VASO|CUP|MAIZ|LEGUMBRE|BOX"),
    dict(id="arroz", nombre="Arroz", grupo="Almacén", base="kg", qty=2,
         pat=r"^ARROZ", may=r"^(ARROZ|ARR\.)",
         ex=r"CON LECHE|INFLADO|GALLET|DISCO|SNACK|PREPARAD|LISTO|RISOTTO|RIS\.|SABOR|PURE|HARINA|YAMANI|INTEGRAL|SALVAJE|CHOCO|BOLSITA|CUP|PAELLA|PRIMAVERA|KNORR|AL HONGO|AZAFRAN|PROTEINA|MARISCO|ARVEJA|POLLO|VEGETALES|CHAMPI"),
    dict(id="pure_tomate", nombre="Puré / triturado de tomate", grupo="Almacén", base="kg", qty=2,
         pat=r"^(PURE DE TOMATES?|TOMATES? TRITURADO|PULPA DE TOMATES?|PASSATA|TRITURADO DE TOMATES?)", may=r"^(PURE|PULPA|TRITURADO).*TOM|^TOMATE.*TRIT", ex=r"SALSA|PIZZA|CON "),
    dict(id="tomate_lata", nombre="Tomate perita en lata", grupo="Almacén", base="kg", qty=1.6,
         pat=r"^TOMATES? PERITA", may=r"^TOM(ATES?|\.)? .*PERITA", ex=r"SECO|CHERRY|X ?KG"),
    dict(id="polenta", nombre="Polenta / harina de maíz", grupo="Almacén", base="kg", qty=1,
         pat=r"^(POLENTA|HARINA DE MAIZ)", ex=r"PREPARAD|LISTA|SNACK|SIN TACC.*COCID"),
    dict(id="lentejas", nombre="Lentejas", grupo="Almacén", base="kg", qty=0.5,
         pat=r"^LENTEJAS?", ex=r"GUISO|LISTA|SNACK|HARINA|ROJAS PARTIDAS|CHOCOLATE|CONFITE|MANI|CHOC"),
    dict(id="sal", nombre="Sal fina", grupo="Almacén", base="kg", qty=0.5,
         pat=r"^SAL (FINA|ENTREFINA|COMUN|DE MESA)", ex=r"GRUESA|PARRILLA|LIGHT|BAJO|DIETETIC|DOSIF|SOBRE|SALERO|HIERBAS|MARINA|ROSADA|HIMAL"),
    dict(id="mermelada", nombre="Mermelada", grupo="Almacén", base="kg", qty=0.5,
         pat=r"^MERMELADA", ex=r"LIGHT|DIET|SIN AZUCAR|0%"),
    # Verdulería (sólo productos vendidos por peso)
    dict(id="papa", nombre="Papa", grupo="Verdulería", base="kg", qty=8, peso=True,
         pat=r"^PAPAS?( |,|$)", ex=r"CHIP|FRITA|PAY|NOEL|CONGEL|PREFRIT|NOQUI|PURE|BOCADI|CROQUET|PAN DE"),
    dict(id="cebolla", nombre="Cebolla", grupo="Verdulería", base="kg", qty=3, peso=True,
         pat=r"^CEBOLLAS?( |,|$)", ex=r"VERDEO|DESHIDRAT|POLVO|EN ESCABECHE|FRITA|CONGEL|AROS"),
    dict(id="tomate", nombre="Tomate fresco", grupo="Verdulería", base="kg", qty=3, peso=True,
         pat=r"^TOMATES?( |,|$)", ex=r"LATA|TRITUR|PURE|PERITA EN|SECO|SALSA|CHERRY|PULPA|ENTERO PELADO"),
    dict(id="zanahoria", nombre="Zanahoria", grupo="Verdulería", base="kg", qty=2, peso=True,
         pat=r"^ZANAHORIAS?( |,|$)", ex=r"RALLAD|LATA|CONGEL|BABY"),
    dict(id="manzana", nombre="Manzana", grupo="Verdulería", base="kg", qty=3, peso=True,
         pat=r"^MANZANAS?( |,|$)", ex=r"JUGO|PURE|SIDRA|DESHIDRAT|CHIPS|COMPOTA|PASTA|DULCE|BEBIDA"),
    dict(id="banana", nombre="Banana", grupo="Verdulería", base="kg", qty=3, peso=True,
         pat=r"^BANANAS?( |,|$)", ex=r"CHIPS|DESHIDRAT|LICUADO|YOGUR|DULCE|SPLIT"),
    dict(id="naranja", nombre="Naranja", grupo="Verdulería", base="kg", qty=3, peso=True,
         pat=r"^NARANJAS?( |,|$)", ex=r"JUGO|BEBIDA|MERMELADA|GASEOSA|POLVO|SABOR|AGUA"),
    # Bebidas
    dict(id="agua", nombre="Agua sin gas", grupo="Bebidas", base="l", qty=20,
         pat=r"^AGUA (MINERAL|S/ ?GAS|SIN GAS|DE MESA|NATURAL|PURIFICADA)", may=r"^AGUA.*(S/G|SIN GAS|MINERAL)",
         ex=r"CON GAS|C/ ?GAS|SABORIZADA|SABOR|SAB\.|TONICA|SODA|OXIGEN|COLONIA|MICELAR|OXIGENADA|DESTILADA|PERFUM|ROSAS|BENDITA"),
    dict(id="gaseosa_cola", nombre="Gaseosa cola", grupo="Bebidas", base="l", qty=8,
         pat=r"^GASEOSA.*COLA|^COCA[ -]COLA|^GASEOSA.*PEPSI|^PEPSI", may=r"^(GAS(EOSA|\.)? .*COLA|COCA|PEPSI)", ex=r"LATA|354|310|220|237|ZERO|LIGHT|SIN AZUCAR|BLACK|CHERRY|VAINILLA|LIMON"),
    # Limpieza
    dict(id="jabon_liq_ropa", nombre="Jabón líquido para ropa", grupo="Limpieza", base="l", qty=3,
         pat=r"^JABON LIQ(UIDO)?\.?.*(ROPA|MATIC|LAVARROPA|BAJA ESP|ALTA ESP|ARIEL|SKIP|\bALA\b|\bACE\b|ZORRO|LIMZUL|DREAMS|ROPA|GRANBY|ACE |ENERGIA|LAVADO|CONCENTRADO)|^DETERGENTE (LIQUIDO )?(P/|PARA )?ROPA|^LAVADO LIQ",
         may=r"^(JAB(ON)?\.? ?LIQ|JAB\. ?L\.).*(ROPA|ARIEL|SKIP|ALA|ACE|ZORRO|MATIC|DILUIBLE|LIMZUL|DREAMS|ESP)",
         ex=r"DILUIR|DILUIBLE|DILUIBL|TOCADOR|CORP|MANOS|GLICERINA|BABY|DOVE|LUX|PALMOLIVE|ANTIBAC|ESPADOL|INTIMO|FACIAL|PROTEX|REXONA|NIVEA|PLUSBELLE|CAMELIA|DURAZNO|FRUTILLA|AVENA|SUAVIZ|VAJILLA|PISO"),
    dict(id="jabon_polvo", nombre="Jabón en polvo", grupo="Limpieza", base="kg", qty=0,
         pat=r"^JABON (EN )?POLVO", may=r"^JAB(ON)?\.? ?(EN )?POLVO|^JAB\. ?P\.", ex=r"VAJILLA"),
    dict(id="lavandina", nombre="Lavandina", grupo="Limpieza", base="l", qty=4,
         pat=r"^LAVANDINA|^AGUA LAVANDINA", may=r"^(LAVANDINA|LAVAND\.|AGUA LAV)", ex=r"GEL|ROPA COLOR|PASTILLA|EN POLVO|ADITIVADA"),
    dict(id="detergente", nombre="Detergente lavavajillas", grupo="Limpieza", base="l", qty=1.5,
         pat=r"^DETERGENTE", may=r"^(DETERG(ENTE)?|DET\.)", ex=r"ROPA|MAQUINA|PASTILLA|LAVAVAJILLAS AUTO|POLVO|CAPSULA|TABLETA"),
    dict(id="suavizante", nombre="Suavizante para ropa", grupo="Limpieza", base="l", qty=1.5,
         pat=r"^SUAVIZANTE", may=r"^SUAV(IZANTE|\.)", ex=r"CABELLO|CREMA|ENJUAGUE|PERFUME"),
    dict(id="papel_hig", nombre="Papel higiénico", grupo="Limpieza", base="m", qty=480,
         pat=r"^PAPEL HIG", may=r"^(PAPEL HIG|PAP\.? ?HIG|P\.? ?HIG)", ex=r"PORTA|PALITO|HUMEDO|SOPORTE"),
    # Higiene
    dict(id="pasta_dental", nombre="Pasta dental", grupo="Higiene", base="kg", qty=0.36,
         pat=r"^(CREMA|PASTA|GEL) DENTAL", may=r"^(CREMA|PASTA|CR\.|GEL) ?DENT", ex=r"CEPILLO|KIT|INFANTIL.*CEPILLO|BLANQUEADOR.*KIT"),
    dict(id="jabon_tocador", nombre="Jabón de tocador", grupo="Higiene", base="kg", qty=0.5,
         pat=r"^JABON (DE )?TOCADOR|^JABON (EN )?BARRA|^JABON (HUMECTANTE|NEUTRO|GLICERINA|CREMOSO)", may=r"^JAB(ON)?\.? ?(TOC|TOCADOR)",
         ex=r"LIQ|ROPA|PAN BLANCO|LAVAR|BLANQUEADOR|INTIMO|FACIAL|BEBE"),
    dict(id="shampoo", nombre="Shampoo", grupo="Higiene", base="l", qty=0.8,
         pat=r"^SHAMPOO", may=r"^(SHAMPOO|SH\.|SHAMP\.)", ex=r"SECO|MASCOTA|PERRO|GATO|ALFOMBRA|AUTO|ANTIPIOJO|PIOJO|SOBRE|DOYPACK X ?10"),
    dict(id="panales", nombre="Pañales", grupo="Higiene", base="u", qty=0,
         pat=r"^PA[NÑ]AL(ES)?", may=r"^PA[NÑ]AL", ex=r"ADULTO|MASCOTA|PERRO|TOALLA|CAMBIADOR|BOLSA|CREMA|TELA|HUMEDO"),
]

# Rangos plausibles de precio por kg/l/u/m (pesos argentinos, 12/2026). Fuera de esto = error de carga casi seguro.
UNIDAD_BASE = {"kg": 1000.0, "l": 1000.0, "u": 1.0, "m": 1.0}


def sin_acentos(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).upper()


def num(x):
    try:
        v = float(str(x).replace(",", "."))
        return v
    except (TypeError, ValueError):
        return None


UNIDAD_TXT = {
    "G": ("g", 1), "GR": ("g", 1), "GRS": ("g", 1), "GRM": ("g", 1), "GRAMOS": ("g", 1), "GR1": ("g", 1),
    "KG": ("g", 1000), "K": ("g", 1000), "KGS": ("g", 1000), "KGR": ("g", 1000), "KGM": ("g", 1000), "KILO": ("g", 1000),
    "ML": ("ml", 1), "CC": ("ml", 1), "CM3": ("ml", 1), "ML1": ("ml", 1), "MIL": ("ml", 1),
    "L": ("ml", 1000), "LT": ("ml", 1000), "LTS": ("ml", 1000), "LTR": ("ml", 1000), "LITRO": ("ml", 1000), "LITROS": ("ml", 1000),
    "U": ("u", 1), "UN": ("u", 1), "UNI": ("u", 1), "UNID": ("u", 1), "UNIDADES": ("u", 1), "CU": ("u", 1),
}


def cont_desde_texto(desc: str, multipack=True):
    """Busca la última cantidad con unidad en la descripción. Devuelve (valor, 'g'|'ml'|'u') o None."""
    d = sin_acentos(desc)
    hallados = re.findall(r"(\d+(?:[.,]\d+)?)\s*(KGS?|KGR|KGM|KILO|GRS?|GRM|GRAMOS|G|MLS?|CC|CM3|LTS?|LTR|LITROS?|L|UNID|UNIDADES|UNI|UN|U|K)\b", d)
    if not hallados:
        return None
    v, u = hallados[-1]
    v = num(v)
    u = u.rstrip("S") if u not in ("GRS", "LTS", "KGS", "UNIDADES") else u
    if u in ("MLS",):
        u = "ML"
    base, mult = UNIDAD_TXT.get(u, UNIDAD_TXT.get(u + "S", (None, None)))
    if base is None or not v:
        return None
    # multipack: "3 X 120 G", "5 X 99.8 G", "108 UN 20 G"
    unid = r"(?:KGS?|KGR|KGM|KILO|GRS?|GRM|GRAMOS|G|MLS?|CC|CM3|LTS?|LTR|LITROS?|L)\b"
    mp = re.search(r"\b(\d{1,3})\s*(?:X|UN|U|UNID)\s*(\d+(?:[.,]\d+)?)\s*" + unid, d)
    if multipack and mp and base != "u":
        n = int(mp.group(1))
        if 1 < n <= 200 and num(mp.group(2)) == v:
            return n * v * mult, base
    return v * mult, base


def es_por_kilo(desc: str) -> bool:
    d = sin_acentos(desc)
    return bool(re.search(r"\bX\s*(KG|KILO)\.?(\s|$)|\bPOR KILO\b|\(X KG\)", d)) and not re.search(r"\d\s*(KG|KILO)", d)


def papel_metros(desc: str):
    d = sin_acentos(desc)
    m = re.search(r"(\d+)\s*X\s*(\d+(?:[.,]\d+)?)\s*(M|MT|MTS|MTRS|METROS)\b", d)
    if m:
        return float(m.group(1)) * num(m.group(2))
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(M|MT|MTS|MTRS|METROS)\b", d)
    r = re.search(r"(\d+)\s*(ROLLOS?|U|UN|UNI)\b", d)
    if m and r:
        return float(r.group(1)) * num(m.group(1))
    return None


def cuenta_unidades(desc: str):
    d = sin_acentos(desc)
    m = re.search(r"(?:X|MAPLE)\s*(\d+)\s*(U|UN|UNI|UNID|UNIDADES|CU)?\b", d)
    if m:
        return float(m.group(1))
    m = re.search(r"(\d+)\s*(U|UN|UNI|UNID|UNIDADES|CU)\b", d)
    if m:
        return float(m.group(1))
    if "DOCENA" in d or "DOC." in d:
        return 12.0
    return None


def contenido_minorista(row):
    """Contenido neto, corrigiendo con la descripción cuando la carga estructurada es absurda."""
    cont, peso = _contenido_minorista(row)
    desc = row["productos_descripcion"]
    if es_por_kilo(desc):
        return (1000.0, "g"), True
    ct = cont_desde_texto(desc)
    if cont and ct and ct[1] == cont[1] and cont[0] > 0:
        r = ct[0] / cont[0]
        if r >= 50 or r <= 0.02:  # error de unidad (g vs kg, ml vs l)
            return ct, peso
    if cont is None and ct:
        return ct, peso
    return cont, peso


def _contenido_minorista(row):
    """Contenido neto (valor, base 'g'|'ml'|'u') y si se vende por peso."""
    up = row["productos_unidad_medida_presentacion"].strip().upper()
    cp = num(row["productos_cantidad_presentacion"])
    ur = row["productos_unidad_medida_referencia"].strip().upper()
    cr = num(row["productos_cantidad_referencia"])
    if up in ("KGM", "KGR", "KG") and (cp or 1) == 1 and row["id_comercio"] == "10":
        return (1000.0, "g"), True
    if up == "UNI":
        if ur in UNIDAD_TXT and cr:
            base, mult = UNIDAD_TXT[ur]
            if base == "u" and cr == 1:
                return None, False
            return (cr * mult, base), False
        return None, False
    if up in UNIDAD_TXT and cp:
        base, mult = UNIDAD_TXT[up]
        por_peso = up in ("KGR", "KGM") and cp == 1
        return (cp * mult, base), por_peso
    return None, False


def nombre_lindo(desc: str) -> str:
    s = desc.strip().replace("  ", " ")
    s = s.title()
    s = re.sub(r"\b(\d+(?:[.,]\d+)?)\s*(Gr|Grs|Grm|G)\b", r"\1 g", s)
    s = re.sub(r"\b(\d+(?:[.,]\d+)?)\s*(Kgr|Kg|Kgs)\b", r"\1 kg", s)
    s = re.sub(r"\b(\d+(?:[.,]\d+)?)\s*(Cm3|Cc|Ml)\b", r"\1 ml", s)
    s = re.sub(r"\b(\d+(?:[.,]\d+)?)\s*(Lt|Lts|Ltr|L)\b", r"\1 L", s)
    s = re.sub(r"\b(\d+)\s*Cu\b", r"\1 u", s)
    s = s.replace(" X ", " x ").replace(", ., ", ", ")
    return s


def clasificar(desc_norm: str, mayorista=False):
    for c in CANASTA:
        pats = [c["pat"]] + ([c["may"]] if mayorista and c.get("may") else [])
        if any(re.search(p, desc_norm) for p in pats):
            if c.get("ex") and re.search(c["ex"], desc_norm):
                continue
            return c["id"]
    return None


def base_cat(cat_id):
    return next(c["base"] for c in CANASTA if c["id"] == cat_id)


def a_base(cont, base_c, desc):
    """Convierte contenido (valor, g|ml|u) a la unidad de la categoría. Devuelve cantidad en kg|l|u|m."""
    if base_c == "m":
        return papel_metros(desc)
    if base_c == "u":
        n = cuenta_unidades(desc)
        if cont and cont[1] == "u" and cont[0] > 1:
            return cont[0]
        return n
    if not cont:
        return None
    v, b = cont
    if base_c == "kg" and b == "g":
        return v / 1000
    if base_c == "l" and b == "ml":
        return v / 1000
    if base_c == "l" and b == "g":  # algunos líquidos se informan en gramos: se acepta 1 g ≈ 1 ml
        return v / 1000
    if base_c == "kg" and b == "ml":
        return v / 1000
    return None


def condicion(ley):
    """(tipo, desde, hasta) de la leyenda: '2u' llevando 2, 'todos' cualquier medio de pago, 'sd' condición no informada."""
    ley = ley or ""
    fechas = ["-".join(reversed(f.split("/"))) for f in re.findall(r"\d{2}/\d{2}/\d{4}", ley)]
    tipo = "2u" if re.search(r"llevando 2", ley, re.I) else "todos" if "cualquier medio de pago" in ley.lower() else "sd"
    return tipo, (fechas[0] if fechas else None), (fechas[1] if len(fechas) > 1 else None)


def main(csv_min, csv_may, fechas_json=None):
    # ---------------- minorista ----------------
    prod = {}  # ean -> info
    with open(csv_min, encoding="utf-8") as f:
        filas_min = list(csv.DictReader(f))
    with open(csv_may, encoding="utf-8", errors="replace") as f:
        filas_may = list(csv.DictReader(f))

    stats = defaultdict(int)
    stats["filas_minorista"] = len(filas_min)
    stats["filas_mayorista"] = len(filas_may)

    # precios por (ean, tienda): lista de sucursales
    precios = defaultdict(lambda: defaultdict(list))
    for r in filas_min:
        t = ID2T.get(r["id_comercio"])
        if not t:
            continue
        ean = r["id_producto"].strip()
        p = num(r["productos_precio_lista"])
        if not p or p <= 0:
            stats["descartado_precio_cero"] += 1
            continue
        cont, por_peso = contenido_minorista(r)
        info = prod.setdefault(ean, {"ean": ean, "desc": r["productos_descripcion"].strip(),
                                     "marca": r["productos_marca"].strip(), "cont": cont, "peso": por_peso,
                                     "es_ean": r["productos_ean"] == "1"})
        if info["cont"] is None and cont:
            info["cont"] = cont
        promo = num(r["productos_precio_unitario_promo1"])
        precios[ean][t].append({"p": p, "promo": promo if promo and 0 < promo < p else None,
                                "ley": r["productos_leyenda_promo1"].strip() or None,
                                "suc": r["id_sucursal"]})

    # ---------------- mayorista ----------------
    for r in filas_may:
        t = ID2T.get(r["id_comercio"])
        if not t:
            continue
        ean = r["id_producto"].strip()
        pu = num(r["precio_unitario_bulto_por_unidad_venta_con_iva"])
        pu_sin = num(r["precio_unitario_bulto_por_unidad_venta_sin_iva"])
        bulto = num(r["unidad_venta"]) or 1
        pb = num(r["precio_bulto_con_iva"])
        if not pu or pu <= 0:
            stats["descartado_precio_cero"] += 1
            continue
        if ean not in prod:
            prod[ean] = {"ean": ean, "desc": r["productos_descripcion"].strip(), "marca": r["productos_marca"].strip(),
                         "cont": cont_desde_texto(r["productos_descripcion"]), "peso": False,
                         "es_ean": r["productos_ean"] == "1", "solo_may": True}
        elif prod[ean]["cont"] is None:
            prod[ean]["cont"] = cont_desde_texto(r["productos_descripcion"])
        precios[ean][t].append({"p": pu, "p_sin_iva": pu_sin, "bulto": int(bulto), "pb": pb, "suc": r["id_sucursal"]})

    # ---------------- clasificación ----------------
    for ean, info in prod.items():
        d = sin_acentos(info["desc"])
        info["cat"] = clasificar(d, mayorista=info.get("solo_may", False))
        if info["cat"]:
            c = next(c for c in CANASTA if c["id"] == info["cat"])
            if c.get("peso") and not info["peso"]:
                info["cat"] = None  # verdulería envasada / procesada: fuera
        # control: contenido de la descripción vs. contenido estructurado (Carrefour)
        if info["cont"] and not info.get("solo_may"):
            ct = cont_desde_texto(info["desc"])
            ct1 = cont_desde_texto(info["desc"], multipack=False)
            if ct and ct[1] == info["cont"][1] and info["cont"][0] > 0 and not info["peso"]:
                ok = any(0.77 <= x[0] / info["cont"][0] <= 1.3 for x in (ct, ct1) if x)
                if not ok:
                    info.setdefault("flags", []).append("contenido_inconsistente")

    # ---------------- armar productos de la canasta ----------------
    canasta_out = []
    total_flag = defaultdict(int)
    for c in CANASTA:
        items = []
        for ean, info in prod.items():
            if info["cat"] != c["id"]:
                continue
            q = 1.0 if info["peso"] else a_base(info["cont"], c["base"], info["desc"])
            ofertas = {}
            for t, lst in precios[ean].items():
                ps = [x["p"] for x in lst]
                o = {"p": round(min(ps), 2)}
                if max(ps) - min(ps) > 0.5:
                    o["pmax"] = round(max(ps), 2)
                o["nsuc"] = len(lst)
                x0 = min(lst, key=lambda x: (x["p"], x.get("promo") or 9e12))
                if TIENDAS[t]["tipo"] == "minorista":
                    promos = [x for x in lst if x.get("promo")]
                    if promos:
                        xp = min(promos, key=lambda x: x["promo"])
                        o["promo"] = round(xp["promo"], 2)
                        o["ley"] = xp["ley"]
                else:
                    o["bulto"] = x0["bulto"]
                    o["pb"] = round(x0["pb"], 2) if x0.get("pb") else round(x0["p"] * x0["bulto"], 2)
                    if t == "dia":
                        o["p_sin_iva"] = round(x0["p_sin_iva"], 2) if x0.get("p_sin_iva") else None
                if q and q > 0:
                    o["pp"] = round(o["p"] / q, 2)
                    if o.get("promo"):
                        o["ppp"] = round(o["promo"] / q, 2)
                ofertas[t] = o
            if not ofertas:
                continue
            items.append({"ean": ean, "n": nombre_lindo(info["desc"]), "m": info["marca"].title(),
                          "q": round(q, 4) if q else None, "o": ofertas, "f": list(info.get("flags", []))})

        # filtro de errores: atípicos respecto de la mediana de la categoría
        pps = sorted(o["pp"] for it in items for o in it["o"].values() if o.get("pp"))
        med = statistics.median(pps) if pps else None
        # límites robustos (Tukey en escala logarítmica): sólo marca lo realmente fuera de escala,
        # típicamente pack informado con el código de la unidad o unidad mal cargada (x1000).
        if len(pps) >= 6:
            q1, _, q3 = statistics.quantiles(pps, n=4)
            k = max(6.0, math.exp(3 * math.log(q3 / q1)))
            lim_bajo, lim_alto = q1 / k, q3 * k
        elif med:
            lim_bajo, lim_alto = med / 4, med * 4
        else:
            lim_bajo, lim_alto = 0, 9e18
        for it in items:
            if it["q"] is None:
                it["f"].append("sin_contenido")
            for t, o in it["o"].items():
                if o.get("pp") and (o["pp"] > lim_alto or o["pp"] < lim_bajo):
                    o["err"] = "atipico"
            # mismo EAN con precios muy distintos entre comercios: casi siempre pack vs unidad
            vals = [(t, o["p"]) for t, o in it["o"].items()]
            if len(vals) >= 2:
                lo = min(v for _, v in vals)
                hi = max(v for _, v in vals)
                if hi / lo > 2.2:
                    # marcar el más alejado de la mediana de la categoría
                    peor = max(it["o"].items(), key=lambda kv: abs((kv[1].get("pp") or med or 1) - (med or 0)))
                    peor[1]["err"] = peor[1].get("err") or "dif_entre_comercios"
            if "contenido_inconsistente" in it["f"]:
                for o in it["o"].values():
                    o["err"] = o.get("err") or "contenido_inconsistente"
            for o in it["o"].values():
                if o.get("err"):
                    total_flag[o["err"]] += 1
        # resumen por categoría
        res = {"mediana_pp": round(med, 2) if med else None, "n": len(items), "tiendas": {}}
        for t in TIENDAS:
            vals = [(o["pp"], it) for it in items for tt, o in it["o"].items()
                    if tt == t and o.get("pp") and not o.get("err")]
            if vals:
                pp, it = min(vals, key=lambda v: v[0])
                res["tiendas"][t] = {"min_pp": pp, "ean": it["ean"], "nombre": it["n"], "n": len(vals),
                                     "med_pp": round(statistics.median([v[0] for v in vals]), 2)}
        items.sort(key=lambda it: min([o.get("pp") or 9e12 for o in it["o"].values()]))
        canasta_out.append({"id": c["id"], "nombre": c["nombre"], "grupo": c["grupo"], "base": c["base"],
                            "qty": c["qty"], "resumen": res, "productos": items})

    # ---------------- comparación de comercios (mismo EAN) ----------------
    def comparar(t1, t2):
        difs = []
        for ean, d in precios.items():
            if t1 in d and t2 in d:
                a = min(x["p"] for x in d[t1])
                b = min(x["p"] for x in d[t2])
                r = b / a
                if 0.4 < r < 2.5:
                    difs.append(r - 1)
        if not difs:
            return None
        difs.sort()
        return {"n": len(difs), "mediana": round(statistics.median(difs) * 100, 1),
                "t2_mas_barato": round(100 * sum(1 for x in difs if x < 0) / len(difs), 1)}

    comparaciones = {}
    for a, b in [("car", "ano"), ("ano", "max"), ("car", "max"), ("ano", "dia"), ("car", "dia"), ("max", "dia")]:
        comparaciones[f"{a}_{b}"] = comparar(a, b)

    # ---------------- catálogo completo (buscador) ----------------
    cat_items = []
    for ean, info in prod.items():
        d = precios.get(ean)
        if not d:
            continue
        fila = {"e": ean, "n": nombre_lindo(info["desc"]), "m": info["marca"].title()}
        if info["cat"]:
            fila["c"] = info["cat"]
        tipo = tipos.tipo_de(sin_acentos(fila["n"]).strip())
        if tipo:
            fila["g"] = tipo[1]  # familia y tipo: "leche-5"; los nombres van en catalogo.json → tipos
        for t in TIENDAS:
            if t in d:
                lst = d[t]
                x0 = min(lst, key=lambda x: (x["p"], x.get("promo") or 9e12))
                v = [round(x0["p"], 2)]
                if x0.get("promo"):
                    v.append(round(x0["promo"], 2))
                elif x0.get("bulto"):
                    v.append(None)
                if x0.get("bulto"):
                    v.append(x0["bulto"])
                fila[t] = v
        if info["cont"]:
            fila["q"] = [round(info["cont"][0], 3), info["cont"][1]]
        cat_items.append(fila)
    # sospechosos en el catálogo: mismo EAN con diferencia > 2,5x entre comercios
    sospechosos = 0
    for fila in cat_items:
        ps = [fila[t][0] for t in TIENDAS if t in fila]
        if len(ps) >= 2 and max(ps) / min(ps) > 2.5:
            fila["x"] = 1
            sospechosos += 1

    # ---------------- promociones vigentes ----------------
    promos = []
    ofertas_cat = defaultdict(dict)  # ean -> tienda -> [precio, condición, desde, hasta, sucursales con oferta, sucursales con el producto]
    for ean, d in precios.items():
        for t in ("car", "ano"):
            if t in d:
                xs = [x for x in d[t] if x.get("promo")]
                if xs:
                    x = min(xs, key=lambda x: x["promo"])
                    tipo, desde, hasta = condicion(x["ley"])
                    ofertas_cat[ean][t] = [round(x["promo"], 2), tipo, desde, hasta, len(xs), len(d[t])]
                    promos.append({"e": ean, "cond": tipo, "t": t, "n": nombre_lindo(prod[ean]["desc"]), "p": x["p"], "promo": x["promo"],
                                   "ley": x["ley"], "desc": round(100 * (1 - x["promo"] / x["p"]), 1),
                                   "c": prod[ean]["cat"]})
    promos.sort(key=lambda x: -x["desc"])

    info_f = json.loads(Path(fechas_json).read_text(encoding="utf-8")) if fechas_json else {}
    fechas = info_f.get("comercios", {"car": "2026-12-20", "ano": "2026-12-20", "dia": "2026-12-18", "max": "2026-12-18"})
    # si los comercios de un tipo tienen días distintos se informa el más viejo; el detalle va en "fechas"
    f_min, f_may = min(fechas["car"], fechas["ano"]), min(fechas["dia"], fechas["max"])
    dmy = lambda f: "/".join(reversed(f.split("-")))
    meta = {
        "ciudad": "Río Grande, Tierra del Fuego",
        "fecha_minorista": f_min,
        "fecha_mayorista": f_may,
        "fechas": fechas,
        "dias_historia": info_f.get("dias_historia", 1),
        "fuente": "SEPA — Precios Claros (Secretaría de Comercio). Datos abiertos CC-BY 4.0. datos.produccion.gob.ar",
        "estado": "EN VERIFICACIÓN: precios oficiales SEPA aún no contrastados en góndola.",
        "tiendas": TIENDAS,
        "notas": [
            "Diarco informa precios con IVA 21% en Río Grande (Maxiconsumo, sin IVA por el régimen fueguino). Qué precio cobra realmente Diarco está A CONFIRMAR.",
            "Los mayoristas informan el precio por unidad comprando el bulto cerrado. Si el bulto es mayor a 1, hay que llevar el bulto entero.",
            f"Minorista del {dmy(f_min)}; mayorista del {dmy(f_may)}.",
            "Cantidades mensuales de la canasta: orientativas para una familia de 4 (supuesto), editables.",
        ],
    }
    resumen = {"meta": meta, "stats": dict(stats), "errores": dict(total_flag), "comparaciones": comparaciones,
               "n_productos": len(cat_items), "n_sospechosos_catalogo": sospechosos, "promos": [x for x in promos if x["c"]] + [x for x in promos if not x["c"]][:300],
               "n_promos": len(promos), "n_promos_productos": len(ofertas_cat)}

    SALIDA.mkdir(exist_ok=True)
    (SALIDA / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    (SALIDA / "canasta.json").write_text(json.dumps({"meta": meta, "categorias": canasta_out}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (SALIDA / "catalogo.json").write_text(json.dumps({"meta": meta, "tipos": tipos.tabla(), "items": cat_items}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (SALIDA / "ofertas.json").write_text(json.dumps({"meta": meta, "items": ofertas_cat}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (SALIDA / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")

    # reporte en consola
    print("productos catálogo:", len(cat_items), "sospechosos:", sospechosos, "promos:", len(promos))
    print("errores marcados en canasta:", dict(total_flag))
    print("comparaciones:", json.dumps(comparaciones, ensure_ascii=False))
    for c in canasta_out:
        r = c["resumen"]
        ts = " | ".join(f"{TIENDAS[t]['nombre'][:4]} {v['min_pp']:.0f} ({v['n']})" for t, v in r["tiendas"].items())
        print(f"{c['nombre'][:28]:28} n={r['n']:3} med={r['mediana_pp']} | {ts}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
