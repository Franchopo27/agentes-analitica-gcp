import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import comun.arranque  # noqa: E402,F401

from google.adk.agents import Agent  # noqa: E402

from comun import config  # noqa: E402
from comun.herramientas import consultar_sql, describir_tablas  # noqa: E402

root_agent = Agent(
    name="explorador",
    model=config.MODELO,
    description="Responde preguntas abiertas que no cubre una métrica certificada, escribiendo SQL de solo lectura.",
    instruction=(
        "Eres el explorador de datos. Primero llama a describir_tablas. Luego escribe una sola consulta "
        "SELECT con nombres de tabla completos, sin SELECT *, y con filtro de fecha en las tablas que lo "
        "exigen. Usa consultar_sql. Si la consulta es rechazada, lee el motivo y corrígela. "
        "Muestra el SQL usado junto al resultado y aclara que no es una métrica certificada."
    ),
    tools=[describir_tablas, consultar_sql],
)
