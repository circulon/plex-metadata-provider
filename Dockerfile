FROM python:3.14-slim AS base

WORKDIR /app

COPY requirements.txt ./
# Wheels only: fail fast rather than try a slow, compiler-less source
# build on an unsupported architecture.
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt

# pyproject.toml supplies PROVIDER_VERSION (see app/helper/config_base.py).
COPY pyproject.toml ./
COPY app ./app
COPY wsgi.py run.py gunicorn.conf.py ./

RUN useradd --create-home --uid 1000 appuser
USER appuser

# Port, workers and threads come from the app config (PORT/WORKERS/THREADS
# env vars override) - see gunicorn.conf.py.
EXPOSE 32900

# Reports the container unhealthy if /health stops answering (e.g. no workers).
# Reads PORT from the container environment; a PORT set only in a mounted .env
# isn't seen here, so prefer `environment:` for it.
HEALTHCHECK --interval=60s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os,urllib.request as u; u.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','32900'), timeout=3)"

CMD ["gunicorn", "wsgi:app"]
