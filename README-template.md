<!--
  README TEMPLATE. Copy this over README.md when you start a provider built from
  the template, then search for `<` to find every placeholder:

    <username>         your GitHub / Docker Hub user
    <repo-name>        the repository name (also the Docker image name by default)
    <branch>           default branch (main or master)
    <Provider Title>   PROVIDER_TITLE from app/helper/config.py
    <Source Name>      the upstream source(s) the provider reads from
    <media>            movies, TV shows ...

  Delete this comment, and any section that doesn't apply to your provider
  (e.g. "Matching your media" if the default behaviour is enough).
-->
# <Provider Title>

[![version](https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2F<username>%2F<repo-name>%2F<branch>%2Fpyproject.toml&query=%24.project.version&label=version&color=blue)](https://github.com/<username>/<repo-name>)
[![Docker Pulls](https://img.shields.io/docker/pulls/<username>/<repo-name>)](https://hub.docker.com/r/<username>/<repo-name>/tags)
[![License: MIT](https://img.shields.io/github/license/<username>/<repo-name>)](https://github.com/<username>/<repo-name>/blob/<branch>/LICENSE)
[![docker-hub build status](https://img.shields.io/github/actions/workflow/status/<username>/<repo-name>/docker_hub.yml?label=docker%20build)](https://github.com/<username>/<repo-name>/actions/workflows/docker_hub.yml)

A Plex-compatible Custom Metadata Provider for <media> using <Source Name>.

Based on the template [plex-metadata-provider](https://github.com/circulon/plex-metadata-provider).

## Table of Contents

- [Quickstart](#quickstart)
  - [1. Start the provider](#1-start-the-provider)
    - [Docker Compose](#docker-compose)
    - [Docker CLI](#docker-cli)
    - [From source](#from-source)
    - [Check it is running](#check-it-is-running)
  - [2. Add the provider and agent to Plex](#2-add-the-provider-and-agent-to-plex)
  - [3. Add or update a library](#3-add-or-update-a-library)
- [Matching your media](#matching-your-media)
- [What Plex shows](#what-plex-shows)
- [Options](#options)
  - [Entry content](#entry-content)
  - [Search](#search)
  - [Server and logging](#server-and-logging)
  - [Caching (search and entry)](#caching-search-and-entry)
- [Troubleshooting](#troubleshooting)
- [Project structure](#project-structure)
- [Development](#development)
- [Changes](#changes)

## Quickstart

Start the provider, add it to Plex, then select it in a library.

### 1. Start the provider

Use the Docker image (recommended) or run it [from source](#from-source). The image is built for `linux/amd64` and
`linux/arm64` (e.g. Raspberry Pi 4/5 on a 64-bit OS, ARM NAS devices).

The default port is `32900`.

#### Docker Compose

Save this as `docker-compose.yml`:

```yaml
services:
    <repo-name>:
        image: <username>/<repo-name>
        ports:
            - "32900:32900"
        restart: unless-stopped
```

then start it:

```sh
docker compose up -d
```

Add any [option](#options) you want to change under `environment:`.

To update to the latest image:

```sh
docker compose pull && docker compose up -d
```

#### Docker CLI

```sh
docker run -d \
    -p 32900:32900 \
    --name <repo-name> \
    --restart unless-stopped \
    <username>/<repo-name>
```

Add `-e NAME=value` for each [option](#options) you want to change.

#### From source

Use this to run the provider without Docker, e.g. in a Proxmox VM or LXC container. You need Python 3.11 or newer
and git.

1. Clone the repository

   ```sh
   git clone https://github.com/<username>/<repo-name>.git
   cd <repo-name>
   ```

2. Create and activate a virtual environment (recommended)

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   On Windows, activate it with `.venv\Scripts\activate`.

3. Install the requirements

   ```sh
   pip install -r requirements.txt
   ```

4. Create your `.env` file and edit it as needed (see [Options](#options))

   ```sh
   cp .env.example .env
   ```

5. Start the provider

   ```sh
   python run.py
   ```

`python run.py` uses Flask's development server. For an always-on install on Linux or macOS, start it with gunicorn
instead (installed with the requirements, and what the Docker image uses):

```sh
gunicorn wsgi:app
```

Neither command restarts the provider after a crash or reboot, so run it under a process manager such as systemd if you
need that.

To build and run your own Docker image from the clone instead, use the included compose file:

```sh
docker compose up -d --build
```

#### Check it is running

```sh
curl http://localhost:32900/health
```

It should answer `{"status":"ok"}`.

### 2. Add the provider and agent to Plex

Each Plex Media Server (PMS) manages its own Metadata Providers and Agents. One running provider can serve several PMS
instances.

In Plex, open **Settings**, then `<server name>` -> **Metadata Agents**.

**Add the provider**

1. In the **Metadata Providers** section, click **Add Provider**
2. Enter `http://<host_ip>:32900` and click **Save**
   - `<host_ip>` is the address of the machine running the provider, as seen from PMS
   - `127.0.0.1` only works when both run directly on the same machine. If PMS runs in Docker, use the host's LAN
     address
3. `<Provider Title>` should now be listed under Metadata Providers

**Add the agent**

1. On the same page, in the **Metadata Agents** section, click **Add Agent**
2. Name your agent, e.g. `My Custom Agent`
3. Select `<Provider Title>` as the primary provider
4. Optional but recommended additional providers:
   - `Plex NFO Movie` - a fallback for extra details from `.nfo` files
   - `Plex Local Media` - use local files for posters etc.
5. Click **Save**

### 3. Add or update a library

1. Add a new library, or edit an existing one
2. In the **Advanced** section, select your new agent (e.g. `My Custom Agent`)
3. Click **Add Library** or **Save**
4. For an existing library, run **Refresh All Metadata** (or rescan) to pick up the new data

Enjoy your content!

## Matching your media

The provider searches <Source Name> by title, so name each item as it is titled there.

- An item is matched automatically only when exactly one result is a close enough match
- If it isn't matched, or is matched wrongly, use **Fix Match** (or **Match**) on the item in Plex and pick from the
  list
- The matching thresholds can be changed - see [Search](#search)

## What Plex shows

Describe how <Source Name>'s fields map to what Plex shows, for example:

| In Plex | From <Source Name> |
| --- | --- |
| Title, original title | |
| Release date, duration | |
| Genres | |
| Ratings | |
| Posters | |
| Summary | |

## Options

All options are environment variables. Set them with:

- Docker CLI: `-e NAME=value`
- Docker Compose: the service's `environment:` section
- From source: your `.env` file, or the shell environment (which takes priority over `.env`)

Restart the provider after a change. For true/false options, `true`, `1`, `yes` or `on` mean true.

Every setting in `app/helper/config.py` (and each source's own settings) can be set this way.
Add rows for your provider's own settings to the tables below.

### Entry content

| Variable | Default | Description |
| --- | --- | --- |
| `INCLUDE_EXTRA_IN_SUMMARY` | `true` | Add a source's extra text (`summary_extra`) to the summary |

### Search

Thresholds are title match scores from 0 to 100.

| Variable | Default | Description |
| --- | --- | --- |
| `MINIMUM_EXACT_SCORE` | `85` | Score needed for an automatic match. Nothing is matched if no result, or more than one, reaches it |
| `MINIMUM_MANUAL_SCORE` | `65` | Score needed to be listed in the **Fix Match** / **Match** dialog |
| `DEFAULT_PAGE_SIZE` | `20` | Items per page for manual matches, `/children` and `/grandchildren` when Plex sends no paging |

### Server and logging

| Variable | Default | Description |
| --- | --- | --- |
| `PORT` | `32900` | Port to listen on. In Docker, change the port mapping to match, e.g. `-e PORT=8080 -p 8080:8080` |
| `WORKERS` | `2` | Worker processes (gunicorn and Docker only). Caches are per worker |
| `THREADS` | `4` | Request threads per worker (gunicorn and Docker only) |
| `LOG_LEVEL` | `INFO` | e.g. `DEBUG`, `INFO`, `WARNING` |
| `DEBUG` | `false` | Flask debug mode, `python run.py` only. Leave off: the debugger lets anyone who can reach it run code |

### Caching (search and entry)

Results are cached to reduce requests to the upstream source. The caches are per worker process.

| Variable | Default | Description |
| --- | --- | --- |
| `ENTRY_CACHE_TTL_SECONDS` | `60` | Seconds entries are cached for |
| `ENTRY_CACHE_MAX_SIZE` | `2000` | Number of entries held |
| `SEARCH_CACHE_TTL_SECONDS` | `60` | Seconds search results are cached for |
| `SEARCH_CACHE_MAX_SIZE` | `500` | Number of searches held |

## Troubleshooting

Check the provider's log first: `docker logs <repo-name>` (with Compose, `docker compose logs <repo-name>`),
or the terminal when running from source. Set `LOG_LEVEL=DEBUG` for more detail.

| Problem | What to check |
| --- | --- |
| Plex can't add the provider | The provider is [running](#check-it-is-running), and the address and port are reachable from PMS |
| `503` responses | The upstream source is down, erroring or blocking the request. These aren't cached, so try again later |
| An item isn't matched | See [Matching your media](#matching-your-media). The log lists each result's score |
| The provider stops at startup with `ConfigError` | A setting has an invalid value (for example a `PROVIDER_IDENTIFIER` without the `tv.plex.agents.custom.` prefix); the message names it |

## Project structure

```
app/
  __init__.py          application factory (create_app)
  routes.py            HTTP endpoints: provider definition, metadata, matches, health
  services.py          builds the source clients and services once, at startup
  helper/
    config.py          YOUR settings: identifier, title, enabled sources
    config_base.py     defaults and env var handling shared by every provider
    constants.py       URL prefixes and source categories
    mapper.py          source entries -> Plex metadata objects
  client/
    base.py            SourceClient protocol and SourceMetadata
    registry.py        finds and builds sources from the config
    caching.py         TTL cache wrapped around every source
    source/<category>/ YOUR sources, one module per upstream
  service/             match, metadata and search logic
  schema/              Plex and match request types
  util/                scoring, text and cache helpers
tests/                 pytest suite (respx mocks upstream HTTP)
gunicorn.conf.py       server settings (port, workers, threads)
```

To add a source, create a module under `app/client/source/<category>/` and list it in `app/helper/config.py`.
Keep your own notes on source specifics here, or link to the template's README for the full architecture guide.

## Development

```sh
pip install -r requirements-dev.txt
pytest
ruff check .
```

Tests run against `TestConfig` (`app/helper/config.py`), which ignores a local `.env`, and mock upstream HTTP with
[respx](https://lundberg.github.io/respx/), so they need no network.

The version comes from `pyproject.toml`; bump it there (and add an entry below) for each release. The Docker image is built and
published by `.github/workflows/docker_hub.yml` (run manually from the Actions tab; uncomment its `push:` trigger to
publish on every push to `<branch>`).

## Changes

### 1.0.0
- Initial release
