"""Modelos Pydantic para normas jurídicas chilenas."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel


class Articulo(BaseModel):
    """Artículo individual de una norma."""

    nombre: str
    texto: str
    derogado: bool = False
    transitorio: bool = False
    id_parte: int = 0


class EstructuraFuncional(BaseModel):
    """Estructura jerárquica de una norma (título, capítulo, artículo, etc.)."""

    tipo_parte: str
    nombre: str | None = None
    titulo_parte: str | None = None
    texto: str = ""
    fecha_version: date | None = None
    derogado: bool = False
    transitorio: bool = False
    id_parte: int = 0
    hijos: list[EstructuraFuncional] = []


class Anexo(BaseModel):
    """Anexo de una norma."""

    texto: str
    nombre: str | None = None
    titulo: str | None = None


class SearchResult(BaseModel):
    """Resultado de búsqueda SPARQL."""

    uri: str
    titulo: str
    id: str | None = None


class SearchHit(BaseModel):
    """Resultado de búsqueda de norma (SPARQL con leychileCode)."""

    norma_id: int
    titulo: str
    fecha_publicacion: date | None = None


class QueryResult(BaseModel):
    """Resultado de una consulta en lenguaje natural."""

    pregunta: str
    keywords: list[str] = []
    searches: list[str] = []
    hits: list[SearchHit] = []
    normas: list[Norma] = []


class Norma(BaseModel):
    """Norma jurídica chilena completa."""

    norma_id: int
    tipo: str
    numero: str
    titulo: str
    organismos: list[str] = []
    fecha_promulgacion: date | None = None
    fecha_publicacion: date | None = None
    fecha_version: date | None = None
    derogado: bool = False
    es_tratado: bool = False
    materias: list[str] = []
    nombres_uso_comun: list[str] = []
    fuente: str | None = None
    numero_fuente: str | None = None
    encabezado: str = ""
    estructuras: list[EstructuraFuncional] = []
    promulgacion: str | None = None
    anexos: list[Anexo] = []

    @property
    def articulos(self) -> list[Articulo]:
        """Retorna lista plana de artículos extraídos de la jerarquía."""
        resultado: list[Articulo] = []
        self._extraer_articulos(self.estructuras, resultado)
        return resultado

    def _extraer_articulos(
        self, estructuras: list[EstructuraFuncional], resultado: list[Articulo]
    ) -> None:
        for est in estructuras:
            if est.tipo_parte == "Artículo":
                resultado.append(
                    Articulo(
                        nombre=est.nombre or "",
                        texto=est.texto,
                        derogado=est.derogado,
                        transitorio=est.transitorio,
                        id_parte=est.id_parte,
                    )
                )
            if est.hijos:
                self._extraer_articulos(est.hijos, resultado)

    def get_articulo(self, nombre: str) -> Articulo | None:
        """Busca un artículo por nombre/número."""
        for art in self.articulos:
            if art.nombre.strip() == nombre.strip():
                return art
        return None

    @property
    def url(self) -> str:
        """URL de la norma en Ley Chile."""
        return f"https://www.leychile.cl/Navegar?idNorma={self.norma_id}"


EstructuraFuncional.model_rebuild()
