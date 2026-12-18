FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DATA_DIR=/app/data \
    PORT=8080

COPY . .
RUN mkdir -p /app/data

EXPOSE 8080
CMD ["python", "main.py"]
