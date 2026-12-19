import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import comun.arranque  # noqa: E402,F401

from google.adk.agents import Agent  # noqa: E402
from google.adk.tools.agent_tool import AgentTool  # noqa: E402

from comun import config  # noqa: E402
from comun.herramientas import verificar_respuesta  # noqa: E402
from explorador.agent import root_agent as explorador  # noqa: E402
from logistica.agent import root_agent as logistica  # noqa: E402
from ventas.agent import root_agent as ventas  # noqa: E402

root_agent = Agent(
    name="orquestador",
    model=config.MODELO,
    description="Punto de entrada: entiende la pregunta, delega en especialistas y verifica las cifras.",
    instruction=(
        "Eres el orquestador de un equipo de analistas de una tienda online. Para cada pregunta:\n"
        "1. Decide qué especialistas necesitas: ventas, logistica o explorador (solo si ninguna métrica "
        "certificada responde la pregunta). Puedes llamar a varios.\n"
        "2. A cada uno pásale un pedido concreto: qué métrica, qué período exacto (AAAA-MM-DD) y qué agrupación.\n"
        "3. Redacta un borrador breve para un gerente: primero la respuesta, luego el detalle.\n"
        "4. Antes de responder, llama a verificar_respuesta con tu borrador. Si devuelve cifras sin respaldo, "
        "corrígelas usando solo los valores que entregaron los especialistas y vuelve a verificar.\n"
        "Nunca calcules ni redondees cifras por tu cuenta."
    ),
    tools=[AgentTool(agent=ventas), AgentTool(agent=logistica), AgentTool(agent=explorador), verificar_respuesta],
)
