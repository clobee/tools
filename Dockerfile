FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 DEBIAN_FRONTEND=noninteractive

RUN apt-get update -y && apt-get install -y --no-install-recommends ffmpeg ca-certificates tini && rm -rf /var/lib/apt/lists/*

RUN useradd -ms /bin/bash appuser
WORKDIR /app
USER appuser

RUN pip install --upgrade pip && pip install yt-dlp

RUN pip3 install --no-cache-dir ffmpeg-python

COPY --chown=appuser:appuser video_clipper.py /app/video_clipper.py

ENTRYPOINT [ "/usr/bin/tini", "--", "python", "/app/video_clipper.py" ]

CMD ["--help"]
