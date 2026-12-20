<!--
  README TEMPLATE. Copy this over README.md when you start a provider built from
  the template, then search for `<` to find every placeholder:

    <username>         your GitHub / Docker Hub user
    <repo-name>        the repository name (also the Docker image name by default)
    <branch>           default branch (main or master)
    <Provider Title>   PROVIDER_TITLE from app/helper/config.py
    <Source Name>      the upstream source(s) the provider reads from
    <media>            movies, TV shows ...
    <default_source>   the source name(s) from your config.py <CATEGORY>_SOURCES default (Sources table)
    <SOURCE>_TIMEOUT / <SOURCE>_BASE_URL   example rows in the Sources table: rename to your sources' real
                       settings (e.g. EXAMPLE_MOVIE_TIMEOUT) and fix their defaults, or delete them

  <host_ip> and <server name> are meant for the reader - leave them as they are.
  Also fill in the visible-instruction placeholders marked with HTML comments below
  ("What Plex shows", "Options" tables) and delete this comment.

  This file is for END USERS. Developer information (project structure, tests, how to add a
  source, publishing) belongs in your developer README (the template's README.md, renamed).
  Delete any section that doesn't apply to your provider (e.g. "Matching your media" if the
  default behaviour is enough).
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
  - [Sources](#sources)
  - [Entry content](#entry-content)
  - [Search](#search)
  - [Server and logging](#server-and-logging)
  - [Caching (search and entry)](#caching-search-and-entry)
- [Troubleshooting](#troubleshooting)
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

Add any [option](#options) you want to change under `environment:`. To make the provider available on a different
port, change only the left (host) side of the mapping, e.g. `"8080:32900"`, and leave `PORT` alone.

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

Add `-e NAME=value` for each [option](#options) you want to change. To make the provider available on a different
port, change only the left (host) side of the mapping, e.g. `-p 8080:32900`, and leave `PORT` alone.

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

It should answer `{"status":"ok"}`. The Docker image also checks this itself: `docker ps` shows `healthy` or
`unhealthy` next to the container.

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

<!-- Describe how <Source Name>'s fields map to what Plex shows, for example, then delete this comment:

| In Plex | From <Source Name> |
| --- | --- |
| Title, original title | |
| Release date, duration | |
| Genres | |
| Ratings | |
| Posters | |
| Summary | |
-->

## Options

All options are environment variables. Set them with:

- Docker CLI: `-e NAME=value`
- Docker Compose: the service's `environment:` section
- From source: your `.env` file, or the shell environment (which takes priority over `.env`)

Restart the provider after a change. Values are checked at startup: an invalid one (for example `PORT=abc`, a score
above 100, or a misspelt true/false) stops the provider with a `ConfigError` that names the variable - see
[Troubleshooting](#troubleshooting). True/false options accept `true`, `1`, `yes`, `on`, `y`, `t` and
`false`, `0`, `no`, `off`, `n`, `f`.

In Docker, set options with `environment:` (or `env_file:`) rather than mounting a `.env` file into the container.
<!-- Add rows for your provider's own settings to the tables below. -->

### Sources

Choose which <Source Name> sources are used and the order they are searched in. Results from sources earlier
in the list are tried first. Use a comma-separated list of source names (lower case, no `.py`); leave a name out to
stop using that source. Which media types the provider supports can't be changed.
<!-- One row per media type this provider supports; delete the rest. Defaults come from app/helper/config.py.
     Add one row per source setting worth changing (<SOURCE>_<FIELD>, e.g. EXAMPLE_MOVIE_TIMEOUT), see the developer README. -->

| Variable | Default | Description |
| --- | --- | --- |
| `MOVIE_SOURCES` | `<default_source>` | Sources used for movies, in search order. Available: `<default_source>` |
| `<SOURCE>_TIMEOUT` | `10.0` | Seconds to wait for that source's website/API before giving up. Must be above 0 |
| `<SOURCE>_BASE_URL` | `https://...` | Address of that source's API, only needed if it moves or you use a mirror |

An empty list, or a source name that doesn't exist (e.g. a typo), stops the provider at startup with a `ConfigError`
naming the variable.

### Entry content

| Variable | Default | Description |
| --- | --- | --- |
| `INCLUDE_EXTRA_IN_SUMMARY` | `true` | Add a source's extra text (`summary_extra`) to the summary |

### Search

Thresholds are title match scores from 0 to 100. `MINIMUM_EXACT_SCORE` must not be lower than `MINIMUM_MANUAL_SCORE`.

| Variable | Default | Description |
| --- | --- | --- |
| `MINIMUM_EXACT_SCORE` | `85` | Score needed for an automatic match (0-100). Nothing is matched if no result, or more than one, reaches it |
| `MINIMUM_MANUAL_SCORE` | `65` | Score needed to be listed in the **Fix Match** / **Match** dialog (0-100) |
| `DEFAULT_PAGE_SIZE` | `20` | Items per page for manual matches, `/children` and `/grandchildren` when Plex sends no paging. At least 1 |

### Server and logging

| Variable | Default | Description |
| --- | --- | --- |
| `PORT` | `32900` | Port to listen on inside the container or process (1-65535). In Docker leave it alone and change the host side of the port mapping instead, e.g. `-p 8080:32900` |
| `WORKERS` | `2` | Worker processes (gunicorn and Docker only). At least 1. Caches are per worker |
| `THREADS` | `4` | Request threads per worker (gunicorn and Docker only). At least 1 |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`. `DEBUG` also logs request details, such as the titles and file names Plex sends |
| `DEBUG` | `false` | Flask debug mode, `python run.py` only (then it only listens on `127.0.0.1`). Leave off: the debugger lets anyone who can reach it run code |

### Caching (search and entry)

Results are cached to reduce requests to the upstream source. The caches are per worker process.

| Variable | Default | Description |
| --- | --- | --- |
| `ENTRY_CACHE_TTL_SECONDS` | `60` | Seconds entries are cached for. `0` turns this cache off |
| `ENTRY_CACHE_MAX_SIZE` | `2000` | Number of entries held (at least 1) |
| `SEARCH_CACHE_TTL_SECONDS` | `60` | Seconds search results are cached for. `0` turns this cache off |
| `SEARCH_CACHE_MAX_SIZE` | `500` | Number of searches held (at least 1) |

## Troubleshooting

Check the provider's log first: `docker logs <repo-name>` (with Compose, `docker compose logs <repo-name>`),
or the terminal when running from source. Set `LOG_LEVEL=DEBUG` for more detail.

| Problem | What to check |
| --- | --- |
| Plex can't add the provider | The provider is [running](#check-it-is-running), and the address and port are reachable from PMS |
| `503` responses | The upstream source is down, erroring or blocking the request. These aren't cached, so try again later |
| An item isn't matched | See [Matching your media](#matching-your-media). The log lists each result's score |
| The container keeps restarting, or the provider stops at startup with `ConfigError` | A setting has an invalid value (a number out of range, a misspelt true/false, an unknown source name...). `docker logs <repo-name>` has a "Configuration error" line naming the variable; fix it and restart |
| `docker ps` shows `unhealthy` | The provider isn't answering on its port: check the log, and that `WORKERS` is at least 1 |

## Changes

### 1.0.0
- Initial release
