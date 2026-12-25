# Stage 1 compiles the game tables in data/raw into one SQLite file. No network needed: everything is in this repo.
FROM python:3.13-slim AS data
WORKDIR /src
COPY data ./data
COPY tools ./tools
RUN python tools/build.py /cain.db

FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 HOST=0.0.0.0 PORT=2000 CAIN_DB=/srv/cain.db CAIN_IMAGES=/images
WORKDIR /srv
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY --from=data /cain.db .
COPY app ./app
COPY LICENSE data/raw/LICENSE-d2data /licenses/
USER 1000:1000
EXPOSE 2000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/healthz' % os.environ.get('PORT', '2000'), timeout=4)"
CMD ["python", "-m", "app"]
