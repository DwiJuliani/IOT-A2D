FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY coap_server.py .

EXPOSE 5683/udp
CMD ["python", "-u", "coap_server.py"]
