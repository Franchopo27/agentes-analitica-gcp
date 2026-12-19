"""Configuración central, leída de variables de entorno (ver .env.example)."""
import os

# Dataset público de Google: tienda online ficticia. Cualquiera con un proyecto GCP puede consultarlo.
DATASET = os.getenv("DEMO_DATASET", "bigquery-public-data.thelook_ecommerce")

# Proyecto que paga las consultas (el tuyo, no el del dataset).
PROYECTO_FACTURACION = os.getenv("GOOGLE_CLOUD_PROJECT", "")

# Modelo para todos los agentes. Se cambia sin tocar código.
MODELO = os.getenv("DEMO_MODELO", "gemini-3.8-flash")

# Tope de bytes por consulta: el dry-run rechaza todo lo que lo supere (1 GB por defecto).
MAX_BYTES = int(os.getenv("DEMO_MAX_BYTES", str(1_000_000_000)))

# Tablas que los agentes pueden leer, y su columna de fecha obligatoria en el WHERE.
TABLAS_PERMITIDAS = {
    "orders": "created_at",
    "order_items": "created_at",
    "products": None,  # tabla pequeña de dimensión: no exige filtro de fecha
    "users": None,
}
