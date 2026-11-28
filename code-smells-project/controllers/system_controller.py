import logging
import sqlite3

from constants import API_VERSION
from errors import AppError, ValidationError

log = logging.getLogger(__name__)


class SystemController:
    def __init__(self, system, environment):
        self.system = system
        self.environment = environment

    def health(self):
        return {
            "status": "ok",
            "database": "connected",
            "counts": self.system.counts(),
            "versao": API_VERSION,
            "ambiente": self.environment,
        }

    def reset_database(self):
        self.system.reset()
        log.warning("BANCO DE DADOS RESETADO")

    def run_query(self, dados):
        sql = (dados or {}).get("sql", "")
        if not sql:
            raise ValidationError("Query não informada")
        try:
            return self.system.run_query(sql)
        except sqlite3.Error:
            log.exception("admin query failed")
            raise AppError("Erro ao executar a query")
