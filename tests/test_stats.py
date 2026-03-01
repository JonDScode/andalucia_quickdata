"""
tests/test_stats.py
===================
Tests unitarios para el módulo stats (scraping fichas HTML del SIMA).
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
import geopandas as gpd
from shapely.geometry import Polygon

from andalucia_quickdata.stats import get_stats, list_indicators, merge_geo_stats, _clean_numeric_column
from andalucia_quickdata.constants import INDICADORES_SIMA


# ---------------------------------------------------------------------------
# HTML sintético que simula una ficha SIMA municipal
# ---------------------------------------------------------------------------

SAMPLE_HTML = """
<html><body>
<table class="datos" summary="Población">
  <tr><th>Indicador</th><th>Valor</th></tr>
  <tr><td>Población total</td><td>15.234</td></tr>
</table>
<table class="datos" summary="Territorio">
  <tr><th>Indicador</th><th>Valor</th></tr>
  <tr><td>Extensión superficial (Km2)</td><td>125,4</td></tr>
</table>
<table class="datos" summary="Economía">
  <tr><th>Indicador</th><th>Valor</th></tr>
  <tr><td>Paro registrado</td><td>432</td></tr>
  <tr><td>Total de establecimientos</td><td>1.020</td></tr>
  <tr><td>Renta</td><td>18.500</td></tr>
</table>
</body></html>
"""


def _mock_resp(html: str = SAMPLE_HTML, status: int = 200) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status
    resp.text = html
    resp.encoding = "utf-8"
    resp.raise_for_status = MagicMock()
    return resp


# ---------------------------------------------------------------------------
# list_indicators
# ---------------------------------------------------------------------------

def test_list_indicators_returns_dataframe():
    df = list_indicators()
    assert isinstance(df, pd.DataFrame)
    assert set(["indicator", "descripcion"]).issubset(df.columns)
    assert len(df) == len(INDICADORES_SIMA)


def test_list_indicators_contains_known_indicators():
    df = list_indicators()
    assert "poblacion_total" in df["indicator"].values
    assert "renta_media" in df["indicator"].values


# ---------------------------------------------------------------------------
# get_stats
# ---------------------------------------------------------------------------

@patch("andalucia_quickdata.stats.requests.Session")
@patch("andalucia_quickdata.stats.load_df", return_value=None)
@patch("andalucia_quickdata.stats.save_df")
@patch("andalucia_quickdata.stats._MUNICIPIOS_INE", {"29001": "Marbella", "29002": "Málaga"})
def test_get_stats_returns_dataframe(mock_save, mock_load, mock_session_cls):
    session_instance = MagicMock()
    session_instance.get.return_value = _mock_resp()
    mock_session_cls.return_value = session_instance

    df = get_stats("poblacion_total", use_cache=False)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2


@patch("andalucia_quickdata.stats.requests.Session")
@patch("andalucia_quickdata.stats.load_df", return_value=None)
@patch("andalucia_quickdata.stats.save_df")
@patch("andalucia_quickdata.stats._MUNICIPIOS_INE", {"29001": "Marbella", "41001": "Sevilla"})
def test_get_stats_filter_provincia(mock_save, mock_load, mock_session_cls):
    session_instance = MagicMock()
    session_instance.get.return_value = _mock_resp()
    mock_session_cls.return_value = session_instance

    df = get_stats("poblacion_total", provincia="29", use_cache=False)
    assert all(df["codigo_ine"].str.startswith("29"))
    assert len(df) == 1


def test_get_stats_invalid_indicator():
    with pytest.raises(ValueError, match="Indicador.*no disponible"):
        get_stats("indicador_inventado")


# ---------------------------------------------------------------------------
# _clean_numeric_column
# ---------------------------------------------------------------------------

def test_clean_numeric_column_spanish_format():
    series = pd.Series(["18.500", "21.300,50", "  15 800 ", "n/d"])
    result = _clean_numeric_column(series)
    assert result.dtype == float
    assert result[0] == pytest.approx(18500.0)
    assert result[1] == pytest.approx(21300.50)
    assert result[2] == pytest.approx(15800.0)
    assert pd.isna(result[3])


# ---------------------------------------------------------------------------
# merge_geo_stats
# ---------------------------------------------------------------------------

def test_merge_geo_stats_basic():
    gdf = gpd.GeoDataFrame(
        {
            "codigo_ine": ["29001", "29002", "29003"],
            "nombre": ["A", "B", "C"],
            "geometry": [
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
            "poblacion_total": [15000.0, 22000.0, 8500.0],
        }
    )
    merged = merge_geo_stats(gdf, stats_df)
    assert isinstance(merged, gpd.GeoDataFrame)
    assert "poblacion_total" in merged.columns
    assert len(merged) == 3
