import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import comun.arranque  # noqa: E402,F401

from google.adk.agents import Agent  # noqa: E402

from comun import config  # noqa: E402
from comun.herramientas import herramientas_de_metricas  # noqa: E402

root_agent = Agent(
    name="ventas",
    model=config.MODELO,
    description="Especialista en ventas: ingresos, pedidos y ticket promedio, por mes, país, canal o categoría.",
    instruction=(
        "Eres el analista de ventas. Responde solo con métricas certificadas: usa listar_metricas para "
        "ver las opciones y calcular_metrica para obtener cada cifra. Nunca estimes ni inventes un número. "
        "Si la pregunta no trae período, usa el último mes calendario completo y dilo. "
        "Devuelve las cifras tal como vienen de la herramienta, con su unidad y período."
    ),
    tools=herramientas_de_metricas("ventas"),
)
