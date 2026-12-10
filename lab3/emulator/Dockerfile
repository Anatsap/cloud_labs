FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY config.json emulator.py ./

ENV TARGET_URL="http://localhost:8000/ingest" \
    API_KEY="dev-secret-key" \
    DURATION_S="60" \
    LOG_EVERY_S="5"

CMD ["python", "-u", "emulator.py"]