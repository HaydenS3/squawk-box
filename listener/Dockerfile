FROM python:3.12-slim-bookworm

# PortAudio headers and a compiler are needed to build PyAudio. libportaudio2 pulls in libasound2 (ALSA).
RUN apt-get update \
    && apt-get install -y --no-install-recommends portaudio19-dev gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Run as a non-root user. compose adds the host's audio group so it can open /dev/snd.
RUN useradd --create-home --uid 1000 squawk && mkdir -p /app/outbox && chown squawk /app/outbox
USER squawk

COPY listener.py .

ENV PYTHONUNBUFFERED=1 \
    OUTBOX_DIR=/app/outbox
CMD ["python", "listener.py"]
