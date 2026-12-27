# The locked box for tests. Build it once:
#   docker build -t bugfix-sandbox:1 sandbox
FROM python:3.13-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f
RUN pip install --no-cache-dir pytest==9.0.2 pluggy==1.7.0 iniconfig==2.3.1 packaging==26.4 Pygments==2.21.1
RUN useradd -m agent
USER agent
WORKDIR /work
