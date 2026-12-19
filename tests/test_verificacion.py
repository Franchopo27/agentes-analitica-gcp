from comun import resultados


def _estado():
    s = {}
    resultados.registrar(s, "ingresos", "ene", [{"valor": 98765.43}])
    resultados.registrar(s, "tasa_devolucion", "ene", [{"grupo": "Brasil", "valor": 10.27}])
    return s


def test_sintesis_correcta_pasa():
    texto = "En enero 2025 los ingresos fueron USD 98,765.43 y la devolución en Brasil fue 10.27%."
    assert resultados.verificar_sintesis(texto, _estado())["status"] == "ok"


def test_formato_latino_y_redondeo_aceptados():
    texto = "Ingresos: USD 98.765,43 (aprox. 98.765). Devolución: 10,3%."
    assert resultados.verificar_sintesis(texto, _estado())["status"] == "ok"


def test_cifra_inventada_se_detecta():
    r = resultados.verificar_sintesis("Los ingresos fueron USD 102,000.00.", _estado())
    assert r["status"] == "revisar" and r["cifras_sin_respaldo"] == ["102,000.00"]


def test_enteros_cortos_y_anios_se_ignoran():
    r = resultados.verificar_sintesis("Top 3 países en 2025, semana 12.", _estado())
    assert r["status"] == "ok"
