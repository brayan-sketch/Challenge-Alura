# Imagen base oficial de Python slim para minimizar el tamaño de la imagen final
FROM python:3.12-slim

WORKDIR /app

# Instala dependencias del sistema necesarias para compilar paquetes nativos
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copia e instala las dependencias de Python antes de copiar el resto del código
# para aprovechar el caché de capas de Docker en recompilaciones sucesivas
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia el código fuente completo del proyecto
COPY . .

# Puerto en el que Uvicorn escucha dentro del contenedor
EXPOSE 8000

# Inicia la aplicación sirviendo tanto el backend (FastAPI) como el frontend (archivos estáticos)
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
