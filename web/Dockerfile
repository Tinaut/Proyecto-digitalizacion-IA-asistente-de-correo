FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app/web

# Solo se copian las dependencias: el código llega por un volumen (docker-compose.yml),
# así los cambios en prompts/ y en los .py se ven sin reconstruir la imagen
# y el archivo .env con la clave nunca queda guardado dentro de la imagen.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 3000
CMD ["python", "app.py"]
