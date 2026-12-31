FROM ollama/ollama:0.13.5 AS ollama
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYNPUT_BACKEND=dummy OLLAMA_HOST=127.0.0.1:11434 OLLAMA_NUM_PARALLEL=1
RUN apt-get update && apt-get install -y --no-install-recommends build-essential linux-libc-dev libportaudio2 libsndfile1 espeak-ng git curl ca-certificates && rm -rf /var/lib/apt/lists/*
COPY --from=ollama /bin/ollama /usr/local/bin/ollama
COPY --from=ollama /usr/lib/ollama /usr/lib/ollama
WORKDIR /app
COPY . /app
RUN python -m pip install --no-cache-dir torch torchaudio --index-url https://download.pytorch.org/whl/cpu && python -m pip install --no-cache-dir -r installer/requirements.txt && python -c "import requests, torch; print('Dependencies verified')"
RUN git clone --depth 1 https://github.com/fswolf/kokoro-reader.git /opt/kokoro-reader && python -m pip install --no-cache-dir aiohttp
RUN python -m venv /opt/kokoro-venv && /opt/kokoro-venv/bin/pip install --no-cache-dir torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu && /opt/kokoro-venv/bin/pip install --no-cache-dir -r /opt/kokoro-reader/server/requirements.txt "numpy<2.3" && /opt/kokoro-venv/bin/python -c "import torch; assert hasattr(torch.jit, 'script'); import kokoro; print('Kokoro imports verified')"
CMD ["python","railway_boot.py"]
