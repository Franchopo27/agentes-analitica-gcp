import pytest

from comun import guardrails, metricas
from comun.herramientas import herramientas_de_metricas, usar_cliente
from tests.dobles import ClienteFalso, ContextoFalso


@pytest.mark.parametrize("metrica", list(metricas.METRICAS))
@pytest.mark.parametrize("agrupar", [None, *metricas.DIMENSIONES])
def test_todo_sql_canonico_pasa_los_guardrails(metrica, agrupar):
    assert guardrails.validar_sql(metricas.sql_de(metrica, agrupar)) is None


def test_agrupacion_fuera_de_lista_blanca():
    with pytest.raises(ValueError):
        metricas.sql_de("ingresos", "u.email; DROP")


def test_fechas_van_como_parametros_no_interpoladas():
    sql = metricas.sql_de("pedidos")
    assert "@inicio" in sql and "@fin" in sql and "20" not in sql.split("WHERE")[1]


def test_tool_registra_resultado_en_el_estado():
    usar_cliente(ClienteFalso(filas=[{"valor": 98765.43}]))
    _, calcular = herramientas_de_metricas("ventas")
    ctx = ContextoFalso()
    r = calcular("ingresos", "2025-01-01", "2025-02-01", ctx)
    assert r["status"] == "ok" and r["unidad"] == "USD"
    assert ctx.state["resultados_registrados"] == {"ingresos|2025-01-01..2025-02-01": [{"valor": 98765.43}]}


def test_especialista_no_puede_usar_metricas_de_otro_dominio():
    usar_cliente(ClienteFalso())
    _, calcular = herramientas_de_metricas("ventas")
    r = calcular("tasa_devolucion", "2025-01-01", "2025-02-01", ContextoFalso())
    assert r["status"] == "error" and "ingresos" in r["opciones"]


def test_rango_invertido():
    _, calcular = herramientas_de_metricas("logistica")
    r = calcular("dias_a_entrega", "2025-02-01", "2025-01-01", ContextoFalso())
    assert r["status"] == "error"
