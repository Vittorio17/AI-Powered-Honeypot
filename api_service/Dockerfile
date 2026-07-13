FROM python:3.11-slim

WORKDIR /app

# Copia i requisiti e installali
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia il resto del codice dell'API 
COPY . .

# Espone la porta interna del container
EXPOSE 8000

# Avvia l'applicazione FastAPI
CMD ["python", "main.py"]