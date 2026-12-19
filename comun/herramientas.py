"""Tools que usan los agentes. Ninguna lanza excepción: devuelven {"status": ..., ...}."""
from __future__ import annotations

from datetime import date
from typing import Any, Callable, Optional

from comun import config, guardrails, metricas, resultados

_cliente: Any = None


def cliente_bq() -> Any:
    """Cliente de BigQuery perezoso. Los tests lo reemplazan con `usar_cliente`."""
    global _cliente
    if _cliente is None:
        from google.cloud import bigquery

        _cliente = bigquery.Client(project=config.PROYECTO_FACTURACION or None)
    return _cliente


def usar_cliente(cliente: Any) -> None:
    global _cliente
    _cliente = cliente


def _fecha(texto: str) -> date:
    return date.fromisoformat(texto.strip())


def herramientas_de_metricas(dominio: str) -> list[Callable]:
    """Crea las tools de métricas restringidas a un dominio (ventas o logística)."""

    def listar_metricas() -> dict:
        """Lista las métricas certificadas que este agente puede calcular, con su definición."""
        return {"status": "ok", "metricas": metricas.listar(dominio),
                "agrupaciones": list(metricas.DIMENSIONES)}

    def calcular_metrica(metrica: str, fecha_inicio: str, fecha_fin: str,
                         tool_context: Any, agrupar_por: Optional[str] = None) -> dict:
        """Calcula una métrica certificada entre fecha_inicio (incluida) y fecha_fin (excluida), formato AAAA-MM-DD; agrupar_por es opcional."""
        if metrica not in metricas.METRICAS or metricas.METRICAS[metrica].dominio != dominio:
            return {"status": "error", "message": f"La métrica {metrica} no pertenece a {dominio}.",
                    "opciones": [m["metrica"] for m in metricas.listar(dominio)]}
        try:
            inicio, fin = _fecha(fecha_inicio), _fecha(fecha_fin)
            if fin <= inicio:
                return {"status": "error", "message": "fecha_fin debe ser posterior a fecha_inicio."}
            sql = metricas.sql_de(metrica, agrupar_por)
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        r = guardrails.ejecutar_sql(sql, cliente_bq(), metricas.parametros(inicio, fin))
        if r["status"] == "ok":
            periodo = f"{inicio}..{fin}" + (f"|{agrupar_por}" if agrupar_por else "")
            resultados.registrar(tool_context.state, metrica, periodo, r["filas"])
            r["unidad"] = metricas.METRICAS[metrica].unidad
        return r

    return [listar_metricas, calcular_metrica]


def describir_tablas() -> dict:
    """Devuelve las columnas y tipos de las tablas permitidas del dataset."""
    try:
        cli = cliente_bq()
        esquema = {}
        for tabla in config.TABLAS_PERMITIDAS:
            t = cli.get_table(f"{config.DATASET}.{tabla}")
            esquema[tabla] = [f"{c.name} {c.field_type}" for c in t.schema]
        return {"status": "ok", "dataset": config.DATASET, "tablas": esquema,
                "filtro_fecha_obligatorio": {k: v for k, v in config.TABLAS_PERMITIDAS.items() if v}}
    except Exception as exc:
        return {"status": "error", "message": str(exc)}


def consultar_sql(sql: str, tool_context: Any) -> dict:
    """Ejecuta una consulta SELECT de solo lectura sobre las tablas permitidas, con tope de costo; devuelve filas y el SQL usado."""
    r = guardrails.ejecutar_sql(sql, cliente_bq())
    if r["status"] == "ok":
        resultados.registrar(tool_context.state, "consulta_libre", str(abs(hash(sql))), r["filas"])
    return r


def verificar_respuesta(borrador: str, tool_context: Any) -> dict:
    """Comprueba que cada cifra del borrador coincida con una cifra calculada en esta sesión."""
    return resultados.verificar_sintesis(borrador, tool_context.state)
