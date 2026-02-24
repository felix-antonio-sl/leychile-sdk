"""Tests para la cache SQLite."""

import tempfile
from pathlib import Path

from leychile.cache import NormaCache


class TestNormaCache:
    def test_set_and_get(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = NormaCache(cache_dir=Path(tmpdir), ttl=3600)
            cache.set("test_key", "test_data")
            assert cache.get("test_key") == "test_data"

    def test_get_nonexistent(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = NormaCache(cache_dir=Path(tmpdir), ttl=3600)
            assert cache.get("nonexistent") is None

    def test_expired_entry(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = NormaCache(cache_dir=Path(tmpdir), ttl=0)
            # ttl=0 desactiva el cache
            cache.set("key", "data")
            assert cache.get("key") is None

    def test_clear(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = NormaCache(cache_dir=Path(tmpdir), ttl=3600)
            cache.set("k1", "v1")
            cache.set("k2", "v2")
            cache.clear()
            assert cache.get("k1") is None
            assert cache.get("k2") is None

    def test_make_key(self) -> None:
        assert NormaCache.make_key(id_norma=123) == "norma:123"
        assert NormaCache.make_key(id_ley=456) == "ley:456"
        assert NormaCache.make_key(id_norma=123, notas_pie=True) == "norma:123:notas"

    def test_disabled_cache(self) -> None:
        cache = NormaCache(ttl=0)
        cache.set("key", "data")
        assert cache.get("key") is None
        cache.clear()  # no debería fallar
