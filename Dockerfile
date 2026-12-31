FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYNPUT_BACKEND=dummy
RUN apt-get update && apt-get install -y --no-install-recommends build-essential linux-libc-dev libportaudio2 libsndfile1 espeak-ng git curl ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . /app
RUN python -m pip install --no-cache-dir torch torchaudio --index-url https://download.pytorch.org/whl/cpu && python -m pip install --no-cache-dir -r installer/requirements.txt && python -c "import requests, torch; print('Dependencies verified')"
CMD ["python","railway_boot.py"]
