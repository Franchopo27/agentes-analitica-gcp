FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY comun/ comun/
COPY orquestador/ orquestador/
COPY ventas/ ventas/
COPY logistica/ logistica/
COPY explorador/ explorador/
RUN useradd --create-home agente
USER agente
ENV PORT=8080 GOOGLE_GENAI_USE_VERTEXAI=True
CMD ["sh", "-c", "adk api_server --host 0.0.0.0 --port ${PORT} ."]
