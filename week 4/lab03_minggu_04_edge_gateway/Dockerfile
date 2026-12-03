FROM python:3.11-slim

WORKDIR /app

# Instal protoc untuk kompilasi kontrak biner telemetry.proto saat build
RUN apt-get update \
    && apt-get install -y --no-install-recommends protobuf-compiler \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY telemetry.proto .
RUN protoc --python_out=. telemetry.proto

COPY offline_store_forward.py gateway_service.py benchmark_serialization.py simulated_sender.py ./

RUN mkdir -p /app/data

# -u memastikan log Python langsung mengalir ke docker compose logs -f
CMD ["python", "-u", "gateway_service.py"]
