FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /code
COPY requirements.txt requirements.txt
COPY requirements-lock.txt requirements-lock.txt
RUN pip install --no-cache-dir -c requirements-lock.txt -r requirements.txt && useradd --create-home appuser
COPY app app
RUN mkdir -p data && chown -R appuser:appuser /code
USER appuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
