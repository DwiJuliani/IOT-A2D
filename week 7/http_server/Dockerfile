FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY http_server.py .

EXPOSE 8000/tcp
CMD ["uvicorn", "http_server:app", "--host", "0.0.0.0", "--port", "8000"]
