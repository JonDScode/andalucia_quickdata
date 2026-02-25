"""
andalucia_quickdata
===================
Acceso ágil a datos espaciales y estadísticos de Andalucía.

Fuentes de datos:
  - DERA  : Datos Espaciales de Referencia de Andalucía (Junta de Andalucía)
  - SIMA  : Sistema de Información Multiterritorial de Andalucía (IECA)

Uso rápido
----------
>>> import andalucia_quickdata as aqd
>>>
>>> # Mapa de municipios de Málaga
>>> mapa = aqd.get_map('municipios', provincia='Malaga')
>>>
>>> # Renta media por municipio en Málaga
>>> stats = aqd.get_stats('renta_media', provincia='Malaga')
>>>
>>> # Unir mapa + estadísticas y visualizar
>>> merged = aqd.merge_geo_stats(mapa, stats)
>>> m = aqd.plot_choropleth(merged, column='renta_media',
...                         title='Renta media — Málaga')
>>> m  # Muestra el mapa interactivo en Jupyter
"""

from importlib.metadata import version, PackageNotFoundError

# ── Módulo geo ─────────────────────────────────────────────────────────────
from .geo import get_map, list_layers, get_layer_info

# ── Módulo stats ───────────────────────────────────────────────────────────
from .stats import get_stats, list_indicators, merge_geo_stats

# ── Módulo viz ─────────────────────────────────────────────────────────────
from .viz import plot_choropleth, plot_points, plot_bar, plot_scatter

# ── Caché ──────────────────────────────────────────────────────────────────
from .cache import clear_cache, cache_info

# ── Versión ────────────────────────────────────────────────────────────────
try:
    __version__ = version("andalucia-quickdata")
except PackageNotFoundError:
    __version__ = "0.1.0-dev"

__author__ = "Estudiantes Escuela Digital"
__license__ = "MIT"

__all__ = [
    # geo
    "get_map",
    "list_layers",
    "get_layer_info",
    # stats
    "get_stats",
    "list_indicators",
    "merge_geo_stats",
    # viz
    "plot_choropleth",
    "plot_points",
    "plot_bar",
    "plot_scatter",
    # cache
    "clear_cache",
    "cache_info",
    # meta
    "__version__",
]
