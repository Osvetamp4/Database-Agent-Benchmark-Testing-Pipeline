FROM python:3.11-slim

RUN pip install --no-cache-dir python-dotenv
COPY framework_handler/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
WORKDIR /app

COPY framework_handler/app.py .
COPY shared/ ./shared/

CMD ["python", "app.py"]