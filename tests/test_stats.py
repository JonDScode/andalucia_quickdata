"""
tests/test_stats.py
===================
Tests unitarios para el módulo stats (SIMA Wrapper).
"""

from __future__ import annotations

import io
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from andalucia_quickdata.stats import get_stats, list_indicators, merge_geo_stats
from andalucia_quickdata.constants import INDICADORES_SIMA


# ---------------------------------------------------------------------------
# Fixtures: CSV sintético al estilo SIMA (sep=";", encoding latin-1)
# ---------------------------------------------------------------------------

SAMPLE_CSV = """COD_MUN;NOMBRE;RENTA_MEDIA;AÑO
29001;Municipio A;18.500;2022
29002;Municipio B;21.300;2022
29003;Municipio C;15.800;2022
41001;Municipio D;17.200;2022
41002;Municipio E;22.100;2022
"""


def _mock_response(text: str = SAMPLE_CSV, status: int = 200):
    """Crea un objeto mock que simula requests.Response."""
    resp = MagicMock()
    resp.status_code = status
    resp.text = text
    resp.apparent_encoding = "latin-1"
    resp.raise_for_status = MagicMock()
    return resp


# ---------------------------------------------------------------------------
# test_list_indicators
# ---------------------------------------------------------------------------

def test_list_indicators_returns_dataframe():
    df = list_indicators()
    assert isinstance(df, pd.DataFrame)
    assert "indicator" in df.columns
    assert "descripcion" in df.columns
    assert len(df) == len(INDICADORES_SIMA)


def test_list_indicators_contains_renta_media():
    df = list_indicators()
    assert "renta_media" in df["indicator"].values


# ---------------------------------------------------------------------------
# test_get_stats (con mocks)
# ---------------------------------------------------------------------------

@patch("andalucia_quickdata.stats.requests.get")
@patch("andalucia_quickdata.stats.load_df", return_value=None)
@patch("andalucia_quickdata.stats.save_df")
def test_get_stats_returns_dataframe(mock_save, mock_load, mock_get):
    mock_get.return_value = _mock_response()
    df = get_stats("renta_media", use_cache=False)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 5


@patch("andalucia_quickdata.stats.requests.get")
@patch("andalucia_quickdata.stats.load_df", return_value=None)
@patch("andalucia_quickdata.stats.save_df")
def test_get_stats_filter_provincia(mock_save, mock_load, mock_get):
    mock_get.return_value = _mock_response()
    df = get_stats("renta_media", provincia="Malaga", use_cache=False)
    # Solo municipios que empiezan por '29'
    assert all(df["codigo_ine"].str.startswith("29"))
    assert len(df) == 3


@patch("andalucia_quickdata.stats.requests.get")
@patch("andalucia_quickdata.stats.load_df", return_value=None)
@patch("andalucia_quickdata.stats.save_df")
def test_get_stats_filter_year(mock_save, mock_load, mock_get):
    mock_get.return_value = _mock_response()
    df = get_stats("renta_media", year=2022, use_cache=False)
    assert len(df) == 5  # todos son de 2022 en el CSV de prueba


def test_get_stats_invalid_indicator():
    with pytest.raises(ValueError, match="Indicador.*no disponible"):
        get_stats("indicador_inventado")


# ---------------------------------------------------------------------------
# test_merge_geo_stats
# ---------------------------------------------------------------------------

def test_merge_geo_stats():
    try:
        import geopandas as gpd
        from shapely.geometry import Polygon
    except ImportError:
        pytest.skip("geopandas no instalado")

    gdf = gpd.GeoDataFrame(
        {
            "codigo_ine": ["29001", "29002", "29003"],
            "nombre":     ["Municipio A", "Municipio B", "Municipio C"],
            "geometry":   [
                Polygon([(0, 0), (1, 0), (1, 1)]),
                Polygon([(1, 0), (2, 0), (2, 1)]),
                Polygon([(2, 0), (3, 0), (3, 1)]),
            ],
        },
        crs="EPSG:4326",
    )
    stats_df = pd.DataFrame(
        {
            "codigo_ine": ["29001", "29002", "29003"],
            "renta_media": [18500.0, 21300.0, 15800.0],
        }
    )
    merged = merge_geo_stats(gdf, stats_df)
    assert isinstance(merged, gpd.GeoDataFrame)
    assert "renta_media" in merged.columns
    assert len(merged) == 3


# ---------------------------------------------------------------------------
# test_clean_numeric_column (función interna)
# ---------------------------------------------------------------------------

def test_clean_numeric_column():
    from andalucia_quickdata.stats import _clean_numeric_column

    series = pd.Series(["18.500", "21.300,50", "  15 800 ", "n/d"])
    result = _clean_numeric_column(series)
    assert result.dtype == float
    assert result[0] == pytest.approx(18500.0)
    assert pd.isna(result[3])  # "n/d" debe convertirse a NaN
