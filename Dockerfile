FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir .
ENV RETEACH_DATA=/data OLLAMA_HOST=http://ollama:11434
VOLUME /data
EXPOSE 8000
CMD ["python", "-m", "reteach.web", "--host", "0.0.0.0"]
