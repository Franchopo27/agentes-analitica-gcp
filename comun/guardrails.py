"""Guardrails de BigQuery: solo lectura, tablas permitidas, filtro de fecha y tope de costo.

`validar_sql` es una función pura (se testea sin red). `ejecutar_sql` agrega el dry-run
y `maximum_bytes_billed`, de modo que ninguna consulta puede costar más que el tope.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from comun import config

_PROHIBIDAS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|CREATE|ALTER|TRUNCATE|GRANT|REVOKE|CALL|EXPORT|LOAD)\b",
    re.IGNORECASE,
)
_TABLA = re.compile(r"`?([\w-]+\.[\w-]+)\.([\w-]+)`?")


def _sin_comentarios_ni_strings(sql: str) -> str:
    sql = re.sub(r"--[^\n]*", " ", sql)
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    return re.sub(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"", "''", sql)


def validar_sql(sql: str) -> Optional[str]:
    """Devuelve None si la consulta es aceptable, o el motivo del rechazo."""
    limpio = _sin_comentarios_ni_strings(sql).strip().rstrip(";")
    if not limpio:
        return "La consulta está vacía."
    if ";" in limpio:
        return "Solo se permite una sentencia por consulta."
    if not re.match(r"^\s*(SELECT|WITH)\b", limpio, re.IGNORECASE):
        return "Solo se permiten consultas SELECT."
    if _PROHIBIDAS.search(limpio):
        return "La consulta contiene una operación de escritura o DDL."
    if re.search(r"\bSELECT\s+\*", limpio, re.IGNORECASE):
        return "Evita SELECT *: nombra las columnas que necesitas (reduce bytes escaneados)."

    tablas = _TABLA.findall(limpio)
    if not tablas:
        return f"La consulta debe leer tablas de `{config.DATASET}` con nombre completo."
    for dataset, tabla in tablas:
        if dataset != config.DATASET or tabla not in config.TABLAS_PERMITIDAS:
            return f"Tabla no permitida: {dataset}.{tabla}."
        columna_fecha = config.TABLAS_PERMITIDAS[tabla]
        if columna_fecha and not re.search(
            rf"\bWHERE\b[\s\S]*\b{columna_fecha}\b", limpio, re.IGNORECASE
        ):
            return f"La tabla {tabla} exige filtrar por {columna_fecha} en el WHERE."
    return None


def ejecutar_sql(sql: str, cliente: Any, parametros: Optional[list] = None, max_filas: int = 200) -> dict:
    """Valida, estima con dry-run y ejecuta. Nunca lanza excepción: devuelve status y mensaje."""
    from google.cloud import bigquery  # import diferido: los tests no necesitan la librería real

    motivo = validar_sql(sql)
    if motivo:
        return {"status": "rechazada", "message": motivo}
    try:
        dry = cliente.query(
            sql,
            job_config=bigquery.QueryJobConfig(
                dry_run=True, use_query_cache=False, query_parameters=parametros or []
            ),
        )
        bytes_estimados = int(dry.total_bytes_processed or 0)
        if bytes_estimados > config.MAX_BYTES:
            return {
                "status": "rechazada",
                "message": f"La consulta escanearía {bytes_estimados / 1e9:.2f} GB, sobre el tope de "
                f"{config.MAX_BYTES / 1e9:.2f} GB. Acota el rango de fechas o las columnas.",
                "bytes_estimados": bytes_estimados,
            }
        job = cliente.query(
            sql,
            job_config=bigquery.QueryJobConfig(
                maximum_bytes_billed=config.MAX_BYTES, query_parameters=parametros or []
            ),
        )
        filas = [dict(f) for f in job.result(max_results=max_filas)]
        return {"status": "ok", "filas": filas, "bytes_estimados": bytes_estimados, "sql": sql}
    except Exception as exc:  # el agente recibe el error como dato y puede corregir la consulta
        return {"status": "error", "message": str(exc)}
