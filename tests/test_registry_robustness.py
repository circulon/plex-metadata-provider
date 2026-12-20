"""Robustness of source discovery, caching keys and match handling of bad source data."""
import logging
import sys

import pytest

from app.client import registry
from app.client.base import SourceMetadata, SourceUnavailableError
from app.client.caching import CachingSourceClient
from app.helper.config import TestConfig
from app.helper.config_base import ConfigError, load_config
from app.helper.mapper import Mapper
from app.service.match import MatchService, MatchThresholds
from app.service.metadata import MetadataService, NotFoundError
from app.service.search import SearchService
from app.util.ttl_cache import TTLCache


def _movie(upstream_id, title="Alien"):
    return SourceMetadata(upstream_id=upstream_id, title=title, metadata_type="movie")


class _Source:
    def __init__(self, name, results=None, error=None, entry=None):
        self.name = name
        self.results = results or []
        self.error = error
        self.entry = entry

    def search(self, query, ignore_score, skip=0, genre=None):
        if self.error:
            raise self.error
        return list(self.results)

    def get_entry(self, rating_key):
        if self.error:
            raise self.error
        return self.entry


def _match_service(*sources):
    mapper = Mapper(scheme="tv.plex.agents.custom.test")
    search = SearchService(clients=list(sources))
    return MatchService(
        search_by_category={"movie": search}, mapper=mapper, thresholds=MatchThresholds(85, 65)
    )


def _match(service, **body):
    return service.match({"type": 1, "title": "Alien", **body})["Metadata"]


# ----------------------------------------------------------------------
# Cache keys carry the category
# ----------------------------------------------------------------------
def test_same_named_sources_in_different_categories_do_not_share_cache_entries():
    search_cache, entry_cache = TTLCache(100, 60), TTLCache(100, 60)
    movie = CachingSourceClient(_Source("dual", [_movie("m1")]), search_cache, entry_cache, category="movie")
    show = CachingSourceClient(_Source("dual", [_movie("s1")]), search_cache, entry_cache, category="show")
    assert movie.search("Alien", 0)[0].upstream_id == "m1"
    assert show.search("Alien", 0)[0].upstream_id == "s1"


# ----------------------------------------------------------------------
# Registry discovery and building
# ----------------------------------------------------------------------
def test_duplicate_source_name_across_categories_is_rejected():
    d = registry._DiscoveredSource(cls=object, config_cls=None)
    with pytest.raises(ConfigError, match="dual"):
        registry._check_unique_names({"movie": {"dual": d}, "show": {"dual": d}})


def test_real_source_names_are_unique_across_categories():
    registry._check_unique_names(registry._SOURCE_CLASSES)  # must not raise


def test_module_that_fails_to_import_is_skipped_not_fatal(tmp_path, monkeypatch, caplog):
    (tmp_path / "broken_one.py").write_text("raise RuntimeError('boom')\n")
    package = sys.modules["app.client.source.movie"]
    monkeypatch.setattr(package, "__path__", [*package.__path__, str(tmp_path)])
    monkeypatch.setattr(registry, "_BROKEN_SOURCES", {})
    with caplog.at_level(logging.ERROR):
        found = registry._discover_source_classes("movie")
    assert "example_movie" in found
    assert "broken_one" not in found
    assert ("movie", "broken_one") in registry._BROKEN_SOURCES
    assert "broken_one" in caplog.text


def _config(**over):
    config = {}
    load_config(config, type("C", (TestConfig,), over), registry.source_setting_defaults())
    config["SEARCH_CACHE_MAX_SIZE"] = config["ENTRY_CACHE_MAX_SIZE"] = 10
    return config


def _build(config):
    return registry.build_enabled_clients(config, "movie", TTLCache(10, 60), TTLCache(10, 60))


def test_listing_a_source_that_failed_to_import_is_a_config_error(monkeypatch):
    monkeypatch.setitem(registry._BROKEN_SOURCES, ("movie", "broken_one"), "RuntimeError: boom")
    with pytest.raises(ConfigError, match="broken_one.*boom"):
        _build(_config(MOVIE_SOURCES=["broken_one"]))


def test_unlisted_broken_source_does_not_affect_startup(monkeypatch):
    monkeypatch.setitem(registry._BROKEN_SOURCES, ("movie", "broken_one"), "RuntimeError: boom")
    assert [c.name for c in _build(_config())] == ["example_movie"]


def test_construction_failure_is_a_config_error(monkeypatch):
    class NeedsArg:
        name = "needs_arg"

        def __init__(self, required):
            pass

    monkeypatch.setitem(
        registry._SOURCE_CLASSES["movie"], "needs_arg", registry._DiscoveredSource(cls=NeedsArg, config_cls=None)
    )
    with pytest.raises(ConfigError, match="needs_arg"):
        _build(_config(MOVIE_SOURCES=["needs_arg"]))


def test_duplicate_name_in_sources_list_is_used_once_with_a_warning(caplog):
    with caplog.at_level(logging.WARNING):
        clients = _build(_config(MOVIE_SOURCES=["example_movie", "example_movie"]))
    assert [c.name for c in clients] == ["example_movie"]
    assert "more than once" in caplog.text


# ----------------------------------------------------------------------
# Match handling of bad source data
# ----------------------------------------------------------------------
def test_result_with_invalid_id_is_skipped_not_a_500(caplog):
    service = _match_service(_Source("s", [_movie("bad id/x"), _movie("ok1")]))
    with caplog.at_level(logging.ERROR):
        items = _match(service)
    assert [m["ratingKey"] for m in items] == ["ok1"]
    assert "invalid id" in caplog.text


def test_result_with_empty_id_is_skipped():
    service = _match_service(_Source("s", [_movie(""), _movie("ok1")]))
    assert [m["ratingKey"] for m in _match(service)] == ["ok1"]


def test_duplicate_ids_do_not_make_an_automatic_match_ambiguous():
    service = _match_service(_Source("s", [_movie("a1"), _movie("a1")]))
    assert [m["ratingKey"] for m in _match(service)] == ["a1"]


def test_unexpected_error_in_one_source_falls_back_to_the_next():
    service = _match_service(_Source("bad", error=KeyError("id")), _Source("good", [_movie("g1")]))
    assert [m["ratingKey"] for m in _match(service)] == ["g1"]


def test_unexpected_error_in_the_last_source_is_unavailable_not_a_crash():
    service = _match_service(_Source("bad", error=KeyError("id")))
    with pytest.raises(SourceUnavailableError):
        _match(service)


def test_entry_with_invalid_id_is_not_found():
    search = SearchService(clients=[_Source("s", entry=_movie("bad id/x"))])
    service = MetadataService(search=search, mapper=Mapper(scheme="tv.plex.agents.custom.test"))
    with pytest.raises(NotFoundError):
        service.get_metadata("whatever")


def test_unexpected_error_in_entry_lookup_falls_back():
    search = SearchService(clients=[_Source("bad", error=KeyError("id")), _Source("good", entry=_movie("g1"))])
    assert search.get_entry("g1").upstream_id == "g1"
