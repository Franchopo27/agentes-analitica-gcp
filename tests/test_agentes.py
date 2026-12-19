"""Arma los agentes reales sin llamar al modelo: detecta errores de import y de configuración."""


def test_orquestador_arma_sus_especialistas():
    from orquestador.agent import root_agent

    nombres = {getattr(t, "name", None) or t.__name__ for t in root_agent.tools}
    assert {"ventas", "logistica", "explorador", "verificar_respuesta"} <= nombres


def test_el_modelo_no_ve_tool_context():
    from google.adk.tools import FunctionTool

    from comun.herramientas import herramientas_de_metricas

    esquema = FunctionTool(herramientas_de_metricas("ventas")[1])._get_declaration().parameters_json_schema
    assert "tool_context" not in esquema["properties"]
    assert esquema["required"] == ["metrica", "fecha_inicio", "fecha_fin"]
