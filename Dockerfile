FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt gunicorn

COPY dashboard/ dashboard/
COPY analytics/ analytics/
COPY simulator/logic.py simulator/logic.py

RUN useradd --system garagepilot && \
    mkdir -p /app/data && \
    chown garagepilot /app/data

RUN printf 'from pathlib import Path\nfrom dashboard import app as web\nweb.DB = Path("/app/data/garage.db")\napp = web.app\n' > wsgi.py

USER garagepilot

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "wsgi:app"]

