"""
geo.py
======
Módulo WFS — Wrapper sobre los servicios geoespaciales de los DERA
(Datos Espaciales de Referencia de Andalucía) publicados por la
Junta de Andalucía mediante su GeoServer IECA.

Uso básico
----------
>>> from andalucia_quickdata.geo import get_map, list_layers
>>> municipios_malaga = get_map("municipios", provincia="Malaga")
>>> print(municipios_malaga.head())
"""

from __future__ import annotations

import io
import logging
from typing import Optional

import geopandas as gpd
import pandas as pd
import requests

from .cache import load_geo, save_geo
from .constants import (
    CAPAS_DERA,
    CAPAS_DESCRIPCION,
    DEFAULT_CRS,
    PROVINCIAS_ALIAS,
    PROVINCIAS_INE,
    WFS_BASE_URL,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------

def _resolve_provincia(provincia: str) -> tuple[str, str]:
    """
    Normaliza el nombre de provincia escrito por el usuario y devuelve
    (codigo_ine_2dig, nombre_oficial).

    Acepta variantes con/sin tildes y en mayúsculas/minúsculas.

    Raises
    ------
    ValueError si la provincia no pertenece a Andalucía.
    """
    key = provincia.strip().lower()
    if key in PROVINCIAS_ALIAS:
        code = PROVINCIAS_ALIAS[key]
        return code, PROVINCIAS_INE[code]
    # Intento directo por código INE
    if key in PROVINCIAS_INE:
        return key, PROVINCIAS_INE[key]
    raise ValueError(
        f"Provincia '{provincia}' no reconocida. "
        f"Usa una de: {list(PROVINCIAS_INE.values())}"
    )


def _build_wfs_params(type_name: str, max_features: Optional[int] = None) -> dict:
    """Construye el diccionario de parámetros para la petición WFS 2.0."""
    params: dict = {
        "service":      "WFS",
        "version":      "2.0.0",
        "request":      "GetFeature",
        "typeName":     type_name,
        "outputFormat": "application/json",
        "srsName":      DEFAULT_CRS,
    }
    if max_features:
        params["count"] = max_features  # WFS 2.0 usa 'count' en vez de 'maxFeatures'
    return params


def _fetch_wfs(type_name: str,
               max_features: Optional[int] = None,
               use_cache: bool = True) -> gpd.GeoDataFrame:
    """
    Descarga una capa WFS completa y la devuelve como GeoDataFrame.

    Estrategia:
    1. Comprueba el caché local.
    2. Si no hay caché válido, llama al GeoServer.
    3. Guarda en caché antes de devolver.
    """
    params = _build_wfs_params(type_name, max_features)

    if use_cache:
        cached = load_geo(params)
        if cached is not None:
            logger.info("✓ Datos cargados desde caché.")
            return cached

    logger.info("↓ Descargando capa '%s' desde DERA…", type_name)
    try:
        url_with_params = (
            WFS_BASE_URL + "?"
            + "&".join(f"{k}={v}" for k, v in params.items())
        )
        # Descargamos el GeoJSON con requests y luego lo leemos desde bytes
        # para evitar el problema de pyogrio con URLs WFS directas
        resp = requests.get(url_with_params, timeout=60)
        resp.raise_for_status()
        gdf = gpd.read_file(io.BytesIO(resp.content))
    except Exception as exc:
        logger.error("Error al descargar la capa '%s': %s", type_name, exc)
        raise RuntimeError(
            f"No se pudo descargar la capa '{type_name}'. "
            f"Comprueba tu conexión o que el servicio WFS esté disponible.\n"
            f"Detalle: {exc}"
        ) from exc

    if use_cache:
        try:
            save_geo(gdf, params)
        except Exception as exc:
            logger.warning("No se pudo guardar en caché: %s", exc)

    return gdf


def _filter_by_provincia(gdf: gpd.GeoDataFrame, codigo_ine: str) -> gpd.GeoDataFrame:
    """
    Filtra un GeoDataFrame por el código INE de provincia.

    Busca automáticamente la columna de provincia en el GeoDataFrame
    (distintas capas usan distintos nombres de columna).
    """
    candidatas = [
        c for c in gdf.columns
        if any(k in c.lower() for k in ("cod_prov", "cpro", "provincia", "id_prov"))
    ]
    if not candidatas:
        logger.warning(
            "No se encontró columna de provincia en la capa. "
            "Se devuelven todos los datos sin filtrar."
        )
        return gdf

    col = candidatas[0]
    logger.debug("Filtrando por columna '%s' == '%s'", col, codigo_ine)
    filtered = gdf[gdf[col].astype(str).str.startswith(codigo_ine)]

    if filtered.empty:
        logger.warning(
            "El filtro por provincia no devolvió resultados. "
            "Verifica que la capa contiene datos para esa provincia."
        )
    return filtered


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def get_map(
    layer: str,
    provincia: Optional[str] = None,
    max_features: Optional[int] = None,
    crs: Optional[str] = None,
    use_cache: bool = True,
) -> gpd.GeoDataFrame:
    """
    Descarga una capa geoespacial de los DERA como GeoDataFrame.

    Parámetros
    ----------
    layer : str
        Alias de la capa. Ver ``list_layers()`` para los disponibles.
        Ejemplos: ``'municipios'``, ``'hospitales'``, ``'parques_naturales'``.
    provincia : str, opcional
        Nombre de la provincia andaluza para filtrar el resultado.
        Acepta variantes con/sin tildes.
        Ejemplos: ``'Málaga'``, ``'Sevilla'``, ``'malaga'``.
    max_features : int, opcional
        Límite máximo de entidades a descargar. Útil para pruebas rápidas.
    crs : str, opcional
        Sistema de referencia de coordenadas de salida.
        Por defecto ``'EPSG:4326'`` (WGS84, compatible con Folium/Leaflet).
        Ejemplo: ``'EPSG:25830'`` para el sistema oficial español.
    use_cache : bool
        Si True (por defecto), usa el caché local para evitar descargas
        repetidas.

    Devuelve
    --------
    geopandas.GeoDataFrame con la capa solicitada.

    Ejemplos
    --------
    >>> import andalucia_quickdata as aqd
    >>> mapa = aqd.get_map('municipios', provincia='Malaga')
    >>> mapa.shape
    (103, ...)
    """
    layer_key = layer.lower().strip()
    if layer_key not in CAPAS_DERA:
        available = ", ".join(sorted(CAPAS_DERA.keys()))
        raise ValueError(
            f"Capa '{layer}' no disponible.\n"
            f"Capas disponibles: {available}"
        )

    type_name = CAPAS_DERA[layer_key]
    gdf = _fetch_wfs(type_name, max_features=max_features, use_cache=use_cache)

    if provincia:
        codigo_ine, nombre = _resolve_provincia(provincia)
        logger.info("Filtrando por provincia: %s (INE: %s)", nombre, codigo_ine)
        gdf = _filter_by_provincia(gdf, codigo_ine)

    target_crs = crs or DEFAULT_CRS
    if gdf.crs and str(gdf.crs) != target_crs:
        gdf = gdf.to_crs(target_crs)

    logger.info("✓ Capa '%s' lista: %d entidades.", layer_key, len(gdf))
    return gdf


def list_layers() -> pd.DataFrame:
    """
    Devuelve un DataFrame con todas las capas disponibles en la librería.

    Devuelve
    --------
    pandas.DataFrame con columnas: alias, type_name, descripcion.

    Ejemplos
    --------
    >>> import andalucia_quickdata as aqd
    >>> aqd.list_layers()
    """
    records = [
        {
            "alias":       alias,
            "type_name":   type_name,
            "descripcion": CAPAS_DESCRIPCION.get(alias, ""),
        }
        for alias, type_name in CAPAS_DERA.items()
    ]
    return pd.DataFrame(records).sort_values("alias").reset_index(drop=True)


def get_layer_info(layer: str) -> dict:
    """
    Devuelve metadatos de una capa mediante una petición ``DescribeFeatureType``
    al GeoServer.

    Parámetros
    ----------
    layer : str
        Alias de la capa (ver ``list_layers()``).

    Devuelve
    --------
    dict con las claves: alias, type_name, descripcion, wfs_url.
    """
    layer_key = layer.lower().strip()
    if layer_key not in CAPAS_DERA:
        raise ValueError(f"Capa '{layer}' no encontrada.")

    type_name = CAPAS_DERA[layer_key]
    return {
        "alias":       layer_key,
        "type_name":   type_name,
        "descripcion": CAPAS_DESCRIPCION.get(layer_key, ""),
        "wfs_url":     (
            f"{WFS_BASE_URL}?service=WFS&version=2.0.0"
            f"&request=GetFeature&typeName={type_name}"
            f"&outputFormat=application/json"
        ),
    }
