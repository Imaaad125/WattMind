FROM python:3.11-slim
WORKDIR /service
RUN --mount=type=secret,id=pip_ca,target=/run/secrets/pip_ca if [ -f /run/secrets/pip_ca ]; then export PIP_CERT=/run/secrets/pip_ca; fi; python -m pip install --no-cache-dir "fastapi>=0.115,<1" "uvicorn>=0.30,<1"
COPY --chmod=0444 temporal.json model_registry.py ai.py forecast.json model_data.h cloud.py ./
COPY --chmod=0444 phase1_features.py phase1_inference.py phase1_routes.py exp007_inference.py ./
RUN mkdir -p edge && chmod 0755 edge
COPY --chmod=0444 edge/exp006.bin ./edge/exp006.bin
COPY --chmod=0444 edge/exp007.bin ./edge/exp007.bin
USER 10001
CMD ["python","-m","uvicorn","cloud:app","--host","0.0.0.0","--port","8080"]
