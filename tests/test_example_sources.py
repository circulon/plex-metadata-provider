"""
Integration tests for the example movie/show sources, using respx to mock
their upstream APIs.
"""
import importlib

import httpx
import pytest
import respx

from app import create_app
from app.client.base import SourceUnavailableError
from app.helper.config import TestConfig
from app.helper.constants import URL_PREFIX_MATCHES, URL_PREFIX_METADATA


def _client():
    app = create_app(TestConfig)
    app.testing = True
    return app.test_client()


FILM = {
    "id": "2baf70d1-42bb-4437-b551-e5fed5a87abe",
    "title": "Spirited Away",
    "description": "A girl wanders into a spirit world.",
    "director": "Hayao Miyazaki",
    "producer": "Toshio Suzuki",
    "release_date": "2001",
    "running_time": "125",
    "rt_score": "97",
    "image": "https://example.com/poster.jpg",
    "movie_banner": "https://example.com/banner.jpg",
}

SHOWS = [{"score": 10, "show": {
    "id": 1, "name": "Archer", "premiered": "2009-09-17",
    "summary": "<p>A spy comedy.</p>", "averageRuntime": 22,
    "image": {"original": "https://example.com/archer.jpg"},
    "genres": ["Comedy", "Action"],
    "network": {"name": "FXX"},
    "rating": {"average": 8.4},
    "externals": {"imdb": "tt1486217", "thetvdb": 110381},
}}]


def test_movie_match_round_trip():
    with respx.mock(assert_all_called=True) as mock:
        mock.get("https://ghibliapi.vercel.app/films").mock(return_value=httpx.Response(200, json=[FILM]))

        resp = _client().post(URL_PREFIX_MATCHES, json={"type": 1, "title": "Spirited Away"})

    assert resp.status_code == 200
    metadata = resp.get_json()["MediaContainer"]["Metadata"]
    assert len(metadata) == 1
    assert metadata[0]["title"] == "Spirited Away"
    assert metadata[0]["type"] == "movie"
    assert metadata[0]["ratingKey"] == FILM["id"]
    assert metadata[0]["guid"] == f"{TestConfig.PROVIDER_IDENTIFIER}://movie/{FILM['id']}"


def test_movie_full_metadata_round_trip():
    with respx.mock(assert_all_called=True) as mock:
        mock.get(f"https://ghibliapi.vercel.app/films/{FILM['id']}").mock(
            return_value=httpx.Response(200, json=FILM)
        )

        resp = _client().get(f"{URL_PREFIX_METADATA}/{FILM['id']}")

    assert resp.status_code == 200
    metadata = resp.get_json()["MediaContainer"]["Metadata"][0]
    assert metadata["studio"] == "Studio Ghibli"
    assert metadata["Director"] == [{"tag": "Hayao Miyazaki", "role": "Director"}]
    assert metadata["duration"] == 125 * 60_000
    assert metadata["year"] == 2001


def test_show_match_round_trip():
    with respx.mock(assert_all_called=True) as mock:
        mock.get("https://api.tvmaze.com/search/shows", params={"q": "archer"}).mock(
            return_value=httpx.Response(200, json=SHOWS)
        )

        resp = _client().post(URL_PREFIX_MATCHES, json={"type": 2, "title": "archer"})

    assert resp.status_code == 200
    metadata = resp.get_json()["MediaContainer"]["Metadata"]
    assert len(metadata) == 1
    assert metadata[0]["title"] == "Archer"
    assert metadata[0]["type"] == "show"
    assert metadata[0]["guid"] == f"{TestConfig.PROVIDER_IDENTIFIER}://show/1"


def test_movie_type_request_does_not_hit_show_source():
    """A movie-typed request should only call the movie category's source."""
    with respx.mock(assert_all_called=False) as mock:
        movie_route = mock.get("https://ghibliapi.vercel.app/films").mock(
            return_value=httpx.Response(200, json=[FILM])
        )
        show_route = mock.get("https://api.tvmaze.com/search/shows").mock(
            return_value=httpx.Response(200, json=[])
        )

        resp = _client().post(URL_PREFIX_MATCHES, json={"type": 1, "title": "Spirited Away"})

    assert resp.status_code == 200
    assert movie_route.called
    assert not show_route.called


def test_provider_advertises_movie_and_show():
    # TestConfig enables movie(1) and show(2); everything else is off.
    types = {t["type"] for t in _client().get("/").get_json()["MediaProvider"]["Types"]}
    assert types == {1, 2}


def test_enabling_music_advertises_it_with_a_warning(caplog):
    import logging

    class WithArtists(TestConfig):
        ENABLE_ARTIST_SOURCES = True

    with caplog.at_level(logging.WARNING):
        app = create_app(WithArtists)
    types = {t["type"] for t in app.test_client().get("/").get_json()["MediaProvider"]["Types"]}
    assert types == {1, 2, 8}
    assert "doesn't document support" in caplog.text


# ----------------------------------------------------------------------
# get_entry: only a real "not found" is None; outages raise
# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    ("category", "module_name", "base_url", "path"),
    [
        ("movie", "example_movie", "https://ghibliapi.vercel.app", "/films/x"),
        ("show", "example_show", "https://api.tvmaze.com", "/shows/x"),
        ("artist", "example_artist", "https://musicbrainz.org/ws/2", "/artist/x"),
    ],
)
def test_get_entry_404_is_none_but_outage_raises(category, module_name, base_url, path):
    module = importlib.import_module(f"app.client.source.{category}.{module_name}")
    source = getattr(module, "".join(part.title() for part in module_name.split("_")))()
    with respx.mock(base_url=base_url, assert_all_called=False) as router:
        route = router.get(url__regex=rf"{path}.*")
        route.respond(404)
        assert source.get_entry("x") is None
        route.respond(503)
        with pytest.raises(SourceUnavailableError):
            source.get_entry("x")
        route.mock(side_effect=httpx.ConnectTimeout("slow"))
        with pytest.raises(SourceUnavailableError):
            source.get_entry("x")
