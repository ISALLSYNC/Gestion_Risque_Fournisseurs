# Conteneur du service de scoring : l'API (et la commande batch) avec le modèle sérialisé, dans un
# environnement identique partout (Python 3.12, dépendances figées). Les données et le notebook n'y sont pas.
#   Construire : docker build -t risque-fournisseur:1.0 .
#   Lancer     : docker run -p 8000:8000 risque-fournisseur:1.0   puis http://127.0.0.1:8000/docs
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

# Dépendances d'exécution figées (pyproject.toml), installées avant le code pour profiter du cache
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install -e . && useradd --create-home service
COPY models ./models

# Le service ne tourne pas en administrateur
USER service
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/v1/sante')"
CMD ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
