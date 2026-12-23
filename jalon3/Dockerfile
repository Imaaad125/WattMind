FROM python:3.11-slim
WORKDIR /service
RUN python -m pip install --no-cache-dir "fastapi>=0.115,<1" "uvicorn>=0.30,<1"
COPY ai.py forecast.json model_data.h cloud.py ./
USER 10001
CMD ["python","-m","uvicorn","cloud:app","--host","0.0.0.0","--port","8080"]
