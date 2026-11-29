import logging

from constants import API_VERSION
from errors import DatabaseError, HealthCheckError
from validators.system_validator import validate_query

log = logging.getLogger(__name__)


class SystemController:
    def __init__(self, system, environment):
        self.system = system
        self.environment = environment

    def health(self):
        try:
            counts = self.system.counts()
        except DatabaseError as exc:
            raise HealthCheckError("Falha ao consultar o banco") from exc
        return {
            "status": "ok",
            "database": "connected",
            "counts": counts,
            "versao": API_VERSION,
            "ambiente": self.environment,
        }

    def reset_database(self):
        self.system.reset()
        log.warning("BANCO DE DADOS RESETADO")

    def run_query(self, dados):
        return self.system.run_query(validate_query(dados))
