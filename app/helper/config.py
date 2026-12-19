"""
This provider's settings. Only set what differs from BaseConfig
(app/helper/config_base.py), which also explains how env vars override
these.
"""
from app.helper.config_base import BaseConfig, BaseTestConfig


class Config(BaseConfig):
    # --- Provider identity -------------------------------------------------
    PROVIDER_IDENTIFIER = "tv.plex.agents.custom.yourname.template"
    PROVIDER_TITLE = "Metadata Provider Template"
    PROVIDER_USER_AGENT_NAME = "MetadataProviderTemplate"  # -> "MetadataProviderTemplate/<x.y>"

    # --- Metadata sources: enable/disable + search order, per category -----
    # Movies
    ENABLE_MOVIE_SOURCES = True
    MOVIE_SOURCES = ["example_movie"]

    # TV Shows
    ENABLE_SHOW_SOURCES = False
    SHOW_SOURCES = ["example_show"]
    ENABLE_SEASON_SOURCES = False
    SEASON_SOURCES: list[str] = []
    ENABLE_EPISODE_SOURCES = False
    EPISODE_SOURCES: list[str] = []

    # Music - Plex's custom-provider API doesn't document these types yet;
    # enabling one advertises it anyway (with a startup warning).
    ENABLE_ARTIST_SOURCES = False
    ARTIST_SOURCES = ["example_artist"]
    ENABLE_ALBUM_SOURCES = False
    ALBUM_SOURCES: list[str] = []
    ENABLE_TRACK_SOURCES = False
    TRACK_SOURCES: list[str] = []


class TestConfig(BaseTestConfig, Config):
    """Config with env overrides disabled; also enables shows so the tests
    exercise them."""

    ENABLE_SHOW_SOURCES = True
