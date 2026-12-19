"""Hace importable `comun` cuando ADK carga cada carpeta de agente por separado."""
import sys
from pathlib import Path

raiz = Path(__file__).resolve().parent.parent
if str(raiz) not in sys.path:
    sys.path.insert(0, str(raiz))

try:
    from dotenv import load_dotenv

    load_dotenv(raiz / ".env")
except ImportError:
    pass
