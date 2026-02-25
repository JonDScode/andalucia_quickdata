"""
cache.py
========
Sistema de "Smart Cache" para andalucia-quickdata.

Guarda en disco los GeoDataFrames y DataFrames descargados durante la sesión
para evitar llamadas repetidas a la red.  El caché se almacena en una carpeta
oculta  .aqd_cache/  dentro del directorio de trabajo del usuario.

Estrategia:
  - Clave de caché = hash MD5 de los parámetros de la petición.
  - Formato de almacenamiento:
      · GeoDataFrames  →  GeoPackage  (.gpkg)
      · DataFrames     →  Parquet     (.parquet)
  - Expiración configurable (por defecto 24 horas).
"""

from __future__ import annotations

import hashlib
import json
import logging
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Helpers de ruta
# ---------------------------------------------------------------------------

def _get_cache_dir(cache_dir: str | Path | None = None) -> Path:
    """Devuelve (y crea si no existe) el directorio de caché."""
    from .constants import CACHE_DIR_NAME
    root = Path(cache_dir) if cache_dir else Path.cwd() / CACHE_DIR_NAME
    root.mkdir(parents=True, exist_ok=True)
    return root


def _make_key(params: dict[str, Any]) -> str:
    """Genera una clave única (MD5) a partir de un diccionario de parámetros."""
    raw = json.dumps(params, sort_keys=True, default=str)
    return hashlib.md5(raw.encode()).hexdigest()


def _meta_path(cache_dir: Path, key: str) -> Path:
    return cache_dir / f"{key}.meta.json"


def _is_valid(meta_path: Path, expiry_hours: float) -> bool:
    """Comprueba que el fichero de caché no haya caducado."""
    if not meta_path.exists():
        return False
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    saved_at = datetime.fromisoformat(meta["saved_at"])
    return datetime.utcnow() - saved_at < timedelta(hours=expiry_hours)


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def load_geo(params: dict[str, Any],
             cache_dir: str | Path | None = None,
             expiry_hours: float | None = None) -> Any | None:
    """
    Intenta cargar un GeoDataFrame desde el caché.

    Parámetros
    ----------
    params : dict
        Los mismos parámetros que se usarían para la petición WFS.
    cache_dir : str | Path | None
        Ruta personalizada para el caché. Si es None usa .aqd_cache/.
    expiry_hours : float | None
        Horas de validez. Si es None usa CACHE_EXPIRY_HOURS.

    Devuelve
    --------
    GeoDataFrame si el caché es válido, None en caso contrario.
    """
    import geopandas as gpd
    from .constants import CACHE_EXPIRY_HOURS

    expiry = expiry_hours if expiry_hours is not None else CACHE_EXPIRY_HOURS
    root = _get_cache_dir(cache_dir)
    key  = _make_key(params)
    meta = _meta_path(root, key)
    data = root / f"{key}.gpkg"

    if data.exists() and _is_valid(meta, expiry):
        logger.debug("Cache HIT (geo): %s", key)
        return gpd.read_file(data)

    logger.debug("Cache MISS (geo): %s", key)
    return None


def save_geo(gdf: Any,
             params: dict[str, Any],
             cache_dir: str | Path | None = None) -> None:
    """Guarda un GeoDataFrame en el caché."""
    root = _get_cache_dir(cache_dir)
    key  = _make_key(params)
    meta = _meta_path(root, key)
    data = root / f"{key}.gpkg"

    gdf.to_file(data, driver="GPKG")
    meta.write_text(
        json.dumps({"saved_at": datetime.utcnow().isoformat(), "params": params},
                   default=str),
        encoding="utf-8",
    )
    logger.debug("Cache SAVE (geo): %s", key)


def load_df(params: dict[str, Any],
            cache_dir: str | Path | None = None,
            expiry_hours: float | None = None) -> Any | None:
    """
    Intenta cargar un DataFrame desde el caché.

    Devuelve
    --------
    DataFrame si el caché es válido, None en caso contrario.
    """
    import pandas as pd
    from .constants import CACHE_EXPIRY_HOURS

    expiry = expiry_hours if expiry_hours is not None else CACHE_EXPIRY_HOURS
    root = _get_cache_dir(cache_dir)
    key  = _make_key(params)
    meta = _meta_path(root, key)
    data = root / f"{key}.parquet"

    if data.exists() and _is_valid(meta, expiry):
        logger.debug("Cache HIT (df): %s", key)
        return pd.read_parquet(data)

    logger.debug("Cache MISS (df): %s", key)
    return None


def save_df(df: Any,
            params: dict[str, Any],
            cache_dir: str | Path | None = None) -> None:
    """Guarda un DataFrame en el caché."""
    root = _get_cache_dir(cache_dir)
    key  = _make_key(params)
    meta = _meta_path(root, key)
    data = root / f"{key}.parquet"

    df.to_parquet(data, index=False)
    meta.write_text(
        json.dumps({"saved_at": datetime.utcnow().isoformat(), "params": params},
                   default=str),
        encoding="utf-8",
    )
    logger.debug("Cache SAVE (df): %s", key)


def clear_cache(cache_dir: str | Path | None = None) -> int:
    """
    Elimina todos los ficheros del caché.

    Devuelve
    --------
    int : número de ficheros eliminados.
    """
    root = _get_cache_dir(cache_dir)
    files = list(root.iterdir())
    shutil.rmtree(root)
    root.mkdir(parents=True, exist_ok=True)
    logger.info("Caché limpiado: %d ficheros eliminados.", len(files))
    return len(files)


def cache_info(cache_dir: str | Path | None = None) -> dict[str, Any]:
    """
    Devuelve un resumen del estado del caché.

    Devuelve
    --------
    dict con claves: path, num_entries, size_mb
    """
    root = _get_cache_dir(cache_dir)
    data_files = [f for f in root.iterdir() if not f.name.endswith(".meta.json")]
    total_bytes = sum(f.stat().st_size for f in data_files if f.is_file())
    return {
        "path":       str(root),
        "num_entries": len(data_files),
        "size_mb":    round(total_bytes / 1_048_576, 2),
    }
