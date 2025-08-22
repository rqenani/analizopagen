FROM python:3.12-slim

WORKDIR /app
COPY backend/ /app/
RUN pip install --no-cache-dir -r requirements.txt

ENV HOST=0.0.0.0
ENV PORT=8000
ENV API_KEY=changeme
ENV ALLOWED_ORIGINS=*

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]