"""
tests/test_cache.py
===================
Tests del sistema de caché inteligente.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

from andalucia_quickdata.cache import (
    _make_key,
    _is_valid,
    _meta_path,
    _get_cache_dir,
    cache_info,
    clear_cache,
    load_df,
    save_df,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def tmp_cache(tmp_path):
    """Devuelve una ruta temporal para usar como caché en tests."""
    return tmp_path / ".test_cache"


@pytest.fixture
def sample_df():
    return pd.DataFrame(
        {"codigo_ine": ["29001", "29002"], "valor": [100.0, 200.0]}
    )


@pytest.fixture
def sample_params():
    return {"indicator": "renta_media", "url": "http://ejemplo.com/datos.csv"}


# ---------------------------------------------------------------------------
# Tests de utilidades internas
# ---------------------------------------------------------------------------

def test_make_key_is_deterministic(sample_params):
    key1 = _make_key(sample_params)
    key2 = _make_key(sample_params)
    assert key1 == key2


def test_make_key_differs_for_different_params():
    key1 = _make_key({"a": 1})
    key2 = _make_key({"a": 2})
    assert key1 != key2


def test_make_key_is_md5_hex(sample_params):
    key = _make_key(sample_params)
    assert len(key) == 32
    assert all(c in "0123456789abcdef" for c in key)


def test_get_cache_dir_creates_folder(tmp_cache):
    result = _get_cache_dir(tmp_cache)
    assert result.exists()
    assert result.is_dir()


def test_is_valid_missing_file(tmp_path):
    meta = tmp_path / "nope.meta.json"
    assert not _is_valid(meta, expiry_hours=24)


def test_is_valid_fresh_file(tmp_path):
    meta = tmp_path / "fresh.meta.json"
    meta.write_text(
        json.dumps({"saved_at": datetime.utcnow().isoformat()}),
        encoding="utf-8",
    )
    assert _is_valid(meta, expiry_hours=24)


def test_is_valid_expired_file(tmp_path):
    meta = tmp_path / "old.meta.json"
    old_time = datetime.utcnow() - timedelta(hours=25)
    meta.write_text(
        json.dumps({"saved_at": old_time.isoformat()}),
        encoding="utf-8",
    )
    assert not _is_valid(meta, expiry_hours=24)


# ---------------------------------------------------------------------------
# Tests de save_df / load_df
# ---------------------------------------------------------------------------

def test_save_and_load_df(tmp_cache, sample_df, sample_params):
    save_df(sample_df, sample_params, cache_dir=tmp_cache)
    loaded = load_df(sample_params, cache_dir=tmp_cache, expiry_hours=24)
    assert loaded is not None
    assert list(loaded.columns) == list(sample_df.columns)
    assert len(loaded) == len(sample_df)


def test_load_df_returns_none_when_expired(tmp_cache, sample_df, sample_params):
    save_df(sample_df, sample_params, cache_dir=tmp_cache)
    # Caché expirado inmediatamente
    loaded = load_df(sample_params, cache_dir=tmp_cache, expiry_hours=0)
    assert loaded is None


def test_load_df_returns_none_when_missing(tmp_cache, sample_params):
    loaded = load_df(sample_params, cache_dir=tmp_cache)
    assert loaded is None


# ---------------------------------------------------------------------------
# Tests de cache_info / clear_cache
# ---------------------------------------------------------------------------

def test_cache_info_empty(tmp_cache):
    info = cache_info(cache_dir=tmp_cache)
    assert info["num_entries"] == 0
    assert info["size_mb"] == 0.0


def test_cache_info_after_save(tmp_cache, sample_df, sample_params):
    save_df(sample_df, sample_params, cache_dir=tmp_cache)
    info = cache_info(cache_dir=tmp_cache)
    # num_entries counts data files (parquet) only — meta.json files are excluded
    assert info["num_entries"] >= 1
    # size_mb puede ser 0 en parquets muy pequeños; comprobamos que la clave existe
    assert "size_mb" in info
    assert isinstance(info["size_mb"], float)


def test_clear_cache(tmp_cache, sample_df, sample_params):
    save_df(sample_df, sample_params, cache_dir=tmp_cache)
    n = clear_cache(cache_dir=tmp_cache)
    assert n > 0
    info = cache_info(cache_dir=tmp_cache)
    assert info["num_entries"] == 0
