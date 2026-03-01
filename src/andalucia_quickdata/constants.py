"""
constants.py
============
Diccionario centralizado de todas las URLs, capas DERA y códigos INE
utilizados por la librería andalucia-quickdata.

Mantener este archivo actualizado es la clave para que la librería
siga funcionando aunque la Junta cambie sus endpoints internos.
"""

# ---------------------------------------------------------------------------
# WFS Base URL  (GeoServer del IECA - Instituto de Estadística y Cartografía)
# ---------------------------------------------------------------------------
WFS_BASE_URL = (
    "https://www.juntadeandalucia.es/"
    "institutodeestadisticaycartografia/geoserver-ieca/wfs"
)

# SIMA URL para fichas HTML municipales
SIMA_FICHA_URL = (
    "https://www.juntadeandalucia.es/"
    "institutodeestadisticaycartografia/sima/ficha.htm"
)

# Portal de Datos Abiertos de la Junta (CKAN)
DATOS_ABIERTOS_BASE_URL = "https://www.juntadeandalucia.es/datosabiertos/portal/api/3/action/"

# ---------------------------------------------------------------------------
# CAPAS DERA  (typeName exacto que espera el GeoServer)
# ---------------------------------------------------------------------------
# Formato: { alias_amigable : typeName_geoserver }
CAPAS_DERA: dict[str, str] = {
    # ── Gama 01 · Administración y Territorio ──────────────────────────────
    "municipios":           "DERA:g01_municipio",
    "provincias":           "DERA:g01_provincia",
    "comarcas":             "DERA:g01_comarca",
    "barrios":              "DERA:g01_barrio",
    "nucleos_poblacion":    "DERA:g01_nucleo_poblacion",
    # ── Gama 02 · Transporte ───────────────────────────────────────────────
    "carreteras":           "DERA:g02_carretera",
    "autopistas":           "DERA:g02_autopista",
    "red_ferroviaria":      "DERA:g02_red_ferroviaria",
    "aeropuertos":          "DERA:g02_aeropuerto",
    "puertos":              "DERA:g02_puerto",
    # ── Gama 03 · Hidrografía ──────────────────────────────────────────────
    "rios":                 "DERA:g03_rio",
    "embalses":             "DERA:g03_embalse",
    "lagunas":              "DERA:g03_laguna",
    "costa":                "DERA:g03_linea_costa",
    # ── Gama 12 · Equipamientos Educativos ─────────────────────────────────
    "centros_docentes":     "DERA:g12_centros_docentes",
    "universidades":        "DERA:g12_universidad",
    "centros_fp":           "DERA:g12_fp",
    # ── Gama 13 · Equipamientos Sanitarios ─────────────────────────────────
    "centros_salud":        "DERA:g13_centros_salud",
    "hospitales":           "DERA:g13_hospital",
    "farmacias":            "DERA:g13_farmacia",
    # ── Gama 07 · Patrimonio y Cultura ─────────────────────────────────────
    "patrimonio":           "DERA:g07_patrimonio_cultural",
    "museos":               "DERA:g07_museo",
    "bibliotecas":          "DERA:g07_biblioteca",
    # ── Gama 09 · Medio Ambiente ───────────────────────────────────────────
    "parques_naturales":    "DERA:g09_parque_natural",
    "espacios_protegidos":  "DERA:g09_espacio_protegido",
    # ── Gama 15 · Tecnología e Innovación ──────────────────────────────────
    "centros_tecnologicos": "DERA:g15_centro_tecnologico",
    "parques_tecnologicos": "DERA:g15_parque_tecnologico",
}

# Descripción humana de cada capa (útil para documentación automática)
CAPAS_DESCRIPCION: dict[str, str] = {
    "municipios":           "Límites municipales de Andalucía (polígonos)",
    "provincias":           "Límites provinciales de Andalucía (polígonos)",
    "comarcas":             "Comarcas de Andalucía (polígonos)",
    "barrios":              "Barrios y secciones censales (polígonos)",
    "nucleos_poblacion":    "Núcleos de población (puntos)",
    "carreteras":           "Red de carreteras (líneas)",
    "autopistas":           "Autopistas y autovías (líneas)",
    "red_ferroviaria":      "Infraestructura ferroviaria (líneas)",
    "aeropuertos":          "Aeropuertos y aeródromos (puntos/polígonos)",
    "puertos":              "Puertos marítimos (puntos/polígonos)",
    "rios":                 "Red fluvial principal (líneas)",
    "embalses":             "Embalses y pantanos (polígonos)",
    "lagunas":              "Lagunas y humedales (polígonos)",
    "costa":                "Línea de costa (líneas)",
    "centros_docentes":     "Centros de enseñanza no universitaria (puntos)",
    "universidades":        "Campus universitarios (puntos)",
    "centros_fp":           "Centros de Formación Profesional (puntos)",
    "centros_salud":        "Centros de atención primaria (puntos)",
    "hospitales":           "Hospitales y clínicas (puntos)",
    "farmacias":            "Farmacias (puntos)",
    "patrimonio":           "Bienes de Interés Cultural (puntos/polígonos)",
    "museos":               "Museos y espacios expositivos (puntos)",
    "bibliotecas":          "Bibliotecas públicas (puntos)",
    "parques_naturales":    "Parques Naturales de Andalucía (polígonos)",
    "espacios_protegidos":  "Red de Espacios Naturales Protegidos (polígonos)",
    "centros_tecnologicos": "Centros tecnológicos y de I+D (puntos)",
    "parques_tecnologicos": "Parques científico-tecnológicos (polígonos)",
}

# ---------------------------------------------------------------------------
# INDICADORES SIMA
# ---------------------------------------------------------------------------
# Fuente: fichas HTML municipales del SIMA (ficha.htm?mun=XXXXX)
# Los CSVs masivos (/sima/datos/*.csv) fueron retirados en 2024.
#
# Formato: { alias : (tabla_html_summary, columna_valor, descripcion) }
# La columna_valor es el nombre que tendrá la columna numérica en el DataFrame.
INDICADORES_SIMA: dict[str, tuple[str, str, str]] = {
    "poblacion_total":    ("Población",  "poblacion_total",    "Población total (Padrón Municipal 2025)"),
    "superficie_km2":     ("Territorio", "superficie_km2",     "Extensión superficial (km²)"),
    "num_extranjeros":    ("Población2", "num_extranjeros",    "Número de extranjeros residentes"),
    "num_empresas":       ("Economía",   "num_empresas",       "Total de establecimientos empresariales"),
    "paro_registrado":    ("Economía",   "paro_registrado",    "Paro registrado (número de personas)"),
    "renta_media":        ("Economía",   "renta_media",        "Renta neta media por persona (€)"),
    "centros_primaria":   ("Sociedad",   "centros_primaria",   "Centros de Primaria (número)"),
    "centros_salud_n":    ("Sanidad",    "centros_salud_n",    "Centros de salud (número)"),
}

# ---------------------------------------------------------------------------
# DICCIONARIO INE  →  provincias
# ---------------------------------------------------------------------------
# Código INE de 2 dígitos → nombre oficial
PROVINCIAS_INE: dict[str, str] = {
    "04": "Almería",
    "11": "Cádiz",
    "14": "Córdoba",
    "18": "Granada",
    "21": "Huelva",
    "23": "Jaén",
    "29": "Málaga",
    "41": "Sevilla",
}

# Alias alternativos aceptados por el usuario → código INE
PROVINCIAS_ALIAS: dict[str, str] = {
    # Almería
    "almeria": "04", "almería": "04",
    # Cádiz
    "cadiz": "11", "cádiz": "11", "cadiz": "11",
    # Córdoba
    "cordoba": "14", "córdoba": "14",
    # Granada
    "granada": "18",
    # Huelva
    "huelva": "21",
    # Jaén
    "jaen": "23", "jaén": "23",
    # Málaga
    "malaga": "29", "málaga": "29",
    # Sevilla
    "sevilla": "41",
}

# ---------------------------------------------------------------------------
# PROYECCIONES  (CRS)
# ---------------------------------------------------------------------------
CRS_WGS84   = "EPSG:4326"    # Estándar web / Leaflet / Folium
CRS_ETRS89  = "EPSG:25830"   # Sistema oficial España Zona 30N
CRS_WEB_MERCATOR = "EPSG:3857"  # Google Maps / OpenStreetMap tiles

# CRS por defecto devuelto por la librería
DEFAULT_CRS = CRS_WGS84

# ---------------------------------------------------------------------------
# CACHE
# ---------------------------------------------------------------------------
CACHE_DIR_NAME      = ".aqd_cache"    # Carpeta dentro del directorio de trabajo
CACHE_EXPIRY_HOURS  = 24              # Tiempo de vida de los archivos en caché
