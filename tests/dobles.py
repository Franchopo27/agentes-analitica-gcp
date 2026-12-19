"""Doble de cliente BigQuery: registra las consultas y devuelve filas fijas, sin red ni costo."""


class _Job:
    def __init__(self, bytes_, filas):
        self.total_bytes_processed = bytes_
        self._filas = filas

    def result(self, max_results=None):
        return self._filas[:max_results]


class ClienteFalso:
    def __init__(self, filas=None, bytes_estimados=10_000_000):
        self.filas = filas or [{"valor": 1234.5}]
        self.bytes_estimados = bytes_estimados
        self.consultas = []

    def query(self, sql, job_config=None):
        self.consultas.append((sql, job_config))
        return _Job(self.bytes_estimados, self.filas)


class ContextoFalso:
    def __init__(self):
        self.state = {}
