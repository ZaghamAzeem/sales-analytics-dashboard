# Select runtime files explicitly even if the build context expands.
FROM scratch AS source
COPY app.py /
COPY .streamlit/config.toml /.streamlit/
COPY data/sales.csv /data/
COPY dashboard/__init__.py dashboard/target_client.py dashboard/settings_client.py /dashboard/
COPY dashboard/processing/__init__.py dashboard/processing/sales.py /dashboard/processing/
COPY dashboard/validation/__init__.py dashboard/validation/sales.py /dashboard/validation/
COPY dashboard/ui/__init__.py dashboard/ui/charts.py dashboard/ui/overview.py \
     dashboard/ui/targets.py dashboard/ui/upload.py /dashboard/ui/

FROM python:3.12.14-slim@sha256:f77ac9e44ae96ef2c90b8053ea08c31f8be030f824196b0ae4db6d462c84e51f

WORKDIR /app
ENV MPLBACKEND=Agg \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin dashboard
COPY --chmod=644 requirements.txt ./
RUN --mount=type=cache,target=/root/.cache/pip \
    --mount=type=secret,id=pip_ca,target=/etc/ssl/certs/ca-certificates.crt \
    python -m pip install -r requirements.txt

COPY --from=source --chmod=u=rwX,go=rX / ./

USER dashboard
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3)"]

CMD ["python", "-m", "streamlit", "run", "app.py", "--server.headless=true", "--server.address=0.0.0.0", "--server.port=8501"]
