# Agentes de analítica sobre BigQuery (Google ADK)

Sistema multiagente de referencia en Google Cloud: un **orquestador** recibe preguntas de negocio en lenguaje natural, delega en **agentes especialistas** y **verifica cada cifra** antes de responder. Corre sobre el dataset público [`thelook_ecommerce`](https://console.cloud.google.com/marketplace/product/bigquery-public-data/thelook-ecommerce) (una tienda online ficticia), así que cualquiera con un proyecto GCP puede probarlo.

*English summary: reference multi-agent system on Google Cloud (ADK + Vertex AI + BigQuery) with certified metrics, BigQuery cost guardrails and deterministic verification of every number in the final answer.*

## Qué resuelve

Un chatbot genérico sobre datos tiene tres problemas: inventa o redondea cifras, puede lanzar consultas carísimas y cada respuesta calcula las métricas a su manera. Este repo muestra cómo evitarlo:

| Riesgo | Solución en el código |
|---|---|
| Cifras inventadas | Cada resultado se registra en el estado de la sesión. `verificar_respuesta` rechaza el borrador si contiene una cifra que no se calculó (`comun/resultados.py`). |
| Métricas inconsistentes | Capa semántica: un solo SQL canónico por métrica, con agrupaciones en lista blanca y fechas como parámetros (`comun/metricas.py`). |
| Costo de BigQuery | Solo `SELECT`, una sentencia, tablas permitidas, filtro de fecha obligatorio, sin `SELECT *`, dry-run con tope de bytes y `maximum_bytes_billed` (`comun/guardrails.py`). |
| Agentes que se salen de su área | Cada especialista solo ve las métricas de su dominio. |

## Arquitectura

```mermaid
flowchart TD
    U[Usuario] --> O[orquestador]
    O -->|AgentTool| V[ventas]
    O -->|AgentTool| L[logistica]
    O -->|AgentTool| E[explorador]
    O --> VR[verificar_respuesta]
    V --> M[métricas certificadas]
    L --> M
    E --> G[guardrails SQL]
    M --> G
    G -->|dry-run + tope de bytes| BQ[(BigQuery)]
    O -.-> LLM[Gemini en Vertex AI]
```

| Agente | Qué hace |
|---|---|
| `orquestador` | Entiende la pregunta, decide qué especialistas llamar, redacta y verifica la respuesta. |
| `ventas` | Ingresos, pedidos y ticket promedio, por mes, país, canal o categoría. |
| `logistica` | Días a entrega, tasa de devolución y tasa de cancelación. |
| `explorador` | Preguntas abiertas: escribe SQL de solo lectura, siempre bajo los guardrails, y muestra el SQL. |

## Cómo correrlo

```bash
python -m venv .venv && source .venv/bin/activate   # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # completa GOOGLE_CLOUD_PROJECT
gcloud auth application-default login
adk web .                       # abre http://localhost:8000 y elige "orquestador"
```

Preguntas de ejemplo:

- *¿Cuánto vendimos en marzo de 2025 por país? ¿Y cuál fue la tasa de devolución en esos países?*
- *¿Qué categoría tiene el mejor ticket promedio en el primer trimestre de 2025?*
- *¿Cuántos usuarios nuevos llegaron por cada canal en 2025?* (la resuelve el explorador)

Costo: el dataset es público; pagas las consultas en tu proyecto (cada una está limitada a 1 GB por defecto, `DEMO_MAX_BYTES`) y las llamadas al modelo.

## Tests

```bash
python -m pytest -q
```

Los tests no llaman al modelo ni a BigQuery: usan un cliente falso. Cubren los guardrails (incluido el dry-run y el tope de costo), que todo SQL canónico pase los guardrails, el registro de resultados, la verificación de cifras (formatos `98,765.43` y `98.765,43`) y que los agentes se armen correctamente. Corren en GitHub Actions en cada push.

## Despliegue

El `Dockerfile` expone todos los agentes con `adk api_server` y está listo para Cloud Run:

```bash
gcloud run deploy agentes-analitica --source . --region us-central1 \
  --set-env-vars GOOGLE_CLOUD_PROJECT=tu-proyecto,GOOGLE_CLOUD_LOCATION=global
```

La cuenta de servicio necesita `roles/bigquery.jobUser` en tu proyecto y `roles/aiplatform.user`.

## Cómo se adapta a otra empresa

1. Cambiar `DATASET` y `TABLAS_PERMITIDAS` en `comun/config.py`.
2. Definir las métricas oficiales del negocio en `comun/metricas.py`.
3. Agregar especialistas por área copiando `ventas/agent.py`.

---

© 2026 Francisco. Todos los derechos reservados: puedes leer y probar este código, pero no reutilizarlo sin permiso.

Hecho por Francisco, consultor de agentes en Google Cloud. ¿Necesitas algo así sobre tus datos? Escríbeme por [LinkedIn](https://www.linkedin.com/).
