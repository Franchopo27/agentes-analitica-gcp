"""Capa semántica: métricas certificadas con un único SQL canónico.

Los agentes no escriben SQL para las métricas oficiales: piden una métrica por nombre,
con período y agrupación permitida, y reciben siempre el mismo cálculo. Los tests y
los evals usan este mismo módulo, así que la definición vive en un solo lugar.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Callable, Optional

from comun import config

# Dimensiones por las que se puede agrupar, con su expresión SQL (lista blanca: nada se interpola libre).
DIMENSIONES = {
    "mes": "FORMAT_TIMESTAMP('%Y-%m', o.created_at)",
    "pais": "u.country",
    "canal": "u.traffic_source",
    "categoria": "p.category",
    "estado": "o.status",
}


@dataclass(frozen=True)
class Metrica:
    nombre: str
    dominio: str  # "ventas" o "logistica"
    descripcion: str
    unidad: str
    expresion: str  # agregación sobre el FROM común
    usa_items: bool  # si necesita order_items/products


METRICAS = {
    m.nombre: m
    for m in [
        Metrica("ingresos", "ventas", "Suma de sale_price de ítems no cancelados ni devueltos", "USD",
                "ROUND(SUM(IF(oi.status NOT IN ('Cancelled','Returned'), oi.sale_price, 0)), 2)", True),
        Metrica("pedidos", "ventas", "Pedidos creados en el período", "pedidos",
                "COUNT(DISTINCT o.order_id)", False),
        Metrica("ticket_promedio", "ventas", "Ingresos / pedidos con ítems vendidos", "USD",
                "ROUND(SAFE_DIVIDE(SUM(IF(oi.status NOT IN ('Cancelled','Returned'), oi.sale_price, 0)), "
                "COUNT(DISTINCT IF(oi.status NOT IN ('Cancelled','Returned'), o.order_id, NULL))), 2)", True),
        Metrica("dias_a_entrega", "logistica", "Días promedio entre creación y entrega (pedidos entregados)", "días",
                "ROUND(AVG(TIMESTAMP_DIFF(o.delivered_at, o.created_at, HOUR)) / 24, 2)", False),
        Metrica("tasa_devolucion", "logistica", "Pedidos devueltos / pedidos entregados o devueltos", "%",
                "ROUND(100 * SAFE_DIVIDE(COUNTIF(o.status = 'Returned'), "
                "COUNTIF(o.status IN ('Complete','Returned'))), 2)", False),
        Metrica("tasa_cancelacion", "logistica", "Pedidos cancelados / pedidos creados", "%",
                "ROUND(100 * SAFE_DIVIDE(COUNTIF(o.status = 'Cancelled'), COUNT(*)), 2)", False),
    ]
}


def listar(dominio: Optional[str] = None) -> list[dict]:
    return [
        {"metrica": m.nombre, "descripcion": m.descripcion, "unidad": m.unidad}
        for m in METRICAS.values()
        if dominio is None or m.dominio == dominio
    ]


def sql_de(metrica: str, agrupar_por: Optional[str] = None) -> str:
    """SQL canónico de una métrica. Las fechas van como parámetros @inicio y @fin ([inicio, fin))."""
    if metrica not in METRICAS:
        raise ValueError(f"Métrica desconocida: {metrica}. Opciones: {', '.join(METRICAS)}")
    if agrupar_por and agrupar_por not in DIMENSIONES:
        raise ValueError(f"Agrupación no permitida: {agrupar_por}. Opciones: {', '.join(DIMENSIONES)}")
    m = METRICAS[metrica]
    ds = config.DATASET
    necesita_items = m.usa_items or agrupar_por == "categoria"
    joins = [f"JOIN `{ds}.users` u ON u.id = o.user_id"] if agrupar_por in ("pais", "canal") else []
    if necesita_items:
        joins.insert(0, f"JOIN `{ds}.order_items` oi ON oi.order_id = o.order_id "
                        "AND oi.created_at >= @inicio AND oi.created_at < @fin")
        if agrupar_por == "categoria":
            joins.append(f"JOIN `{ds}.products` p ON p.id = oi.product_id")
    grupo = DIMENSIONES[agrupar_por] if agrupar_por else None
    seleccion = f"{grupo} AS grupo, " if grupo else ""
    sql = (
        f"SELECT {seleccion}{m.expresion} AS valor\n"
        f"FROM `{ds}.orders` o\n" + "".join(j + "\n" for j in joins) +
        "WHERE o.created_at >= @inicio AND o.created_at < @fin"
    )
    if grupo:
        sql += "\nGROUP BY grupo ORDER BY valor DESC"
    return sql


def parametros(inicio: date, fin: date) -> list:
    from google.cloud import bigquery

    return [
        bigquery.ScalarQueryParameter("inicio", "TIMESTAMP", f"{inicio.isoformat()} 00:00:00"),
        bigquery.ScalarQueryParameter("fin", "TIMESTAMP", f"{fin.isoformat()} 00:00:00"),
    ]
