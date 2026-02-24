"""Excepciones del SDK leychile."""

from __future__ import annotations


class LeychileError(Exception):
    """Error base del SDK leychile."""


class NormaNotFound(LeychileError):
    """Norma no encontrada en el web service de BCN."""

    def __init__(self, id_norma: int | None = None, id_ley: int | None = None):
        identifier = f"idNorma={id_norma}" if id_norma else f"idLey={id_ley}"
        super().__init__(f"Norma no encontrada: {identifier}")


class ServiceError(LeychileError):
    """Error HTTP del web service de BCN."""

    def __init__(self, status_code: int, message: str = ""):
        self.status_code = status_code
        super().__init__(f"Error del servicio BCN (HTTP {status_code}): {message}")


class ParseError(LeychileError):
    """Error parseando XML de BCN."""

    def __init__(self, message: str = "Error parseando XML"):
        super().__init__(message)
