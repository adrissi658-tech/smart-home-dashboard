FROM python:3.12-slim

WORKDIR /app

COPY backend/requirements.txt ./backend/requirements.txt

RUN pip install --no-cache-dir --timeout=120 --retries=5 -r ./backend/requirements.txt

COPY backend ./backend

EXPOSE 5000

CMD ["python", "-m", "backend.app"]
