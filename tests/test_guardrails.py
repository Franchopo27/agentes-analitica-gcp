import pytest

from comun import config, guardrails
from tests.dobles import ClienteFalso

DS = config.DATASET
OK = f"SELECT status, COUNT(order_id) n FROM `{DS}.orders` WHERE created_at >= '2025-01-01' GROUP BY status"


def test_acepta_select_valido():
    assert guardrails.validar_sql(OK) is None


@pytest.mark.parametrize("sql, fragmento", [
    (f"DELETE FROM `{DS}.orders` WHERE created_at > '2020-01-01'", "SELECT"),
    (f"{OK}; DROP TABLE x", "una sentencia"),
    (f"SELECT * FROM `{DS}.orders` WHERE created_at > '2020-01-01'", "SELECT *"),
    (f"SELECT order_id FROM `{DS}.orders`", "created_at"),
    ("SELECT id FROM `otro-proyecto.privado.clientes`", "no permitida"),
    (f"SELECT id FROM `{DS}.events` WHERE created_at > '2020-01-01'", "no permitida"),
    ("SELECT 1", "nombre completo"),
])
def test_rechaza(sql, fragmento):
    motivo = guardrails.validar_sql(sql)
    assert motivo and fragmento in motivo


def test_palabra_prohibida_dentro_de_string_no_bloquea():
    sql = f"SELECT order_id FROM `{DS}.orders` WHERE created_at > '2020-01-01' AND status = 'DELETE me'"
    assert guardrails.validar_sql(sql) is None


def test_tabla_de_dimension_no_exige_fecha():
    assert guardrails.validar_sql(f"SELECT category, COUNT(id) n FROM `{DS}.products` GROUP BY category") is None


def test_dry_run_sobre_el_tope_no_ejecuta():
    cliente = ClienteFalso(bytes_estimados=config.MAX_BYTES + 1)
    r = guardrails.ejecutar_sql(OK, cliente)
    assert r["status"] == "rechazada" and "tope" in r["message"]
    assert len(cliente.consultas) == 1 and cliente.consultas[0][1].dry_run


def test_ejecucion_lleva_maximum_bytes_billed():
    cliente = ClienteFalso()
    r = guardrails.ejecutar_sql(OK, cliente)
    assert r["status"] == "ok" and r["filas"] == [{"valor": 1234.5}]
    assert cliente.consultas[1][1].maximum_bytes_billed == config.MAX_BYTES
