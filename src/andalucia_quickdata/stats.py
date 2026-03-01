"""
stats.py
========
Módulo SIMA — Acceso a datos estadísticos del Sistema de Información
Multiterritorial de Andalucía (SIMA) publicado por el IECA.

Extrae datos de las fichas municipales del SIMA (ficha.htm?mun=XXXXX),
los limpia automáticamente y los devuelve como DataFrames listos para
cruzar con los mapas del módulo ``geo``.

Nota: Los CSV masivos del SIMA (/sima/datos/*.csv) fueron retirados.
      Esta versión raspa las fichas HTML individuales por municipio.

Uso básico
----------
>>> from andalucia_quickdata.stats import get_stats, list_indicators
>>> df = get_stats(indicator='poblacion_total', provincia='Malaga')
>>> print(df.head())
"""

from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
from html.parser import HTMLParser

from .cache import load_df, save_df
from .constants import (
    INDICADORES_SIMA,
    PROVINCIAS_ALIAS,
    PROVINCIAS_INE,
    SIMA_FICHA_URL,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Diccionario offline de municipios por provincia  (código INE 5 dígitos)
# Cargado desde data/municipios_ine.json incluido en el paquete
# ---------------------------------------------------------------------------
_DATA_DIR = Path(__file__).parent / "data"
_MUN_JSON  = _DATA_DIR / "municipios_ine.json"

def _load_municipios_ine() -> dict[str, str]:
    """Devuelve {codigo_ine_5dig: nombre} cargado del JSON del paquete."""
    if _MUN_JSON.exists():
        with open(_MUN_JSON, encoding="utf-8") as f:
            return json.load(f)
    return {}

_MUNICIPIOS_INE: dict[str, str] = _load_municipios_ine()

# ---------------------------------------------------------------------------
# Mapeo de indicadores → tabla HTML del SIMA y columna de valor
# Cada indicador se identifica por el atributo `summary` de la <table>
# y el texto (parcial) de la fila que contiene el dato principal.
# ---------------------------------------------------------------------------
# Formato: alias → (summary_tabla, texto_fila_parcial, nombre_col_resultado)
_INDICADOR_MAP: dict[str, tuple[str, str, str]] = {
    "poblacion_total":  ("Población",   "Población total",              "poblacion_total"),
    "superficie_km2":   ("Territorio",  "Extensión superficial",        "superficie_km2"),
    "num_extranjeros":  ("Población2",  "Número de extranjeros",        "num_extranjeros"),
    "centros_salud_n":  ("Sanidad",     "Centros de salud",             "centros_salud_n"),
    "num_empresas":     ("Economía",    "Total de establecimientos",    "num_empresas"),
    "paro_registrado":  ("Economía",    "Paro registrado",              "paro_registrado"),
    "centros_docentes_n":("Sociedad",   "Centros de Primaria",          "centros_primaria"),
    "renta_media":      ("Economía",    "Renta",                        "renta_media"),
}

# ---------------------------------------------------------------------------
# Parser HTML para extraer tablas de la ficha SIMA
# ---------------------------------------------------------------------------

class _SIMATableParser(HTMLParser):
    """Extrae el contenido de todas las <table class='datos'> de una ficha."""

    def __init__(self) -> None:
        super().__init__()
        self._in_table: bool = False
        self._current_summary: str = ""
        self._current_row: list[str] = []
        self._in_cell: bool = False
        self._cell_text: str = ""
        self.tables: dict[str, list[tuple[str, str]]] = {}   # summary → [(indicador, valor)]

    def handle_starttag(self, tag: str, attrs: list) -> None:
        d = dict(attrs)
        if tag == "table" and "datos" in d.get("class", ""):
            self._in_table = True
            raw = d.get("summary", "sin_nombre")
            # Decodificar entidades HTML en el summary
            self._current_summary = (
                raw.replace("&oacute;", "ó")
                   .replace("&aacute;", "á")
                   .replace("&eacute;", "é")
                   .replace("&iacute;", "í")
                   .replace("&uacute;", "ú")
                   .replace("&ntilde;", "ñ")
            )
            self.tables[self._current_summary] = []
        elif tag in ("td", "th") and self._in_table:
            self._in_cell = True
            self._cell_text = ""
            self._current_row.append("")

    def handle_endtag(self, tag: str) -> None:
        if tag == "table":
            self._in_table = False
            self._current_summary = ""
        elif tag in ("td", "th") and self._in_table:
            self._in_cell = False
            if self._current_row:
                self._current_row[-1] = self._cell_text.strip()
        elif tag == "tr" and self._in_table and len(self._current_row) >= 2:
            indicador = self._current_row[0]
            valor     = self._current_row[1] if len(self._current_row) > 1 else ""
            if indicador and self._current_summary in self.tables:
                self.tables[self._current_summary].append((indicador, valor))
            self._current_row = []

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._cell_text += data

    def handle_entityref(self, name: str) -> None:
        entities = {
            "oacute": "ó", "aacute": "á", "eacute": "é",
            "iacute": "í", "uacute": "ú", "ntilde": "ñ",
            "Oacute": "Ó", "Aacute": "Á", "Eacute": "É",
            "Iacute": "Í", "Uacute": "Ú", "Ntilde": "Ñ",
            "uuml": "ü", "amp": "&", "nbsp": " ",
        }
        if self._in_cell:
            self._cell_text += entities.get(name, "")


# ---------------------------------------------------------------------------
# Extracción de una ficha individual
# ---------------------------------------------------------------------------

def _parse_ficha(codigo_ine: str, session: requests.Session) -> dict[str, str]:
    """
    Descarga y parsea la ficha SIMA de un municipio.
    Devuelve un dict plano {indicador: valor_str, ...}.
    """
    url = f"{SIMA_FICHA_URL}?mun={codigo_ine}"
    try:
        resp = session.get(url, timeout=15)
        resp.raise_for_status()
        resp.encoding = "utf-8"
    except requests.RequestException as exc:
        logger.warning("No se pudo descargar ficha %s: %s", codigo_ine, exc)
        return {}

    parser = _SIMATableParser()
    parser.feed(resp.text)

    resultado: dict[str, str] = {"codigo_ine": codigo_ine}
    # Añadir nombre del municipio si está en el diccionario offline
    resultado["nombre"] = _MUNICIPIOS_INE.get(codigo_ine, "")

    # Volcar todas las filas de todas las tablas como columnas
    for summary, filas in parser.tables.items():
        for indicador_txt, valor in filas:
            # Limpiar el texto del indicador para usarlo como nombre de columna
            col = re.sub(r"\s*\(.*?\)\s*", "", indicador_txt)   # quita "(Km2)"
            col = re.sub(r"\.\s*\d{4}.*$", "", col)              # quita ". 2023"
            col = col.strip().lower()
            col = re.sub(r"[\s\-/]+", "_", col)
            col = re.sub(r"[^a-z0-9_áéíóúñ]", "", col)
            col = col[:60]
            resultado[col] = valor

    return resultado


# ---------------------------------------------------------------------------
# Limpieza numérica
# ---------------------------------------------------------------------------

def _clean_numeric_column(series: pd.Series) -> pd.Series:
    """
    Normaliza una columna numérica con formatos españoles:
    '18.500,25' → 18500.25
    """
    return (
        series.astype(str)
        .str.replace(r"\s", "", regex=True)
        .str.replace(r"\.(?=\d{3})", "", regex=True)
        .str.replace(",", ".", regex=False)
        .str.replace(r"[^\d.\-]", "", regex=True)
        .pipe(pd.to_numeric, errors="coerce")
    )


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def get_stats(
    indicator: str,
    municipio: Optional[str] = None,
    provincia: Optional[str] = None,
    year: Optional[int] = None,
    use_cache: bool = True,
    _delay: float = 0.15,
) -> pd.DataFrame:
    """
    Descarga y devuelve datos estadísticos del SIMA.

    Extrae los datos de las fichas HTML municipales del SIMA
    (https://…/sima/ficha.htm?mun=XXXXX) y los devuelve limpios.

    Parámetros
    ----------
    indicator : str
        Nombre del indicador principal que se quiere resaltar.
        Ver ``list_indicators()`` para las opciones disponibles.
        El DataFrame devuelto contiene **todas** las columnas de la ficha,
        no solo el indicador solicitado.
    municipio : str, opcional
        Filtra por nombre de municipio (búsqueda parcial).
    provincia : str, opcional
        Filtra por nombre o código INE de provincia.
        Ejemplos: ``'Málaga'``, ``'Sevilla'``, ``'29'``.
    year : int, opcional
        Sin efecto actualmente (los datos SIMA no tienen columna de año
        en las fichas). Reservado para compatibilidad futura.
    use_cache : bool
        Si True (por defecto), almacena en caché local 24 h.
    _delay : float
        Pausa entre peticiones HTTP (segundos). No modificar salvo pruebas.

    Devuelve
    --------
    pandas.DataFrame con una fila por municipio y todas las columnas
    disponibles en las fichas SIMA.

    Ejemplos
    --------
    >>> import andalucia_quickdata as aqd
    >>> df = aqd.get_stats('poblacion_total', provincia='Malaga')
    >>> df[['nombre', 'poblacion_total']].head(10)
    """
    if indicator not in INDICADORES_SIMA:
        available = ", ".join(sorted(INDICADORES_SIMA.keys()))
        raise ValueError(
            f"Indicador '{indicator}' no disponible.\n"
            f"Opciones: {available}"
        )

    # ── Resolver provincia ────────────────────────────────────────────────
    cod_prov: Optional[str] = None
    if provincia:
        prov_key = str(provincia).strip().lower()
        if prov_key in PROVINCIAS_ALIAS:
            cod_prov = PROVINCIAS_ALIAS[prov_key]
        elif prov_key in PROVINCIAS_INE:
            cod_prov = prov_key
        else:
            cod_prov = prov_key.zfill(2)

    # ── Seleccionar municipios a consultar ────────────────────────────────
    if not _MUNICIPIOS_INE:
        raise RuntimeError(
            "El diccionario de municipios (municipios_ine.json) está vacío. "
            "Reinstala el paquete."
        )

    if cod_prov:
        codigos = [c for c in _MUNICIPIOS_INE if c.startswith(cod_prov)]
    else:
        codigos = list(_MUNICIPIOS_INE.keys())

    if not codigos:
        raise ValueError(f"No se encontraron municipios para provincia '{provincia}'.")

    # ── Comprobar caché ───────────────────────────────────────────────────
    cache_params = {"indicator": indicator, "provincia": cod_prov or "all"}
    if use_cache:
        cached = load_df(cache_params)
        if cached is not None:
            logger.info("✓ Estadísticas '%s' cargadas desde caché.", indicator)
            return _post_filter(cached, municipio, indicator)

    # ── Descargar fichas ──────────────────────────────────────────────────
    logger.info(
        "↓ Descargando fichas SIMA para %d municipios%s…",
        len(codigos),
        f" de {provincia}" if provincia else "",
    )
    print(
        f"↓ Descargando fichas SIMA para {len(codigos)} municipios"
        + (f" de {provincia.title() if provincia else ''}" if provincia else "")
        + "…  (puede tardar ~"
        + str(round(len(codigos) * _delay + 5))
        + " s)"
    )

    session = requests.Session()
    session.headers.update({"User-Agent": "andalucia-quickdata/0.1 (educational)"})

    rows: list[dict] = []
    for i, cod in enumerate(codigos):
        row = _parse_ficha(cod, session)
        if row:
            rows.append(row)
        if i % 20 == 0 and i > 0:
            print(f"   … {i}/{len(codigos)} municipios procesados")
        time.sleep(_delay)

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)

    # ── Limpiar columna del indicador solicitado ──────────────────────────
    _, value_col, _ = INDICADORES_SIMA[indicator]
    # Intentar localizar la columna correspondiente
    matching = [c for c in df.columns if value_col.replace("_", " ") in c.replace("_", " ")]
    if matching:
        df[value_col] = _clean_numeric_column(df[matching[0]])
    elif value_col in df.columns:
        df[value_col] = _clean_numeric_column(df[value_col])

    df = df.reset_index(drop=True)
    logger.info("✓ Indicador '%s': %d municipios descargados.", indicator, len(df))
    print(f"✅ {len(df)} municipios descargados del SIMA.")

    # ── Guardar en caché ──────────────────────────────────────────────────
    if use_cache:
        try:
            save_df(df, cache_params)
        except Exception as exc:
            logger.warning("No se pudo guardar estadísticas en caché: %s", exc)

    return _post_filter(df, municipio, indicator)


def _post_filter(df: pd.DataFrame, municipio: Optional[str], indicator: str) -> pd.DataFrame:
    """Aplica filtros de municipio después de cargar/descargar datos."""
    if municipio:
        name_cols = [c for c in df.columns if any(k in c for k in ("nombre", "munic", "name", "nom"))]
        if name_cols:
            df = df[df[name_cols[0]].str.contains(municipio, case=False, na=False)]
    return df.reset_index(drop=True)


def list_indicators() -> pd.DataFrame:
    """
    Devuelve un DataFrame con todos los indicadores disponibles.

    Ejemplos
    --------
    >>> import andalucia_quickdata as aqd
    >>> aqd.list_indicators()
    """
    records = [
        {
            "indicator":     key,
            "columna_valor": val[1],
            "descripcion":   val[2],
            "fuente":        "SIMA - ficha.htm (IECA)",
        }
        for key, val in INDICADORES_SIMA.items()
    ]
    return pd.DataFrame(records).sort_values("indicator").reset_index(drop=True)


def merge_geo_stats(
    gdf,
    df: pd.DataFrame,
    geo_key: str = "codigo_ine",
    stats_key: str = "codigo_ine",
):
    """
    Une un GeoDataFrame de capas DERA con un DataFrame de estadísticas SIMA.

    Parámetros
    ----------
    gdf : GeoDataFrame — resultado de ``get_map()``.
    df  : DataFrame    — resultado de ``get_stats()``.
    geo_key   : columna clave en el GeoDataFrame.
    stats_key : columna clave en el DataFrame estadístico.

    Devuelve
    --------
    GeoDataFrame combinado listo para visualización.

    Ejemplos
    --------
    >>> mapa  = aqd.get_map('municipios', provincia='Malaga')
    >>> stats = aqd.get_stats('poblacion_total', provincia='Malaga')
    >>> merged = aqd.merge_geo_stats(mapa, stats)
    >>> aqd.plot_choropleth(merged, column='poblacion_total')
    """
    import geopandas as gpd  # importación tardía

    merged = gdf.merge(df, left_on=geo_key, right_on=stats_key, how="left")
    if not isinstance(merged, gpd.GeoDataFrame):
        merged = gpd.GeoDataFrame(merged, geometry=gdf.geometry.name)
    return merged
