FROM ollama/ollama:latest
RUN apt-get update && apt-get install -y --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY shibli-cloud/ /app/
ENV OLLAMA_HOST=127.0.0.1:11434
ENTRYPOINT ["python3","server.py"]
