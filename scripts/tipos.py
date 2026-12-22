"""Tipo de producto deducido del nombre (SEPA no informa categoría).

Cada familia: id, nombre, rubro, regex del comienzo del nombre (mayúsculas, sin acentos) y sus tipos.
Los tipos se prueban en orden: gana el primero que coincide. Un patrón vacío junta "el resto".
`no`: si aparece en el nombre, el producto no es de esa familia (leche micelar no es leche).
Para corregir un error alcanza con tocar esta tabla.
"""
import re

F = []


def fam(id, nombre, rubro, ini, *tipos, no=None):
    F.append({"id": id, "nombre": nombre, "rubro": rubro, "ini": re.compile(r"(?:" + ini + r")(?![A-Z])"),
              "no": re.compile(no) if no else None,
              "tipos": [(f"{id}-{k}", n, re.compile(p) if p else None) for k, (n, p) in enumerate(tipos)]})


RESTO = None  # el tipo que junta todo lo demás de la familia

# ---- lácteos
fam("leche", "Leche", "Lácteos", r"LECHE",
    ("Infantil", r"ETAPA|\bET ?\d?\b|INFANTIL|\bINF\b|BABY|NIDINA|\bNAN\b|SANCOR BEBE|BEBE|VITAL|NUTRILON|FORTIGROW|CRECIMIENTO|\bNIDO\b"),
    ("Chocolatada", r"CHOCOLAT|CHOCO|CINDOR|CACAO"), ("Condensada", r"CONDENSADA"),
    ("Vegetal", r"ALMENDRA|VEGETAL|\bCOCO\b|SOJA|AVENA|\bSILK\b|NOTMILK"), ("Fermentada", r"FERMENTADA|ACTIMEL|CULTIVADA|KEFIR"),
    ("En polvo", r"POLVO|\bPVO\b|SVELTY|\b(200|250|350|370|400|500|700|750|800) G\b"),
    ("Líquida descremada", r"DESC|LIVIANA|PARC|\b[012]\s?%|LIGHT|0%|\b[12] (UAT|ULTRA|PET|EDGE)"), ("Líquida entera", RESTO),
    no=r"MICELAR|TONICO|LIMPIEZA|DESMAQ|CORPORAL|FACIAL|MASAJE|NIVEA|HIDRATANTE|PROTECTOR|SOLAR|CAPILAR")
fam("yogur", "Yogur", "Lácteos", r"YOG(UR|\.)?", ("Bebible", r"BEBIBLE|BEB\b|SACHET|BOTELLA|\b1 (L|KG)\b"), ("Griego o firme", r"GRIEGO|FIRME"),
    ("Con cereal o fruta", r"CEREAL|COPOS|FRUTAS?\b|GRANOLA|CROCANTE|COLCHON"), ("Cremoso y otros", RESTO))
fam("queso", "Queso", "Lácteos", r"QUESO", ("Crema y untable", r"CREMA\b|UNTAB|FINLANDIA|CASANCREM|MENDICRIM|PHILADELPHIA"),
    ("Rallado y hebras", r"RALL|HEBRA"), ("Muzzarella", r"MUZ|MOZ"), ("Cremoso y port salut", r"CREMOSO|SALUT|CUARTIROLO"),
    ("En fetas y barra", r"BARRA\b|FETA|TYBO|DANBO|TOSTADO|SANDWICH"),
    ("Duro", r"REGGIAN|SARDO|PARMES|ROMANO|PROVOLONE|GRANA"), ("Fundido", r"FUNDIDO"),
    ("Semiduro", r"PATEGRAS|GOUDA|FONTINA|GRUYERE|HOLANDA|EDAM|MAR DEL PLATA|CHEDDAR|PEPATO|CHUBUT"), ("Otros quesos", RESTO), no=r"PALITO|RALLADOR")
fam("crema_leche", "Crema de leche", "Lácteos", r"CREMA (DE )?LECHE|CREMA (UAT|UHT|DOBLE|MILKAUT|TREGAR|LA SERENISIMA|PARA BATIR|LIVIANA|ENTERA|P/BATIR)", ("Crema de leche", RESTO), no=r"HELAD|CORPORAL|FACIAL|MANOS|DENTAL")
fam("manteca", "Manteca y margarina", "Lácteos", r"MANTECA|MARGARINA", ("Margarina", r"^MARGARINA"), ("Manteca", RESTO), no=r"CACAO|KARITE|LABIAL|CORPORAL|\bMANI\b")
fam("ddl", "Dulce de leche", "Lácteos", r"DULCE DE LECHE|D\.? ?LECHE", ("Repostero", r"REPOST"), ("Clásico", RESTO))
fam("postre", "Postres y flanes", "Lácteos", r"POSTRE|FLAN|PUDDING|GELATINA|MOUSSE", ("En polvo para preparar", r"POLVO|PVO|PREP|ROYAL|EXQUISITA|\b[3-9]\d G\b"), ("Listos", RESTO), no=r"PLATO|COMPOTERA|MOLDE")
fam("huevo", "Huevos", "Lácteos", r"HUEVOS?", ("De chocolate", r"CHOCO|KINDER|PASCUA|SORPRESA"), ("De gallina", RESTO), no=r"JUGUETE|MASA")

# ---- bebidas
fam("vino", "Vino", "Bebidas", r"VINO", ("Rosado", r"ROSAD|\bROSE\b"), ("Dulce", r"DULCE|TARDIO|TARDIA|MOSCATO"),
    ("Blanco", r"BLANCO|\bBCO\b|CHARD|SAUVIGNON BLANC|SAUV\.? ?BL|TORRONTES|CHENIN|SEMILLON|VIOGNIER|RIESLING|PINOT GRI"),
    ("Malbec", r"^(?!.*(\bCAB|SYRAH|MERLOT|BLEND|BONARDA)).*MALBEC"), ("Cabernet", r"^(?!.*(MALB|SYRAH|MERLOT|BLEND)).*\bCAB(ERNET|\.)?\b(?!.*(MALB|SYRAH|MERLOT))"),
    ("Tinto: otros y cortes", RESTO), no=r"VASO|\bCOPAS?\b")
fam("cerveza", "Cerveza", "Bebidas", r"CERVEZA|CERV\.?", ("Sin alcohol", r"SIN ALCOHOL|S/ ?ALC|\b0[.,]0|ALCOHOL FREE"), ("Negra y roja", r"NEGRA|STOUT|ROJA|AMBER|\bRED\b|PORTER|BOCK"),
    ("IPA", r"\bIPA\b|APA\b"), ("Rubia y blanca", RESTO), no=r"VASO|JARRO|CHOPP")
fam("espumante", "Espumante y sidra", "Bebidas", r"ESPUMANTE|ANANA FIZZ|CHAMP(AGNE|A[NÑ]A)|SIDRA|FRIZZANTE", ("Sidra", r"^SIDRA"), ("Dulce y rosado", r"DULCE|DEMI|ROSE|ROSADO|DELICE|PINK|SWEET|FIZZ|FRESITA"), ("Brut y seco", RESTO), no=r"VASO|\bCOPAS?\b")
fam("aperitivo", "Aperitivos y licores", "Bebidas", r"APERITIVO|APERIT\.?|FERNET|LICOR|VERMOUTH|VERMUT|AMARGO|CAMPARI|GANCIA", ("Fernet", r"FERNET"), ("Sin alcohol", r"SIN ALCOHOL|TERMA|S/ ?ALC"), ("Licor", r"^LICOR"), ("Otros aperitivos", RESTO), no=r"CHOCOLATE AMARGO")
fam("destilado", "Whisky, gin, vodka y ron", "Bebidas", r"WHISKY|WISKY|GIN|VODKA|RON|TEQUILA|COGNAC|PISCO", ("Whisky", r"^WH?ISK"), ("Gin", r"^GIN"), ("Vodka", r"^VODKA"), ("Ron y otros", RESTO))
fam("gaseosa", "Gaseosa", "Bebidas", r"GASEOSA|GAS\.", ("Cola", r"\bCOLA\b|PEPSI"), ("Lima limón", r"LIMA|LIMON|SPRITE|SEVEN|\b7 ?UP"), ("Naranja", r"NARANJA|FANTA|MIRINDA"), ("Pomelo", r"POMELO|PASO DE LOS TOROS"), ("Otras", RESTO))
fam("agua", "Agua", "Bebidas", r"AGUAS?|SODA", ("Saborizada", r"SAB|LEVITE|AQUARIUS|H2OH|POMELO|MANZANA|NARANJA|PERA|LIMON|DURAZNO|\bSER\b|JUGO|ANANA|FRUT|UVA|CITRUS"),
    ("Con gas y soda", r"^SODA|CON GAS|C/ ?GAS|GASIFICADA|FINAMENTE"), ("Sin gas", RESTO),
    no=r"MICELAR|TERMAL|OXIGENADA|LAVANDINA|COLONIA|\bJANE\b|CAUSTICA|PERFUM|DESTILADA|BATERIA|CELESTE|TONICO|ROSAS|VASO|JARRA|DESMAQ")
fam("jugo", "Jugo", "Bebidas", r"JUGO|JUG\.?", ("En polvo", r"POLVO|PVO|TANG|CLIGHT|ARCOR|MOCORETA|RINDE|\bVERAO\b|\b([5-9]|1\d|2\d)([.,]\d+)? G\b"), ("Concentrado", r"CONCENT|DILUIR|DILUT"), ("Listo para tomar", RESTO), no=r"JUGUETE|JARRA|\bCARNE\b")
fam("energizante", "Energizantes e isotónicas", "Bebidas", r"ENERGIZANTE|BEBIDA (ENERG|ISOT|DEPORT|SIN ALCOHOL ENERG)[A-Z]*|ISOTONICA|BEB\.? ?ENERG[A-Z]*|GATORADE|POWERADE", ("Isotónica", r"ISOT|GATORADE|POWERADE|DEPORT"), ("Energizante", RESTO))

# ---- desayuno y dulces
fam("yerba", "Yerba", "Almacén", r"YERBA", ("Sin palo", r"SIN PALO|DESPALADA|S/ ?PALO"), ("Suave", r"SUAVE"), ("Con hierbas o saborizada", r"HIERBA|CBSE|SABOR|NARANJA|LIMON|POLEO|MENTA|CEDRON|FRUT|BOLDO|CACHAMAT"), ("Tradicional", RESTO), no=r"YERBERA|PORTA|DISPENSER")
fam("cafe", "Café", "Almacén", r"CAFE|CAPSULAS?( DE)? CAFE|CAPS\.? CAFE", ("Cápsulas", r"CAPS|DOLCE GUSTO|NESPRESSO"), ("Saquitos", r"SAQ"), ("Instantáneo", r"INST|LIOFIL|NESCAFE|DOLCA|SOLUBLE|ARLISTAN|CAPUC|CAPPU|LATTE"), ("En grano", r"GRANO"), ("Molido", RESTO), no=r"CAFETERA|TAZA|FILTRO|LICOR|MOLINILLO|COLOR|POCILLO|\bJUEGO\b")
fam("te", "Té y mate cocido", "Almacén", r"TE|MATE COCIDO|INFUSION|MATE LISTO|TE\.", ("Mate cocido", r"^MATE"), ("Verde", r"\bVERDE|GREEN TEA"), ("Hierbas y frutas", r"HIERBA|MANZANILLA|BOLDO|TILO|FRUT|ROJO|MENTA|CACHAMAI|LIMON|PEPERINA|DIGEST|CEDRON|JENGIBRE|INFUSION"), ("Negro", RESTO), no=r"TERMIC|TETERA|TAZA|COLOR|CAFE")
fam("cacao", "Cacao y chocolatada en polvo", "Almacén", r"CACAO|NESQUIK|ALIM\.? ?CACAO|POLVO (CHOCOLATE|CACAO|CHOCOLATAD[AO])", ("Cacao amargo", r"AMARGO"), ("Cacao en polvo", RESTO), no=r"MANTECA|LABIAL")
fam("galletitas", "Galletitas", "Almacén", r"GALLETITAS?|GALLET\.?|GALL?\.|GALLETAS?|BIZCOCHOS|BIZC\.|TOSTADAS|MADALENAS|MAGDALENAS|OBLEAS|BIZCOCHITOS|VAINILLAS",
    ("Tostadas y de arroz", r"^TOSTADA|ARROZ"), ("Obleas y madalenas", r"^OBLEA|^MA[GD]*ALENA|^VAINILLAS"), ("Bizcochos", r"^BIZC"),
    ("Saladas y crackers", r"CRACK|SALAD|SALVADO|AGUA\b|EXPRESS|CLUB SOCIAL|\bREX\b|SALADIX|TRAVIATA|CRIOLLIT|CEREALIT|MEDIA TARDE|SEMILLA|INTEGRAL|PIZZA|QUESO|JAMON|MARINER|\bSANDWICH\b"),
    ("Rellenas", r"RELL|OREO|SONRISAS|MELBA|RUMBA|AMOR\b|PEPITOS REL|DUQUESA|TENTACION|MERENGAD|OPERA|MANA REL|FORMIS"), ("Dulces", RESTO), no=r"CARAMELO.*HELAD")
fam("alfajor", "Alfajores", "Golosinas", r"ALFAJOR(ES)?|ALFAJ\.?|ALF\.", ("De arroz", r"ARROZ"), ("Triple", r"TRIPLE|TRIP"), ("De maicena", r"MAICENA"), ("Simple", RESTO))
fam("chocolate", "Chocolate", "Golosinas", r"CHOCOLATES?|CHOC\.?|TABLETA (DE )?CHOC[A-Z]*|TAB\.? ?CHOC[A-Z]*|BOMBON(ES)?|TABLETA|BOCADITO (CABSHA|HOLANDA|MARROC)", ("Bombones", r"^BOMBON|^BOCADITO"), ("Para taza o cobertura", r"TAZA|COBERTURA|REPOST|FAMILIAR|AGUILA"), ("Blanco", r"BLANCO"), ("Amargo", r"AMARGO|CACAO|\b[5-9]\d ?%"), ("Con maní, almendras o relleno", r"MANI|ALMEND|AVELLAN|RELL|OREO|FRUT|PASAS|CARAMELO|DDL|DULCE"), ("Con leche", RESTO), no=r"HELAD|FUYI|PASTILLA|\bLB\b|ESCOC")
fam("caramelo", "Caramelos, chicles y gomitas", "Golosinas", r"CARAMELOS?|CAR\.|CHICLES?|GOMITAS?|PASTILLAS|CHUPETIN(ES)?|CHUPET\.|TURRON|MASTICABLES?", ("Chicles", r"^CHICLE"), ("Gomitas", r"^GOMITA"), ("Turrón", r"^TURRON"), ("Chupetines", r"^CHUPET"), ("Pastillas", r"^PASTILLA"), ("Caramelos", RESTO), no=r"INODORO|MOSQUIT|ENCEND|TERMIC|CLORO|LAVAVAJ|FRENO|CALDO")
fam("barra", "Barras de cereal", "Golosinas", r"BARRA (DE )?CEREAL|BARRA|BARRITA|BAR\.", ("Proteicas", r"PROTE|WHEY"), ("De cereal", RESTO), no=r"JABON|CORTINA|SONIDO|SILICONA|HIELO|LED|QUESO|EQUIL|\bPUERTA")
fam("cereal", "Cereales, avena y granola", "Almacén", r"CEREAL(ES)?|GRANOLA|AVENA|COPOS|ALMOHADITAS|MUESLI|ZUCARITAS", ("Avena", r"^AVENA"), ("Granola", r"^GRANOLA|MUESLI"), ("Copos y rellenos", RESTO), no=r"CREMA|JABON|SHAMP|SUPLEM")
fam("mermelada", "Mermeladas y dulces", "Almacén", r"MERMELADA|MERM\.?|DULCE (DE )?(BATATA|MEMBRILLO)|DULCE (BAT|MEMB)[A-Z.]*|JALEA|MIEL", ("Batata y membrillo", r"BATATA|MEMBRILLO|\bBAT\b"), ("Miel", r"^MIEL"), ("Mermelada light", r"LIGHT|DIET|REDUCIDA|SIN AZUCAR|BC\b|BAJAS? CAL"), ("Mermelada", RESTO), no=r"JALEA REAL")
fam("azucar", "Azúcar y edulcorante", "Almacén", r"AZUCAR|EDULCORANTE|EDULC\.?|ENDULZANTE|STEVIA", ("Edulcorante", r"^(EDUL|ENDUL|STEVIA)"), ("Rubia y mascabo", r"MASCABO|RUBIA|INTEGRAL|ORGANICA|NEGRA"), ("Impalpable", r"IMPALPABLE"), ("Blanca", RESTO), no=r"AZUCARERA|EXFOLIANTE")
fam("budin", "Budines y pan dulce", "Almacén", r"BUDIN(ES)?|PAN DULCE|BIZCOCHUELO|BROWNIES?|TORTAS?|PREMEZCLA BIZ[A-Z]*", ("Pan dulce", r"^PAN DULCE"), ("Bizcochuelo y premezclas", r"^BIZCOCHUELO|^PREMEZCLA|EXQUISITA|MIX|POLVO"), ("Budín", r"^BUDIN"), ("Tortas y brownies", RESTO), no=r"MOLDE|VELA|TORTERA|PORTA")

# ---- almacén
fam("aceite", "Aceite", "Almacén", r"ACEITE|AC\.", ("Girasol", r"GIRASOL|\bGIR\b"), ("Oliva", r"OLIVA|OLIV"), ("Mezcla", r"MEZCLA|MEZC"), ("En aerosol", r"AEROSOL|ROCIO|SPRAY|FRITOLIM"), ("Maíz y otros", RESTO),
    no=r"SOLAR|EMULC|\b[24]T\b|ELAION|GULF|HELIX|MOTOR|HORNILLO|\b\d{1,2}W|CORPORAL|CAPILAR|BEBE|BABY|ESENCIAL|MASAJE|LUBRIC|CUERPO|ARGAN|FACIAL|MULTIUSO|CADENA|ELVIVE|PELO|LINO.*PINT|CADERA|JOHNSON|ALMENDRAS|HIDRAT|ACEITUNA|DESMAQ|BRONCE|AROMATIC|MAQUINA|NIVEA|ROSA MOSQ|WD|TIEMPOS")
fam("fideos", "Fideos y pastas", "Almacén", r"FIDEOS?|FID\.?|RAVIOLES|NOQUIS|SORRENTINOS|TALLARINES|CAPELETIS|LASAGNA|LASA[NÑ]A|PASTA (FRESCA|SECA)|CANELONES|RAMEN|TORTELETTIS?", ("Rellenas y frescas", r"^(RAVIOL|NOQUI|SORREN|CAPELE|TORTEL|LASA|CANELON|TALLARIN|PASTA FRESCA)"), ("Instantáneos", r"VASO|INSTANT|RAMEN|SABOR|QUICK|LISTO|CUP|MAC AND|& CHEESE"), ("Sin gluten", r"TACC|SIN GLUTEN|ARROZ|LENTEJA"), ("Largos", r"SPAGH|TALLAR|CINTA|FETT|LINGU|NIDO|FOSFORO|CABELLO|TAGLIA|BUCATI|PAPPAR|ESPAGUE"), ("Para sopa", r"SOPA|AVE MARIA|DEDALIT|LETR|MUNICION|CORBATITA|SOPER|ANILLO|ESTRELL"), ("Cortos", RESTO), no=r"TOSTAD|SALSA")
fam("arroz", "Arroz", "Almacén", r"ARROZ", ("Preparado y saborizado", r"SABOR|PREPAR|RISOTTO|RIS\.|PRIMAV|LISTO|KNORR|AZAFRAN|QUESO|POLLO|CON LECHE|HONGO|PAELLA|PROTEIN|VEGET|CHAMPI"), ("Integral y yamaní", r"INTEGRAL|YAMANI|SALVAJE"), ("Doble carolina y carnaroli", r"CAROLINA|CARNAROLI|KOSHI|SUSHI|DOBLE"), ("Parboil", r"PARBOIL|NO SE PASA|\bPARB"), ("Largo fino", RESTO), no=r"INFLADO|GALLET|TOSTAD|SNACK|ALFAJ|OLLA|HARINA")
fam("harina", "Harina y polenta", "Almacén", r"HARINA|HNA\.?|POLENTA|SEMOLA|FECULA|MAICENA|ALMIDON|PREMEZCLA|REBOZADOR|PAN RALLADO", ("Pan rallado y rebozador", r"^PAN RALL|^REBOZ"), ("Leudante", r"LEUD"), ("Integral", r"INTEGRAL"), ("Polenta y maíz", r"POLENTA|MAIZ"), ("Fécula y premezclas", r"^FECULA|^MAICENA|^ALMIDON|PREMEZCLA|TACC"), ("De trigo", RESTO), no=r"ALGODON|\bROPA\b|HUESO")
fam("pan", "Pan y tapas", "Almacén", r"PAN|TAPAS?( DE)? (EMP|PASC|TART|COPET)[A-Z.]*|TAPAS?|PREPIZZA|PIZZA|TORTILLAS|PAN\.", ("Tapas", r"^TAPA"), ("Pizza y prepizza", r"PIZZA"), ("Hamburguesa y pancho", r"HAMB|PANCHO|VIENA|SALCHICHA"), ("De mesa", r"LACTAL|MOLDE|BLANCO|SALVADO|INTEGRAL|ARTESAN|MESA|RODAJA|BIMBO|FARGO|SEMILLA|MULTI"), ("Otros panes", RESTO), no=r"^PAN (DULCE|RALL)|TERMO|SARTEN|NALGA|CUADRIL|ASADO|INODORO|OLLA|PAPEL|TAPA DE|PLASTIC|HERMET|ESCAPE|LUZ|RUEDA|PALA|CIEGA")
fam("tomate", "Tomate en conserva y puré", "Almacén", r"TOMATES?|PURE (DE )?TOMATE|EXTRACTO (DE )?TOMATE|PULPA (DE )?TOMATE|SALSA (DE )?TOMATE|SALSA LISTA|TOM\.", ("Fresco", r"X KG|\(T\)|CHERRY (X|BAND)"), ("Seco", r"SECO|DESEC|CONFIT|CONDIMENT"), ("Puré", r"PURE|PULPA|EXTRACTO"), ("Salsa lista", r"^SALSA"), ("Perita, cubeteado y triturado", RESTO), no=r"KETCHUP|SEMILLA|TUTOR")
fam("aderezo", "Mayonesa, mostaza y aderezos", "Almacén", r"MAYONESA|MAYO\.?|MOSTAZA|KETCHUP|SALSA|ADEREZO|CHIMICHURRI|SAVORA|SALSA GOLF", ("Mayonesa", r"^MAYO"), ("Mostaza", r"MOSTAZA|SAVORA"), ("Ketchup", r"KETCHUP|CATSUP"), ("Golf", r"GOLF"), ("Salsas y chimichurri", RESTO), no=r"SALSERA")
fam("vinagre", "Vinagre, aceto y jugo de limón", "Almacén", r"VINAGRE|ACETO|LIMON EXPRIMIDO", ("Aceto balsámico", r"^ACETO|BALSAM"), ("Vinagre", RESTO), no=r"LIMPIEZA|LIMPIADOR")
fam("sal", "Sal, especias y caldos", "Almacén", r"SAL|CONDIMENTO|COND\.|ESPECIAS?|PIMIENTA|OREGANO|PIMENTON|PROVENZAL|CALDO|SABORIZADOR|AJI|COMINO|ADOBO|NUEZ MO[A-Z.]*", ("Caldos y saborizadores", r"^CALDO|^SABORIZADOR"), ("Sal", r"^SAL\b"), ("Condimentos", RESTO), no=r"BA[NÑ]O|FRUTA|INGLESA|LAVAVAJ|ANTICONG|DE UVAS")
fam("conserva", "Legumbres y conservas", "Almacén", r"ARVEJAS?|CHOCLO|LENTEJAS?|GARBANZOS?|POROTOS|JARDINERA|ACEITUNAS?|ACEIT\.|PALMITOS?|PICKLES|DURAZNOS?|ANANA|COCKTAIL|CHAMPI[A-Z]+|PEPINOS?|PURE (DE )?PAPAS?", ("Aceitunas", r"^ACEIT"), ("Fruta en almíbar", r"DURAZNO|ANANA|COCKTAIL|ALMIBAR"), ("Puré de papas", r"^PURE"), ("Legumbres", r"ARVEJ|LENTEJ|GARBANZ|POROT"), ("Vegetales", RESTO), no=r"FIZZ|JUGO|FRESC[AO]|X KG|SAHUM|TINTURA")
fam("atun", "Atún y pescado en lata", "Almacén", r"ATUN|CABALLA|SARDINAS?|JUREL|MEJILLON(ES)?|ANCHOAS?", ("Atún en aceite", r"^ATUN.*ACEITE|^ATUN.*\bAC\b"), ("Atún al natural", r"^ATUN"), ("Caballa, sardinas y otros", RESTO), no=r"GATO|PERRO")
fam("snack", "Snacks", "Almacén", r"PAPAS (FRITAS|PRINGLES|LAYS|PAI|KRACH|CLASIC|RUSTIC|ONDULAD)[A-Z]*|PAPAS|PALITOS|CHIZITOS?|MANI|SNACKS?|NACHOS|DORITOS|CHEETOS|PALOMITAS|POCHOCLOS?|3D|MIX (FRUTOS|DE FRUTOS|SNACK)|ALMENDRAS|NUECES|NUEZ|CASTA[NÑ]AS|PISTACHO", ("Papas fritas", r"^PAPA"), ("Maní y frutos secos", r"^MANI|^MIX|^ALMEND|^NUE|^CASTA|PISTACH"), ("Palitos, nachos y otros", RESTO), no=r"PERRO|GATO|PEDIGREE|DOG|CONGEL|CHOCOLATE|NEGRA|BLANCA|NOISETTE|BASTON|CREMA|PASTA|MC ?CAIN|LUZ")
fam("sopa", "Sopas", "Almacén", r"SOPAS?", ("Instantánea", r"INST|QUICK|VASO|SOBRES?|LIGHT"), ("Para preparar", RESTO), no=r"PLATO|CUCHAR")

# ---- frescos y congelados
fam("carne", "Carne vacuna", "Frescos", r"CARNE (PICADA|VACUNA|PARA|P/)|PICADA|ASADO|TIRA DE ASADO|NALGA|TAPA DE (NALGA|ASADO)|CUADRADA|BOLA DE LOMO|PECETO|VACIO|MATAMBRE|ROAST ?BEEF|PALETA (VACUNA|S/|SIN)|OSOBUCO|COLITA|CUADRIL|LOMO|BIFE|PALOMITA|FALDA|ENTRA[NÑ]A|AGUJA|TORTUGUITA|COSTELETA", ("Picada", r"PICADA"), ("Para asar", r"ASADO|VACIO|MATAMBRE|ENTRA|FALDA|TAPA DE ASADO"), ("Para milanesa y bife", RESTO), no=r"CERDO|POLLO|PAVO|PERRO|GATO|AHUMADO|SOJA|EMBUTID|PARRILL|FETEAD|ATUN|MERLUZA")
fam("pollo", "Pollo y cerdo", "Frescos", r"POLLO|SUPREMA|PATA|MUSLO|PECHUGA|ALITAS|CERDO|BONDIOLA|COSTILLA|CARRE|PECHITO|SOLOMILLO|CORDERO", ("Cerdo", r"CERDO|BONDIOLA|CARRE|PECHITO|SOLOMILLO|COSTILLA"), ("Pollo", RESTO), no=r"REBOZ|PERRO|GATO|SOPA|CALDO|DE RANA|DE CAMA")
fam("fiambre", "Fiambres y salchichas", "Frescos", r"JAMON|SALAME?|SALAMIN(ES)?|MORTADELA|PALETA|LOMITO|PANCETA|SALCHICHAS?|SALCHICHON|CHORIZOS?|LONGANIZA|MORCILLA|PATE|PICADILLO|LEBERWURST|CANTIMPALO", ("Jamón", r"^JAMON"), ("Salchichas", r"^SALCHICHAS?\b"), ("Chorizo y morcilla", r"^CHORIZO|^MORCILLA|^LONGAN"), ("Paté y picadillo", r"^PATE|^PICADILLO|^LEBER"), ("Salame y otros fiambres", RESTO), no=r"PLAYA|PERRO|TENIS|PADDLE")
fam("congelado", "Hamburguesas y rebozados", "Frescos", r"HAMBURGUESAS?|HAMB\.?|MEDALLON(ES)?|MILANESAS?|NUGGETS|BOCADITOS|PATITAS|FORMITAS|BASTONES|PAPAS (CONG|MC ?CAIN|NOISETTE|BASTON|TRAD)[A-Z]*|FILET|MERLUZA|EMPANADAS", ("Hamburguesas", r"^HAMB|^MEDALLON.*CARNE"), ("De soja o vegetales", r"SOJA|VEGET|ESPINACA|CALABAZA|LENTEJA|QUINOA|BROCOLI|GARBANZO"), ("Pescado", r"FILET|MERLUZA|PESCADO"), ("Papas", r"^PAPAS|^BASTON"), ("Pollo y milanesas", RESTO), no=r"DURAZNO|CHOCO|MAQUINA|PRENSA|\bPAN\b|MOLDE|CREMA|PERRO|BOMBON|DULCE|CABSHA")
fam("helado", "Helados", "Frescos", r"HELADOS?|PALITO (HELADO|BOMBON|FRUT)[A-Z]*", ("Palito y bombón", r"PALITO|BOMBON"), ("Pote", RESTO), no=r"SALSA|MAQUINA|POLVO|COPA|POTE VACIO|CUCHARA|GEL")

# ---- limpieza
fam("jabon_ropa", "Jabón para la ropa", "Limpieza", r"JABON.*(ROPA|\bALA\b|SKIP|ACE\b|ARIEL|DRIVE|ZORRO|GRANBY|DILUIR|LAVAR|BAJA ESP)|JAB\.? ?(PVO|LIQ|POLVO|EN POLVO)|DETERGENTE.*ROPA|DET\.? ?ROPA", ("Para diluir", r"DILU"), ("En polvo", r"POLVO|PVO"), ("En pan", r"\bPAN\b|BARRA"), ("Cápsulas", r"CAPS"), ("Líquido", RESTO), no=r"TOCADOR|MANOS|DOVE|LUX|REXONA|GLICERINA|CORPORAL|INTIMO|PALMOLIVE|\bGLIC")
fam("jabon", "Jabón de tocador y manos", "Perfumería", r"JABON|JAB\.?", ("Líquido", r"LIQ|MANOS|DISPENS|REPUESTO|ESPUMA|\bDP\b|\d ?(CC|ML)\b"), ("En barra", RESTO), no=r"JABONERA|PORTA|SOLDADURA")
fam("suavizante", "Suavizante", "Limpieza", r"SUAVIZANTE|SUAV\.?|ENJUAGUE (PARA )?ROPA", ("Concentrado", r"CONC"), ("Común", RESTO), no=r"CABELLO|CREMA")
fam("detergente", "Detergente y lavavajillas", "Limpieza", r"DETERGENTE|DET\.?|LAVAVAJILLAS?", ("Para lavavajillas", r"PASTILLA|MAQUINA|TABLETA|FINISH|\bCAPS|ABRILL"), ("De cocina", RESTO), no=r"MIDEA|DREAN|WHIRL|CUBIERTOS")
fam("lavandina", "Lavandina", "Limpieza", r"LAVANDINA|LAV\.", ("En gel", r"\bGEL\b"), ("Para ropa", r"ROPA|COLOR"), ("Líquida", RESTO), no=r"ENVASE")
fam("limpiador", "Limpiadores y desinfectantes", "Limpieza", r"LIMPIADOR|LIMP\.?|DESINFECTANTE|DESENGRASANTE|LIMPIAVIDRIOS?|LUSTRAMUEBLES|QUITAMANCHAS|QUITAM\.?|DESODORANTE (DE )?PISO|CERA( PARA)? PISO|DESTAPACA[A-Z]+", ("Pisos", r"PISO"), ("Baño", r"BA[NÑ]O|INODORO|SARRO"), ("Cocina y antigrasa", r"COCINA|GRASA|HORNO|ANTIGR|VITRO"), ("Vidrios", r"VIDRIO"), ("Quitamanchas", r"QUITAM"), ("Desinfectante", r"DESINF|AEROSOL"), ("Crema y multiuso", RESTO), no=r"FACIAL|DENTAL|LENTES|GEL LIMP|CALZADO|CARBURADOR|TAPIZ.*AUTO|LENGUA|\bPC\b|CONTACTO|LIMPIEZA PROF")
fam("insecticida", "Insecticidas", "Limpieza", r"INSECTICIDA|INSECT\.?|REPELENTE|ESPIRAL(ES)?|MATA ?(MOSC|CUCAR|HORM)[A-Z]*|TABLETAS? (FUYI|RAID|MOSQ)[A-Z]*", ("Repelente", r"^REPEL"), ("Insecticida", RESTO))
fam("aromatizador", "Desodorantes de ambiente", "Limpieza", r"AROMATIZADOR|AROMATIZANTE|AROMAT\.?|DIFUSOR|SAHUMERIOS?|DESODORANTE (DE )?AMB[A-Z.]*|DES\.? ?AMB[A-Z.]*|REPUESTO DIFUSOR", ("Difusor y repuestos", r"DIFUSOR|REP"), ("Sahumerios", r"SAHUM"), ("Textil", r"TEXTIL|TELA|ROPA"), ("Aerosol y otros", RESTO), no=r"\bPELO\b|SECADOR")
fam("papel_hig", "Papel higiénico", "Limpieza", r"PAPEL HIG[A-Z.]*|PAP\.? ?HIG[A-Z.]*|HIGIENICO", ("Doble hoja", r"DOBLE|\bD[/ ]?H\b|TRIPLE"), ("Simple hoja", RESTO), no=r"PORTA|SOPORTE")
fam("rollo", "Rollo de cocina y servilletas", "Limpieza", r"ROLLOS?( DE)? COC[A-Z.]*|ROLLOS? COCINA|SERVILLETAS?|SERV\.?|PA[NÑ]UELOS?|PAP\.? ?COC[A-Z.]*", ("Servilletas", r"^SERV"), ("Pañuelos", r"^PA[NÑ]UELO"), ("Rollo de cocina", RESTO), no=r"TELA|PORTA|CUELLO|COLA LESS")
fam("bolsa", "Bolsas y film", "Limpieza", r"BOLSAS?|BOLS\.?|FILM|PAPEL ALUMINIO|ROLLO (FILM|ALUM)[A-Z]*", ("De residuos", r"RESID|CONSORC|BASURA"), ("Para freezer y conservar", r"FREEZER|CIERRE|HERMET|FILM|ALUM|ASURIN"), ("Otras", RESTO), no=r"DORMIR|TERMICA|AGUA CALIENTE|ASPIR")

# ---- perfumería y bebé
fam("shampoo", "Shampoo", "Perfumería", r"SHAMPOO|SHAMP\.?|SH\.?|CHAMPU", ("Anticaspa", r"CASPA|HEAD|H&S|CLEAR|MEDICASP"), ("Infantil", r"BABY|KIDS|BEBE|JOHNSON|INFANT|NI[NÑ]|PLIM|ALGABO KID|DISNEY"), ("Para adultos", RESTO), no=r"PERRO|GATO|ALFOMBRA|AUTO|MASCOTA|COLOR.*KIT|\bCERA\b")
fam("acondicionador", "Acondicionador y tratamientos", "Perfumería", r"ACONDICIONADOR|ACOND\.?|CREMA (PARA |DE )?(PEINAR|ENJ|TRAT)[A-Z.]*|MASCARILLA CAP[A-Z.]*|TRATAMIENTO CAP[A-Z.]*", ("Crema para peinar", r"PEINAR"), ("Tratamientos", r"TRAT|MASCAR"), ("Acondicionador", RESTO), no=r"CUERO|AIRE|INTERIOR|ROPA")
fam("dental", "Higiene bucal", "Perfumería", r"CREMA DENTAL|PASTA DENTAL|CR\.? ?DENT[A-Z.]*|CEPILLO DENT[A-Z.]*|CEP\.? ?DENT[A-Z.]*|ENJUAGUE BUC[A-Z.]*|HILO DENTAL|ENJ\.? ?BUC[A-Z.]*|DENTIFRICO|GEL DENTAL", ("Cepillos", r"^CEP"), ("Enjuague bucal", r"ENJ"), ("Hilo dental", r"HILO"), ("Pasta dental", RESTO))
fam("desodorante", "Desodorante y antitranspirante", "Perfumería", r"DESODORANTE|DESOD\.?|ANTITRANSPIRANTE|ANTITRANSP\.?|DES\.|ANTIT\.?", ("Roll on, barra y crema", r"ROLL|BARRA|CREMA|STICK|ROLON"), ("Aerosol", RESTO), no=r"\bAMB|POETT|GLADE|LYSO|PISO|CALZADO|PIES|INODORO|AROMATIZ|TEXTIL|AUTO|\bPISOS")
fam("crema", "Cremas para la piel", "Perfumería", r"CREMA|CREM\.|LOCION|EMULSION", ("Facial", r"\bFAC|ANTIARR|CARA|ANTIEDAD|SERUM|HIALUR"), ("Manos", r"MANOS"), ("Corporal", RESTO), no=r"DENTAL|PEINAR|LECHE\b(?!.*(CORP|HIDRA))|UAT|QUESO|HELAD|AFEITAR|BATIR|PASTELERA|CACAO|LIMPIADOR|VERDURA|CEBOLLA|CHAMPI|ENJ|TRAT|CALZADO|MANI|DEPIL|CHOCLO|ACEITUNA|COCO.*(LATA|COCINA)|VEGETAL")
fam("solar", "Protector solar", "Perfumería", r"PROTECTOR SOLAR|PROT\.? ?SOLAR|BRONCEADOR|POST ?SOLAR", ("Protector solar", RESTO))
fam("femenina", "Higiene femenina", "Perfumería", r"TOALLAS? (FEM|HIG|SIEMPRE|LADY|NOSOTRAS|ALWAYS|KOTEX|DON|NOCT|ULTRA|CALIPSO)[A-Z.]*|TOALLITAS? FEM[A-Z.]*|PROTECTOR(ES)? DIARIOS?|TAMPON(ES)?|PROT\.? ?DIAR[A-Z.]*|TOA\.? ?(FEM|HIG)[A-Z.]*", ("Protectores diarios", r"^PROT"), ("Tampones", r"^TAMP"), ("Toallas nocturnas", r"NOCT"), ("Toallas", RESTO))
fam("panal", "Pañales y toallitas", "Bebé", r"PA[NÑ]AL(ES)?|TOALLITAS? (HUM|BABY|HUGG|PAMP|BEBE|JOHN)[A-Z.]*|TOALLITAS|OLEO CALC[A-Z.]*|TOA\.? ?HUM[A-Z.]*", ("Toallitas y óleo", r"^TO|^OLEO"), ("Para adultos", r"ADULTO|PLENITUD|INCONT|TENA"), ("Pañales de bebé", RESTO), no=r"DESMAQ|DESINF|FEMEN|PISO")
fam("afeitar", "Afeitado y depilación", "Perfumería", r"MAQUINA (DE |PARA )?AFEITAR|MAQ\.? ?(DE )?AFEI[A-Z.]*|MAQUINITA|CARTUCHOS?|HOJAS? (DE )?AFEIT[A-Z.]*|ESPUMA (DE |PARA )?AFEI[A-Z.]*|GEL (DE |PARA )?AFEI[A-Z.]*|CERA DEPIL[A-Z.]*|CREMA DEPIL[A-Z.]*|BANDAS? DEPIL[A-Z.]*|PRESTOBARBA", ("Depilación", r"DEPIL|VENUS|MUJER|SOLEIL"), ("Espuma y gel", r"ESPUMA|GEL"), ("Máquinas y repuestos", RESTO), no=r"IMPRES|TINTA")
fam("tintura", "Tinturas", "Perfumería", r"COLORACION|TINTURA|COLOR PERM[A-Z.]*|COLOR.*(EXCELL|KOLES|CASTING|NUTRIS)|KIT (COLOR|OTOWIL|TINT|ISSUE)[A-Z.]*", ("Rubios", r"RUBI"), ("Castaños", r"CASTA"), ("Otros tonos", RESTO), no=r"ARTISTICA|MADERA|ANILINA")

# ---- mascotas
fam("mascota", "Alimento para mascotas", "Mascotas", r"ALIMENTO|ALIM\.?|SNACKS? (PARA )?(PERRO|GATO|PEDIG|DOG|CAT)[A-Z]*", ("Snacks", r"^SNACK|GALLETA|DENTAST"),
    ("Gato húmedo", r"(GAT|CAT|WHISK|FELIX).*(HUMED|SOBRE|POUCH|LATA|\b(85|100|340) G)|(HUMED).*(GAT|CAT|WHISK|FELIX)"), ("Gato seco", r"GAT|\bCAT\b|WHISK|FELIX|KITTEN"),
    ("Perro húmedo", r"HUMED|SOBRE|POUCH|LATA|\b(85|100|340) G"), ("Perro seco", RESTO), no=r"BEBE|INFANT|SOJA|COCO|\bAVES?\b|PEZ|PECES|LACTEO|CANARIO|SENSATION|ARROZ|ALMENDRA|LACTANT|CACAO|HAMSTER|CONEJ|NUTRI")


def tipo_de(desc_norm):
    """(familia, tipo) de un nombre en mayúsculas y sin acentos, o None."""
    for f in F:
        if f["ini"].match(desc_norm) and not (f["no"] and f["no"].search(desc_norm)):
            for id_, _, p in f["tipos"]:
                if p is None or p.search(desc_norm):
                    return f["id"], id_
    return None


def tabla():
    """Para la página: {familia: [nombre, rubro, {tipo: nombre}]}"""
    return {f["id"]: [f["nombre"], f["rubro"], {t[0]: t[1] for t in f["tipos"]}] for f in F}
