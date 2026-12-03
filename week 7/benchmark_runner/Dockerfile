FROM python:3.11-slim

WORKDIR /app

# iproute2 menyediakan utilitas `tc netem` untuk simulasi latensi & packet loss
RUN apt-get update \
    && apt-get install -y --no-install-recommends iproute2 iputils-ping \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY stats_utils.py coap_client.py netem_benchmark.py plot_benchmark.py ./
RUN mkdir -p /app/results

# Tetap aktif agar bisa dieksekusi interaktif via `docker compose exec benchmark-runner ...`
CMD ["tail", "-f", "/dev/null"]
