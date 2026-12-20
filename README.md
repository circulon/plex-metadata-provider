# A Plex Metadata Provider Template

A baseline template for building (or transitioning legacy Python Agents) to Plex ["Custom Metadata
Providers"](https://developer.plex.tv/pms/#section/API-Info/Metadata-Providers)  
- Supports Movies, TV shows, and (as forward-looking scaffolding) Music. 
- Adding a
new metadata source is a matter of dropping in one or more 'source' files and updating a
couple of config & env vars.

Based on the HTTP contract documented by Plex's own example provider
(https://github.com/plexinc/tmdb-example-provider) and
https://developer.plex.tv/pms/#section/API-Info/Metadata-Providers.

This README is for the **developer** building a provider from this template. `README-template.md` is the
baseline README for the **end users** who run your finished provider which will replace this one - see [Quick start](#quick-start).

## Contents

- [Features](#features)
- [Handled Endpoints (requests from Plex & other)](#handled-endpoints-requests-from-plex--other)
- **Getting started**
  - [Quick start](#quick-start)
  - [Replace these placeholders](#replace-these-placeholders)
  - [Testing your provider](#testing-your-provider)
  - [Publishing the image](#publishing-the-image)
- **Building your provider**
  - [App Architecture](#app-architecture)
  - [Adding a source](#adding-a-source)
  - [Source settings](#source-settings)
  - [Enabling sources](#enabling-sources)
  - [Example sources](#example-sources)
  - [Adding season/episode/album/track support](#adding-seasonepisodealbumtrack-support)
- **How it works**
  - [Routing a match request](#routing-a-match-request)
  - [Children (`/children`, `/grandchildren`, `includeChildren`)](#children-children-grandchildren-includechildren)
  - [Shared ratingKey namespace](#shared-ratingkey-namespace)
  - [Music support](#music-support)
  - [Plex spec notes](#plex-spec-notes)
- **Reference**
  - [Configuration reference](#configuration-reference)

## Features

- Easy adding of multiple (media) types and their sources 
- Easy setting of source type availability
- Auto registration of sources
- github workflow which uses `pyproject.toml` as the source of truth
  - only build and push new images on project version change
  - push readme and short description
- basic tests included
- `run.py` for local testing
- `docker-compose.yml` for building and testing images
- `README-template.md` as a starting point for your providers README

## Handled Endpoints (requests from Plex & other)
```
GET  /                                      -> Provider definition
GET  /metadata/<ratingKey>                  -> Item Metadata 
                                                      (?includeChildren=1, ?episodeOrder=)
GET  /metadata/<ratingKey>/children         -> Direct children (Seasons of a Show,
                                                      Episodes of a Season). TV Shows/Seasons
                                                      only. Mandatory paging, defaults to 20.
GET  /metadata/<ratingKey>/grandchildren    -> Episodes of a Show, flattening past
                                                      Seasons. TV Shows only. Mandatory
                                                      paging, defaults to 20.
GET  /metadata/<ratingKey>/images           -> Image list for an item
GET  /metadata/<ratingKey>/extras           -> Extras list for an item
POST /matches                               -> Match feature
                                                      (includeChildren, episodeOrder)
GET  /health                                -> Liveness check
```

## Quick start

1. Copy this repo as a template or fork
2. Set up your dev environment (Python 3.11+)
   1. Copy the example env file: `cp .env.example .env`
   2. Create a virtual env and install the dev requirements, with either:
      - [uv](https://docs.astral.sh/uv/) (faster):
        ```bash
        uv venv
        uv pip install -r requirements-dev.txt
        ```
      - or plain `venv` + pip:
        ```bash
        python3 -m venv .venv
        source .venv/bin/activate   # Windows: .venv\Scripts\activate
        pip install -r requirements-dev.txt
        ```
   3. Run things through the venv: activate it (`source .venv/bin/activate`), or prefix commands with
      `uv run`, e.g. `uv run python run.py` or `uv run pytest`. `uv run` writes a `uv.lock` file next to
      `pyproject.toml`; it is listed in `.gitignore` because dependencies live in `requirements.txt` only
3. Update the pyproject.toml
   1. update the `project` and `tool.docker` sections (see [Replace these placeholders](#replace-these-placeholders))
4. Update the provider Identity in `app/helper/config.py`
   1. `PROVIDER_IDENTIFIER` - a unique identity string; it must follow Plex's required format, see [Plex spec notes](#plex-spec-notes)
   2. `PROVIDER_TITLE` - Title displayed in the Plex interface
   3. `PROVIDER_USER_AGENT_NAME` - internal name used in the user agent sent to upstream APIs/websites (`<name>/<major>.<minor>`, version from `pyproject.toml`)

5. Enable/disable which types the provider is supporting in `app/helper/config.py`
   1. For each enabled type add the default source names in preferred search order (end users can override the order with `<TYPE>_SOURCES` env vars - see [Enabling sources](#enabling-sources))
6. Add the sources for each type in `app/client/source/<type>/<source_name.py>`
   1. see the examples in `app/client/source/movie` and `app/client/source/show`
7. In your replacement README (`README-template.md`), fill in its "Sources" options table for the types you enabled,
   and add rows for any per-source settings you want end users to change (see [Source settings](#source-settings))
8. Move this README aside and put the template in its place for distribution
   1. `mv README.md README-dev.md`
   2. `mv README-template.md README.md`
9. Test it locally and as a standalone container - see [Testing your provider](#testing-your-provider)
10. Publish the image - see [Publishing the image](#publishing-the-image)

## Replace these placeholders

Things copied from the template that still carry its identity. Check each before you publish:

- [ ] `pyproject.toml`: `project.name`, `description`, `version`; `tool.docker.image` (`<username>/<repo-name>`),
      `short_description`, `platforms`
- [ ] `docker-compose.yml`: the service name and `image:` (both are `metadata-provider` in the template)
- [ ] `app/helper/config.py`: `PROVIDER_IDENTIFIER`, `PROVIDER_TITLE`, `PROVIDER_USER_AGENT_NAME`
- [ ] `README-template.md` (becomes your `README.md`): every `<...>` placeholder listed in its header comment
- [ ] `LICENSE`: the copyright holder is the template's - set your own
- [ ] `.idea/`: the template repo tracks a few IDE files (including `IFDB-provider.iml`) although `.gitignore` lists
      `.idea`; untrack them in your copy (`git rm -r --cached .idea`)
- [ ] `app/client/source/*/example_*.py`: remove the example sources you don't use (and their tests)

## Testing your provider

Test in three steps, each closer to how end users will run it: the automated tests, `run.py` locally, then the
image built locally and run as a standalone container.

### 1. Automated tests

```bash
python -m pytest
ruff check .
```

(or `uv run pytest` / `uv run ruff check .` - see [Quick start](#quick-start)). The tests mock upstream HTTP, so they
need no network. They run against `TestConfig` (`app/helper/config.py`), which skips env-var overrides (so a local
`.env` can't change results), turns debug on and also enables the show category.

### 2. Run locally with `run.py`

```bash
cp .env.example .env      # if you haven't already
python run.py
```

In another terminal:

```bash
curl localhost:32900/                 # provider definition: identifier, title, enabled types
curl localhost:32900/health           # {"status":"ok"}
curl -X POST localhost:32900/matches -H 'Content-Type: application/json' \
     -d '{"type": 1, "title": "Castle in the Sky"}'     # type 1 = movie, 2 = show
```

`run.py` uses Flask's development server and reads `PORT`, `DEBUG` and the other settings from `.env`. With
`DEBUG=true` it listens on `127.0.0.1` only (Werkzeug's debugger runs code for anyone who can reach it); otherwise it
listens on `0.0.0.0`. It does not use `WORKERS`/`THREADS` - to try the gunicorn setup the image uses, run
`gunicorn wsgi:app` (Linux/macOS).

### 3. Build the image and run it as a standalone container

This is the same image the workflow publishes, so it catches problems `run.py` can't: missing files in the image
(the `Dockerfile` copies only what it lists), dependencies without wheels, the non-root user, the port mapping and the
healthcheck. The `.env` file is **not** copied into the image (`.dockerignore`), so pass settings explicitly.

With the included compose file (builds `metadata-provider:latest`; rename it first, see
[Replace these placeholders](#replace-these-placeholders)):

```bash
docker compose up -d --build
docker compose logs -f
```

Or with plain Docker:

```bash
docker build -t my-provider .
docker run --rm -p 32900:32900 --name my-provider my-provider
# to change settings: add  -e LOG_LEVEL=DEBUG -e MOVIE_SOURCES=example_movie  (or --env-file .env)
```

Then check it the same way as above (`curl localhost:32900/health`, the `/matches` request), and:

```bash
docker ps                       # STATUS shows (healthy) once the healthcheck passes
docker logs my-provider         # startup errors (e.g. a ConfigError) appear here
```

A bad setting makes the container exit at startup with a `ConfigError` naming the variable, so check
`docker logs` if it keeps restarting. Finally add the provider to a Plex server as described in your
`README-template.md` ("Add the provider and agent to Plex") to test a real match end to end.

## Publishing the image

`.github/workflows/docker_hub.yml` builds and pushes the Docker image, reading everything from `pyproject.toml`:

- `project.version` - image tags `v<version>` and `latest`. If `v<version>` already exists on Docker Hub the build is
  skipped, so **bump the version for every release**
- `tool.docker.image` - Docker Hub repository (`<username>/<repo-name>`)
- `tool.docker.platforms` - target architectures (default `linux/amd64,linux/arm64`; every dependency in
  `requirements.txt` needs a prebuilt wheel for each - the Dockerfile installs wheels only)
- `tool.docker.short_description` - Docker Hub short description (max 100 characters)

Before the first run:

1. Create the repository on Docker Hub (the description sync fails if it doesn't exist)
2. Add the repository secrets `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` (a token with read/write access)
3. Run the workflow from the **Actions** tab (it is `workflow_dispatch` only). To publish on every push instead,
   uncomment the `push:` trigger at the top of the workflow

The workflow also publishes `./README.md` as the Docker Hub description, so do the README swap (step 8 above) first.

The image runs as a non-root user (`appuser`, uid 1000) and has a `HEALTHCHECK` that calls `/health` on the
container's `PORT`. Build and run it locally with `docker compose up -d --build`.

## App Architecture

```
app/
  __init__.py           # application factory (create_app)
  routes.py             # Flask blueprint
  services.py           # builds source clients + services once, at startup
  client/
    base.py            # SourceClient protocol + SourceMetadata
    caching.py          # TTL-caching decorator around a SourceClient
    registry.py          # discovers + builds enabled sources, per category
    source/
      movie/example_movie.py    # Studio Ghibli API (free, no key)
      show/example_show.py       # TVMaze API (free, no key)
      season/                     # no example source - see __init__.py
      episode/                     # no example source - see __init__.py
      artist/example_artist.py       # MusicBrainz API (free, no key)
      album/ 
      track/
  schema/
    plex.py             # Plex-facing output schema (PlexMetadata)
    match_request.py    # incoming POST /matches body, typed
  helper/
    config.py           # YOUR settings: identity, enabled categories, default sources
    config_base.py      # defaults, env-var overrides and validation shared by every provider
    constants.py        # Plex type numbers, source-category routing
    mapper.py           # SourceMetadata -> PlexMetadata
  service/
    search.py           # holds an ordered client list, resolves ratingKeys
    match.py            # scoring, thresholds, category routing
    metadata.py         # GET /metadata/<ratingKey> (+images/extras)
  util/
    scoring.py          # rapidfuzz-based title relevance scoring
    text_utils.py       # normalization helpers
    ttl_cache.py        # thread-safe TTL cache
tests/                  # pytest suite (respx mocks upstream HTTP)
gunicorn.conf.py        # port/workers/threads, from the app config
Dockerfile, docker-compose.yml, .github/workflows/docker_hub.yml
```

A source translates its upstream shape into `SourceMetadata`
(`app/client/base.py`), field-aligned with Plex's own Metadata object.
Everything downstream only touches `SourceMetadata`, never a source's raw
shape.

Class naming: `app/client/base.py` (source-facing) uses `SourceMetadata`,
`PersonEntry`, `ImageEntry`, `RatingEntry`, `SimilarEntry`.
`app/schema/plex.py` (Plex-facing output) uses `PlexMetadata`,
`PlexPerson`, `PlexImage`, `PlexRating`, `PlexSimilar`, `PlexTag`,
`PlexGuid`. The dataclass *field* names inside `PlexMetadata` (`Image`,
`Rating`, `Guid`, `Genre`, ...) are Plex's own required JSON keys, left
as-is.

## Adding a source

1. Pick a category (`movie`, `show`, `season`, `episode`, `artist`, `album`, `track`).
2. Add `app/client/source/<category>/your_source.py` with:
   - a class `YourSource` (snake_case filename → PascalCase), with a
     `name` attribute equal to its own module's filename, which must be
     **unique across all categories** (a duplicate stops startup with a
     `ConfigError`: the name keys the source's `<SOURCE>_<FIELD>` settings and
     its cache entries). Implementing
     `search()`/`get_entry()` per `SourceClient` (`app/client/base.py`).
     See the three example sources. A `show`/`season` source can also
     optionally implement `get_children()` to support `/children`,
     `/grandchildren`, and `includeChildren` - see "Children" below.
   - optionally, a fully-defaulted `YourSourceConfig` dataclass. A
     `user_agent` field is auto-filled from `Config.PROVIDER_USER_AGENT`.
     See [Source settings](#source-settings).
3. Add `"your_source"` to that category's `<CATEGORY>_SOURCES` in `app/helper/config.py`.

Rules the source must follow:

- `upstream_id` (the `ratingKey`) may only contain ASCII letters, digits, `-` and `_`. A search result with an empty
  or invalid id is skipped (and logged); a single lookup of one is a `404`.
- Raise `SourceUnavailableError` (or a subclass) for outages and bad responses: the next source is tried, and the
  request is a `503` if none answers. Errors are never cached. Return `None`/`[]` only for "not found" - that *is*
  cached. Any other exception is logged and treated like `SourceUnavailableError`.
- Ids should be unique within a source's own results: repeated ids in one result list are ignored.
- Ids share one namespace across categories - see [Shared ratingKey namespace](#shared-ratingkey-namespace).

Startup behaviour: a module that doesn't follow the naming convention is logged and skipped. A module that fails
to import is logged (ERROR) and skipped - unless an enabled category lists it, which is a `ConfigError`. A name in
`<CATEGORY>_SOURCES` with no matching module is a `ConfigError`, and so is a source whose constructor raises.
Listing the same name twice uses it once (with a warning).

## Source settings

Each plain `str`/`int`/`float`/`bool`/`list` field of a source's config dataclass becomes a setting named
`<SOURCE>_<FIELD>` (upper case; `user_agent` is excluded): `ExampleMovieConfig.timeout` is `EXAMPLE_MOVIE_TIMEOUT`,
`base_url` is `EXAMPLE_MOVIE_BASE_URL`, and likewise `EXAMPLE_SHOW_*` and `EXAMPLE_ARTIST_*`. You can set them in
`config.py`; end users can override them with env vars. Any `*_TIMEOUT` must be greater than 0. Document the ones
that matter (usually the timeout and base URL) in your `README-template.md` Sources table, and keep source
timeouts short: sources in the same category and, for `/metadata/<key>` lookups, in every enabled category, are
tried one after another.

## Enabling sources

Set the defaults in `app/helper/config.py`, one pair per category:

```python
ENABLE_MOVIE_SOURCES = True
MOVIE_SOURCES = ["first_source", "second_source"]

ENABLE_SHOW_SOURCES = False
SHOW_SOURCES = ["example_show"]

ENABLE_SEASON_SOURCES = False
SEASON_SOURCES: list[str] = []

ENABLE_EPISODE_SOURCES = False
EPISODE_SOURCES: list[str] = []

# Music (scaffolding only - see "Music support")
ENABLE_ARTIST_SOURCES = False
ARTIST_SOURCES = ["example_artist"]
ENABLE_ALBUM_SOURCES = False
ALBUM_SOURCES: list[str] = []
ENABLE_TRACK_SOURCES = False
TRACK_SOURCES: list[str] = []
```

Who sets what (end users never see `config.py`, so `README-template.md` only documents the user-facing part):

- `ENABLE_<CATEGORY>_SOURCES` is **developer-only**, like `PROVIDER_IDENTIFIER`, `PROVIDER_TITLE` and
  `PROVIDER_USER_AGENT_NAME`. It decides which media
  types your provider advertises to Plex, so it can only be set in `config.py`;
  an env var of that name is ignored (with a warning).
- `<CATEGORY>_SOURCES` is the default priority order, and **end users can
  override it** with an env var of the same name (comma-separated, e.g.
  `MOVIE_SOURCES=first_source,second_source`). It is both the allow-list and the
  order sources are tried in, so users can reorder or drop sources, but only
  ones that exist in `app/client/source/<category>/`. Names are case-sensitive, without `.py`.
- An enabled category with an empty list, or one naming an unknown source (for
  example a typo in a user's env var), stops the app at startup with a
  `ConfigError` naming the variable. `<CATEGORY>_SOURCES` set for a category
  you haven't enabled is ignored with a warning.
- Music categories are `ARTIST`, `ALBUM` and `TRACK`.

`.env.example` lists the `<CATEGORY>_SOURCES` overrides. When you replace this
README with `README-template.md`, list the categories you enabled in its
"Sources" section so end users know which variables apply.

## Routing a match request

`POST /matches` receives Plex's numeric `type` field
(`app/helper/constants.MatchRequestType`). `MatchService` maps it to a
source category via `match_type_to_source_category()`. An unrecognized
type, or one mapping to a category with no enabled sources, is a `400`
(`UnsupportedMatchType`).

## Example sources

| Category | Source | Upstream | Notes |
|---|---|---|---|
| movie | `example_movie` | [Studio Ghibli API](https://ghibliapi.vercel.app) | No server-side search — fetches the catalog and filters locally. |
| show | `example_show` | [TVMaze API](https://www.tvmaze.com/api) | Server-side search; only produces `show` entries. |
| artist | `example_artist` | [MusicBrainz API](https://musicbrainz.org/doc/MusicBrainz_API) | Scaffolding only - disabled by default, see "Music support". |
| season | *(none)* | — | Disabled by default, no source — see `app/client/source/season/__init__.py`. |
| episode | *(none)* | — | Disabled by default, no source — see `app/client/source/episode/__init__.py`. |

## Music support

Plex's custom-provider API currently documents support for only
movie/show/season/episode; music libraries aren't supported yet.
`ENABLE_ARTIST_SOURCES` (and album/track) defaults to `false`. If you enable
one in `config.py`, the `MediaProvider` response **does** advertise that type
(`app/routes.py` follows the enabled categories) and the app logs a startup
warning, because the type isn't in `PLEX_DOCUMENTED_MATCH_TYPES`
(`app/helper/constants.py`). Treat music as scaffolding for when/if Plex
adds support, or for a non-Plex internal use of the same contract.

## Adding season/episode/album/track support

`SourceMetadata` and `PlexMetadata` already carry the parent/grandparent
fields (`parent_title`, `grandparent_title`, `index`, `parent_index`, ...)
needed for hierarchical types. To add one:

1. Add a source module under `season`, `episode`, or a new album/track
   music source.
2. Fetch the child list from your chosen upstream.
3. Set `metadata_type=MetadataType.SEASON` / `EPISODE` / `ALBUM` / `TRACK`
   (`app.schema.plex`) on each entry.
4. Populate `parent_upstream_id`/`parent_title`/`grandparent_*`/`index`/
   `parent_index`, the same way `example_movie.py`/`example_show.py`
   populate their top-level fields.

No changes to `Mapper` or `MatchService` are needed.

`parentType`/`grandparentType`/`parentGuid`/`grandparentGuid` are inferred
automatically for the built-in movie/show/season/episode hierarchy
(`PARENT_TYPE_OF`/`GRANDPARENT_TYPE_OF` in `app/schema/plex.py`) - a
source only needs to set the `*_upstream_id`/`*_title` fields.

## Children (`/children`, `/grandchildren`, `includeChildren`)

For items which contain child items (TV Shows and Seasons), Plex expects
`/metadata/<ratingKey>/children` and `/grandchildren`, plus an
optional embedded `Children` object on the Metadata and Match features via
`includeChildren=1`. This template wires all three onto one optional
`SourceClient` method:

```python
def get_children(self, rating_key: str, episode_order: str | None = None) -> list[SourceMetadata] | None:
    ...
```

- A Show source implements this to return its Seasons; a Season source
  implements it to return its Episodes. See
  `app/client/base.SourceClient.get_children` for the full contract
  (return `[]` for "found, no children"; `None`/omit entirely for "this
  source doesn't do children").
- `GET .../children` calls it once; `GET .../grandchildren` calls it once
  for a Show's Seasons, then once per Season for its Episodes, and flattens
  the result; both endpoints enforce Plex's mandatory paging (`DEFAULT_PAGE_SIZE`,
  20 by default, when Plex sends no `X-Plex-Container-Size`/`-Start`).
- `?includeChildren=1` on the Metadata feature, and `includeChildren: 1` in
  a Match request body, embed the same direct-children list as a
  `Children` object on the returned Metadata object(s) - required support
  for TV Shows/Seasons, a no-op for other types.
- `episodeOrder` (Metadata query param, or a Match request field) is
  passed through to `get_children()` as-is; a source with only one episode
  ordering can safely ignore it. Full multi-ordering support (the
  `SeasonType` array) isn't implemented here - add it to your source and
  `Mapper`/`PlexMetadata` if you need it.
- No example source implements `get_children()` out of the box (TVMaze,
  the example show source, does expose a seasons/episodes API - wiring it
  up is a good first extension).

### A note on `key`

Per the general API docs: *"the type describes what will be returned when
fetching \[a\] key... One exception is the /children key for parents like
shows and seasons."* So a Show/Season's own `key` field points at its
`/children` listing (confirmed by Plex's own example responses), while its
`parentKey`/`grandparentKey` point at the plain metadata endpoint for the
parent/grandparent itself. `Mapper._own_key` handles this automatically
based on `metadata_type` - no source-side changes needed.

## Configuration reference

`app/helper/config_base.py` has every setting with its default, and explains how env vars override them;
`.env.example` is a ready-to-copy starting point for end users. Env-var rules:

- Any setting on the config class can be overridden by an env var of the same name, **except** the developer-only
  ones (`ENABLE_<CATEGORY>_SOURCES`, `PROVIDER_IDENTIFIER`, `PROVIDER_TITLE`, `PROVIDER_USER_AGENT_NAME`), which are
  ignored with a warning, and the derived ones (`PROVIDER_VERSION`, `PROVIDER_USER_AGENT`, `SOURCE_CATEGORIES`).
- Values are validated at startup; a bad one is a `ConfigError` naming the variable (a container then exits and, with
  `restart: unless-stopped`, restarts in a loop - see `docker logs`). Ranges: `PORT` 1-65535; `WORKERS`, `THREADS`,
  `DEFAULT_PAGE_SIZE` and the two `*_CACHE_MAX_SIZE` at least 1; the two scores 0-100, with `MINIMUM_EXACT_SCORE` not
  lower than `MINIMUM_MANUAL_SCORE`; the two `*_CACHE_TTL_SECONDS` at least 0 (0 turns that cache off); source
  `*_TIMEOUT` above 0; `LOG_LEVEL` one of DEBUG, INFO, WARNING, WARN, ERROR, CRITICAL, FATAL.
- Booleans accept `1 true yes on y t` / `0 false no off n f` (case-insensitive); anything else is a `ConfigError`.
- Validation also applies to values set in `config.py`.
- A `.env` file is read from the project root (not overriding real env vars). If it can't be read (for example a
  mounted file with the wrong permissions) a warning is logged and only the environment is used.

## Shared ratingKey namespace

`GET /metadata/<ratingKey>` carries no type information. This
template tries every enabled category's clients, concatenated in a fixed
order (movie, show, season, episode, artist, album, track - see `combined_search`
in `app/services.py`). If two sources' ids collide, the first category in that
order wins and the other item can't be fetched: this is not guarded in code.
If your sources use plain numeric ids (for example TMDB movie `550` and a show
`550`), prefix them yourself in `upstream_id`, e.g. `m-550` and `s-550`, and strip the prefix
when calling the upstream.

## Plex spec notes

- `PROVIDER_IDENTIFIER` must start with `tv.plex.agents.custom.` and use only
  ASCII letters, digits and periods (`[a-zA-Z0-9.]`) after it, e.g.
  `tv.plex.agents.custom.yourname.myprovider`; the app refuses to start otherwise. Keep it unique and avoid
  generic suffixes like `tmdb` or `tvdb`, since it may sit alongside other providers on a user's server. Plex's
  definition: [Defining an identifier](https://github.com/plexinc/tmdb-example-provider/blob/main/docs/MediaProvider.md#defining-an-identifier).
- Plex recommends one parent type per provider (movies *or* TV), since
  providers can only be combined with others supporting the same types. If
  you enable TV, enable show, season and episode together.
- Adult content: a source sets `is_adult` on its results. They are left out of
  `/matches` results unless the request sends `includeAdult: 1`; `/metadata/<ratingKey>`,
  children, images and extras are not filtered.
