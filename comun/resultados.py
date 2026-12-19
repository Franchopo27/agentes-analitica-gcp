"""Registro de cifras y verificación determinística de la síntesis.

Cada métrica calculada se guarda en el `state` de la sesión. Antes de responder, el
orquestador pasa su borrador por `verificar_sintesis`: toda cifra del texto debe
coincidir con una cifra registrada. Así el modelo no puede redondear mal ni inventar.
"""
from __future__ import annotations

import re
from typing import Any, Iterable, MutableMapping

CLAVE = "resultados_registrados"
_NUMERO = re.compile(r"(?<![\w.,])-?\d+(?:[.,]\d+)*")


def registrar(state: MutableMapping[str, Any], metrica: str, periodo: str, filas: list[dict]) -> None:
    registros = dict(state.get(CLAVE) or {})
    registros[f"{metrica}|{periodo}"] = filas
    state[CLAVE] = registros  # reasignar para que ADK lo guarde como cambio de estado


def _a_float(texto: str) -> float | None:
    t = texto.strip()
    if "," in t and "." in t:  # 1.234,56 o 1,234.56: el último separador es el decimal
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        partes = t.split(",")
        t = t.replace(",", "") if len(partes[-1]) == 3 and len(partes) > 1 else t.replace(",", ".")
    elif t.count(".") > 1 or (t.count(".") == 1 and len(t.split(".")[-1]) == 3 and len(t.split(".")[0]) <= 3
                              and t.split(".")[0].lstrip("-") not in ("0", "")):
        t = t.replace(".", "")  # 12.345 en notación latina = doce mil
    try:
        return float(t)
    except ValueError:
        return None


def _valores(registros: dict) -> list[float]:
    vals = []
    for filas in registros.values():
        for fila in filas:
            for v in fila.values():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    vals.append(float(v))
    return vals


def verificar_sintesis(texto: str, state: MutableMapping[str, Any],
                       ignorar: Iterable[float] = (), tolerancia: float = 0.006) -> dict:
    """Lista las cifras del texto que no coinciden con ninguna cifra registrada.

    Se ignoran años y números de 1 o 2 dígitos sin decimales (fechas, rankings), y lo que
    venga en `ignorar`. `tolerancia` es relativa: acepta redondeos al presentar la cifra.
    """
    registrados = _valores(state.get(CLAVE) or {})
    ignorados = set(ignorar)
    sin_respaldo = []
    for crudo in _NUMERO.findall(texto):
        valor = _a_float(crudo)
        if valor is None or valor in ignorados:
            continue
        es_entero_corto = valor.is_integer() and abs(valor) < 100 and not re.search(r"[.,]", crudo)
        es_anio = valor.is_integer() and 1990 <= valor <= 2100
        if es_entero_corto or es_anio:
            continue
        if not any(abs(valor - r) <= max(tolerancia * abs(r), 0.01) for r in registrados):
            sin_respaldo.append(crudo)
    return {"status": "ok" if not sin_respaldo else "revisar", "cifras_sin_respaldo": sin_respaldo}
