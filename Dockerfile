FROM python:3.11.7-slim

RUN apt-get update && \
    apt-get install -y \
    libavif-bin libavif-dev \
    bc curl wget xvfb unzip libglib2.0 libnss3

RUN wget -q https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
RUN apt-get install -y ./google-chrome-stable_current_amd64.deb

RUN wget -O /tmp/chromedriver.zip https://storage.googleapis.com/chrome-for-testing-public/134.0.6998.88/linux64/chromedriver-linux64.zip
RUN unzip -j /tmp/chromedriver.zip -d /usr/local/bin/

RUN groupadd -g 40000 app && useradd -u 40000 -g 40000 -m app

WORKDIR /app

COPY requirements.txt .
COPY scripts/docker-entrypoint /usr/local/bin/

RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt

COPY --chown=app:app . .
USER app

ENTRYPOINT ["/bin/bash", "/usr/local/bin/docker-entrypoint"]
