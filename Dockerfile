# The Replication Oracle: reproducible environment
# Author: KEYUR SHAILESHKUMAR PATEL (ORCID: https://orcid.org/0009-0008-5261-043X)
# Build:  docker build -t replication-oracle .
# Run:    docker run --rm --env-file .env -v "$PWD/runs:/app/runs" -v "$PWD/registry:/app/registry" replication-oracle validate
# (Local Ollama models: add --network host so the container can reach localhost:11434.)
FROM python:3.13-slim
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY . .
ENTRYPOINT ["python", "oracle.py"]
