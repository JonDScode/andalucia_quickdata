"""
stats.py
========
Módulo SIMA — Acceso a datos estadísticos del Sistema de Información
Multiterritorial de Andalucía (SIMA) publicado por el IECA.

Descarga indicadores tabulares (población, renta, paro, empresas…),
los limpia automáticamente y los devuelve como DataFrames listos para
cruzar con los mapas del módulo ``geo``.

Uso básico
----------
>>> from andalucia_quickdata.stats import get_stats, list_indicators
>>> df = get_stats(indicator='renta_media', provincia='Malaga')
>>> print(df.head())
"""

from __future__ import annotations

import io
import logging
import re
from typing import Optional

import pandas as pd
import requests

from .cache import load_df, save_df
from .constants import (
    INDICADORES_SIMA,
    PROVINCIAS_ALIAS,
    PROVINCIAS_INE,
    SIMA_BASE_URL,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# URLs específicas por indicador
# (El SIMA no tiene una API REST uniforme; cada conjunto tiene su ruta)
# ---------------------------------------------------------------------------
_SIMA_ENDPOINTS: dict[str, str] = {
    "poblacion_total": "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/sima/datos/padron_municipios.csv",
    "renta_media":     "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/sima/datos/renta_municipal.csv",
    "tasa_paro":       "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/sima/datos/paro_registrado.csv",
    "num_empresas":    "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/sima/datos/directorio_empresas.csv",
    "num_vehiculos":   "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/sima/datos/parque_vehiculos.csv",
    "superficie_km2":  "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/sima/datos/municipios_superficie.csv",
    "pib_per_capita":  "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/sima/datos/contabilidad_regional.csv",
}

# ---------------------------------------------------------------------------
# Limpieza de datos
# ---------------------------------------------------------------------------

def _clean_numeric_column(series: pd.Series) -> pd.Series:
    """
    Normaliza una columna numérica con formatos españoles:
    - Elimina separadores de miles  (punto o espacio)
    - Sustituye coma decimal por punto
    - Convierte a float
    """
    return (
        series.astype(str)
        .str.replace(r"\s", "", regex=True)   # espacios
        .str.replace(r"\.(?=\d{3})", "", regex=True)  # separador de miles
        .str.replace(",", ".", regex=False)            # coma decimal
        .str.replace(r"[^\d.\-]", "", regex=True)      # otros caracteres
        .pipe(pd.to_numeric, errors="coerce")
    )


def _clean_dataframe(df: pd.DataFrame, value_col: str) -> pd.DataFrame:
    """
    Limpieza estándar aplicada a todos los CSV del SIMA:
    1. Normaliza nombres de columnas a snake_case minúsculas.
    2. Asegura que la columna de código INE exista y sea string de 5 dígitos.
    3. Limpia la columna numérica de valor.
    4. Elimina filas sin código INE.
    """
    # 1. Normalizar nombres de columnas
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(r"[\s\-]+", "_", regex=True)
        .str.replace(r"[^a-z0-9_]", "", regex=True)
    )

    # 2. Localizar la columna de código INE (varía por dataset)
    ine_candidates = [c for c in df.columns if any(k in c for k in ("cod", "ine", "cmun", "id_mun"))]
    if ine_candidates:
        df = df.rename(columns={ine_candidates[0]: "codigo_ine"})
    else:
        logger.warning("No se encontró columna de código INE.")

    # Asegurar que el código INE tiene 5 dígitos (municipio) o 2 (provincia)
    if "codigo_ine" in df.columns:
        df["codigo_ine"] = (
            df["codigo_ine"]
            .astype(str)
            .str.strip()
            .str.zfill(5)
        )
        df = df[df["codigo_ine"].str.match(r"^\d{5}$")]

    # 3. Limpiar columna numérica
    if value_col in df.columns:
        df[value_col] = _clean_numeric_column(df[value_col])

    # 4. Eliminar duplicados y filas completamente vacías
    df = df.drop_duplicates().dropna(how="all")

    return df


# ---------------------------------------------------------------------------
# Descarga
# ---------------------------------------------------------------------------

def _fetch_sima_csv(indicator: str, use_cache: bool = True) -> pd.DataFrame:
    """
    Descarga el CSV del indicador SIMA y lo devuelve como DataFrame limpio.
    """
    if indicator not in INDICADORES_SIMA:
        available = ", ".join(sorted(INDICADORES_SIMA.keys()))
        raise ValueError(
            f"Indicador '{indicator}' no disponible.\n"
            f"Indicadores disponibles: {available}"
        )

    dataset_id, value_col, _ = INDICADORES_SIMA[indicator]
    url = _SIMA_ENDPOINTS.get(indicator, f"{SIMA_BASE_URL}{dataset_id}.csv")
    cache_params = {"indicator": indicator, "url": url}

    if use_cache:
        cached = load_df(cache_params)
        if cached is not None:
            logger.info("✓ Estadísticas '%s' cargadas desde caché.", indicator)
            return cached

    logger.info("↓ Descargando indicador '%s' desde SIMA…", indicator)
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        # El SIMA usa encoding ISO-8859-1 (latin-1) en muchos de sus CSVs
        resp.encoding = resp.apparent_encoding or "latin-1"
        df = pd.read_csv(
            io.StringIO(resp.text),
            sep=";",          # el SIMA usa punto y coma como separador
            dtype=str,
            skip_blank_lines=True,
        )
    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"No se pudo descargar el indicador '{indicator}'.\n"
            f"URL intentada: {url}\nDetalle: {exc}"
        ) from exc

    df = _clean_dataframe(df, value_col)

    if use_cache:
        try:
            save_df(df, cache_params)
        except Exception as exc:
            logger.warning("No se pudo guardar estadísticas en caché: %s", exc)

    return df


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def get_stats(
    indicator: str,
    municipio: Optional[str] = None,
    provincia: Optional[str] = None,
    year: Optional[int] = None,
    use_cache: bool = True,
) -> pd.DataFrame:
    """
    Descarga y devuelve datos estadísticos del SIMA.

    Parámetros
    ----------
    indicator : str
        Nombre del indicador. Ver ``list_indicators()`` para opciones.
        Ejemplos: ``'renta_media'``, ``'tasa_paro'``, ``'poblacion_total'``.
    municipio : str, opcional
        Filtra por nombre de municipio (búsqueda parcial, sin distinción
        de mayúsculas).
    provincia : str, opcional
        Filtra por código INE o nombre de provincia.
        Ejemplos: ``'Málaga'``, ``'Sevilla'``, ``'29'``.
    year : int, opcional
        Si la columna de año existe, filtra por ese año.
    use_cache : bool
        Si True (por defecto), usa el caché local.

    Devuelve
    --------
    pandas.DataFrame con los datos del indicador solicitado.

    Ejemplos
    --------
    >>> import andalucia_quickdata as aqd
    >>> df = aqd.get_stats('tasa_paro', provincia='Sevilla')
    >>> df.sort_values('tasa_paro', ascending=False).head(10)
    """
    df = _fetch_sima_csv(indicator, use_cache=use_cache)

    # Filtro por provincia (los 2 primeros dígitos del código INE son la provincia)
    if provincia:
        prov_key = str(provincia).strip().lower()
        if prov_key in PROVINCIAS_ALIAS:
            cod_prov = PROVINCIAS_ALIAS[prov_key]
        elif prov_key in PROVINCIAS_INE:
            cod_prov = prov_key
        else:
            # Intento directo con valor numérico "29", "41"…
            cod_prov = prov_key.zfill(2)

        if "codigo_ine" in df.columns:
            df = df[df["codigo_ine"].str.startswith(cod_prov)]

    # Filtro por municipio (columna nombre)
    if municipio:
        name_cols = [c for c in df.columns if any(k in c for k in ("nombre", "munic", "name", "nom"))]
        if name_cols:
            df = df[df[name_cols[0]].str.contains(municipio, case=False, na=False)]
        else:
            logger.warning("No se encontró columna de nombre de municipio para filtrar.")

    # Filtro por año
    if year:
        year_cols = [c for c in df.columns if "año" in c or "year" in c or "anyo" in c]
        if year_cols:
            df = df[df[year_cols[0]].astype(str) == str(year)]
        else:
            logger.warning("No se encontró columna de año en el indicador '%s'.", indicator)

    df = df.reset_index(drop=True)
    logger.info("✓ Indicador '%s': %d registros.", indicator, len(df))
    return df


def list_indicators() -> pd.DataFrame:
    """
    Devuelve un DataFrame con todos los indicadores disponibles.

    Devuelve
    --------
    pandas.DataFrame con columnas: indicator, dataset, columna_valor, descripcion.

    Ejemplos
    --------
    >>> import andalucia_quickdata as aqd
    >>> aqd.list_indicators()
    """
    records = [
        {
            "indicator":      key,
            "dataset":        val[0],
            "columna_valor":  val[1],
            "descripcion":    val[2],
        }
        for key, val in INDICADORES_SIMA.items()
    ]
    return pd.DataFrame(records).sort_values("indicator").reset_index(drop=True)


def merge_geo_stats(
    gdf,
    df: pd.DataFrame,
    geo_key: str = "codigo_ine",
    stats_key: str = "codigo_ine",
) -> "gpd.GeoDataFrame":
    """
    Une un GeoDataFrame de capas DERA con un DataFrame de estadísticas SIMA.

    Parámetros
    ----------
    gdf : GeoDataFrame
        Resultado de ``get_map()``.
    df : DataFrame
        Resultado de ``get_stats()``.
    geo_key : str
        Nombre de la columna de clave en el GeoDataFrame (código INE).
    stats_key : str
        Nombre de la columna de clave en el DataFrame estadístico.

    Devuelve
    --------
    GeoDataFrame combinado listo para visualización.

    Ejemplos
    --------
    >>> mapa = aqd.get_map('municipios', provincia='Malaga')
    >>> stats = aqd.get_stats('renta_media', provincia='Malaga')
    >>> merged = aqd.merge_geo_stats(mapa, stats)
    >>> aqd.plot_choropleth(merged, column='renta_media')
    """
    import geopandas as gpd  # importación tardía para no romper si no está instalado

    merged = gdf.merge(df, left_on=geo_key, right_on=stats_key, how="left")
    if not isinstance(merged, gpd.GeoDataFrame):
        merged = gpd.GeoDataFrame(merged, geometry=gdf.geometry.name)
    return merged
