"""
tests/test_geo.py
=================
Tests unitarios para el módulo geo (WFS Wrapper).

Estrategia: se mockean las llamadas de red con 'responses' y ficheros
GeoJSON de muestra para que los tests puedan correr offline (CI/CD).
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import mapping, Polygon

from andalucia_quickdata.geo import get_layer_info, get_map, list_layers
from andalucia_quickdata.constants import CAPAS_DERA, PROVINCIAS_INE


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _make_sample_gdf(cod_prov: str = "29") -> gpd.GeoDataFrame:
    """Crea un GeoDataFrame sintético con 3 municipios."""
    data = {
        "codigo_ine": [f"{cod_prov}001", f"{cod_prov}002", f"{cod_prov}003"],
        "nombre":     ["Municipio A", "Municipio B", "Municipio C"],
        "cod_prov":   [cod_prov, cod_prov, cod_prov],
        "geometry":   [
            Polygon([(0, 0), (1, 0), (1, 1), (0, 1)]),
            Polygon([(1, 0), (2, 0), (2, 1), (1, 1)]),
            Polygon([(2, 0), (3, 0), (3, 1), (2, 1)]),
        ],
    }
    return gpd.GeoDataFrame(data, crs="EPSG:4326")


# ---------------------------------------------------------------------------
# test_list_layers
# ---------------------------------------------------------------------------

def test_list_layers_returns_dataframe():
    df = list_layers()
    assert isinstance(df, pd.DataFrame)
    assert "alias" in df.columns
    assert "type_name" in df.columns
    assert "descripcion" in df.columns
    assert len(df) == len(CAPAS_DERA)


def test_list_layers_contains_municipios():
    df = list_layers()
    assert "municipios" in df["alias"].values


def test_list_layers_no_empty_type_names():
    df = list_layers()
    assert df["type_name"].notna().all()
    assert (df["type_name"] != "").all()


# ---------------------------------------------------------------------------
# test_get_layer_info
# ---------------------------------------------------------------------------

def test_get_layer_info_valid():
    info = get_layer_info("municipios")
    assert info["alias"] == "municipios"
    assert "wfs_url" in info
    assert "DERA:g01_municipio" in info["type_name"]


def test_get_layer_info_invalid():
    with pytest.raises(ValueError, match="no encontrada"):
        get_layer_info("capa_que_no_existe")


# ---------------------------------------------------------------------------
# test_get_map (con mocks)
# ---------------------------------------------------------------------------

@patch("andalucia_quickdata.geo._fetch_wfs")
def test_get_map_returns_geodataframe(mock_fetch):
    mock_fetch.return_value = _make_sample_gdf()
    result = get_map("municipios", use_cache=False)
    assert isinstance(result, gpd.GeoDataFrame)
    assert len(result) == 3


@patch("andalucia_quickdata.geo._fetch_wfs")
def test_get_map_filters_by_provincia(mock_fetch):
    # GDF con municipios de dos provincias
    gdf_29 = _make_sample_gdf("29")
    gdf_41 = _make_sample_gdf("41")
    import pandas as pd
    combined = gpd.GeoDataFrame(
        pd.concat([gdf_29, gdf_41], ignore_index=True),
        crs="EPSG:4326",
    )
    mock_fetch.return_value = combined

    result = get_map("municipios", provincia="Malaga", use_cache=False)
    # Solo deben quedar los de Málaga (cod_prov = 29)
    assert all(result["cod_prov"] == "29")
    assert len(result) == 3


@patch("andalucia_quickdata.geo._fetch_wfs")
def test_get_map_invalid_layer(mock_fetch):
    with pytest.raises(ValueError, match="Capa.*no disponible"):
        get_map("capa_inventada", use_cache=False)


@patch("andalucia_quickdata.geo._fetch_wfs")
def test_get_map_invalid_provincia(mock_fetch):
    mock_fetch.return_value = _make_sample_gdf()
    with pytest.raises(ValueError, match="Provincia.*no reconocida"):
        get_map("municipios", provincia="Tokio", use_cache=False)


@patch("andalucia_quickdata.geo._fetch_wfs")
def test_get_map_province_aliases(mock_fetch):
    """'malaga', 'Málaga', 'MALAGA' deben ser equivalentes."""
    mock_fetch.return_value = _make_sample_gdf("29")
    for alias in ["malaga", "Málaga", "MALAGA", "málaga"]:
        result = get_map("municipios", provincia=alias, use_cache=False)
        assert isinstance(result, gpd.GeoDataFrame)


@patch("andalucia_quickdata.geo._fetch_wfs")
def test_get_map_crs_conversion(mock_fetch):
    """La capa devuelta debe respetar el CRS pedido."""
    gdf = _make_sample_gdf()
    mock_fetch.return_value = gdf
    result = get_map("municipios", crs="EPSG:25830", use_cache=False)
    assert result.crs.to_epsg() == 25830


# ---------------------------------------------------------------------------
# test_provincias_ine
# ---------------------------------------------------------------------------

def test_all_8_provincias_in_ine():
    assert len(PROVINCIAS_INE) == 8


def test_provincia_codes_are_2_digits():
    for code in PROVINCIAS_INE:
        assert len(code) == 2 and code.isdigit(), f"Código inválido: {code}"
