FROM python:3.12-slim
WORKDIR /app
COPY shibli-cloud/ /app/
USER 65534
CMD ["python", "server.py"]
