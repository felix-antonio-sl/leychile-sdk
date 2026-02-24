"""Tests para el parser XML de normas BCN."""

from datetime import date

import pytest

from leychile.exceptions import ParseError
from leychile.parser import parse_norma_xml


class TestParseNormaXml:
    def test_parse_identificacion(self, sample_xml: str) -> None:
        norma = parse_norma_xml(sample_xml)
        assert norma.norma_id == 141599
        assert norma.tipo == "Ley"
        assert norma.numero == "19628"
        assert norma.fecha_promulgacion == date(1999, 8, 18)
        assert norma.fecha_publicacion == date(1999, 8, 28)

    def test_parse_metadatos(self, sample_xml: str) -> None:
        norma = parse_norma_xml(sample_xml)
        assert norma.titulo == "SOBRE PROTECCION DE LA VIDA PRIVADA"
        assert "Derecho a la Privacidad" in norma.materias
        assert "LEY DICOM" in norma.nombres_uso_comun
        assert norma.fuente == "Boletín de Leyes y Decretos de Gobierno"
        assert norma.numero_fuente == "36451"

    def test_parse_organismos(self, sample_xml: str) -> None:
        norma = parse_norma_xml(sample_xml)
        assert len(norma.organismos) == 1
        assert "MINISTERIO" in norma.organismos[0]

    def test_parse_atributos_norma(self, sample_xml: str) -> None:
        norma = parse_norma_xml(sample_xml)
        assert norma.derogado is False
        assert norma.es_tratado is False
        assert norma.fecha_version == date(2022, 11, 10)

    def test_parse_encabezado(self, sample_xml: str) -> None:
        norma = parse_norma_xml(sample_xml)
        assert "PROTECCION DE LA VIDA PRIVADA" in norma.encabezado

    def test_parse_estructuras(self, sample_xml: str) -> None:
        norma = parse_norma_xml(sample_xml)
        assert len(norma.estructuras) > 0
        primera = norma.estructuras[0]
        assert primera.tipo_parte == "Título"
        assert len(primera.hijos) > 0

    def test_parse_articulos(self, sample_xml: str) -> None:
        norma = parse_norma_xml(sample_xml)
        articulos = norma.articulos
        assert len(articulos) == 27
        assert articulos[0].nombre == "1"

    def test_get_articulo(self, sample_xml: str) -> None:
        norma = parse_norma_xml(sample_xml)
        art1 = norma.get_articulo("1")
        assert art1 is not None
        assert "tratamiento de los datos" in art1.texto

    def test_get_articulo_inexistente(self, sample_xml: str) -> None:
        norma = parse_norma_xml(sample_xml)
        assert norma.get_articulo("999") is None

    def test_parse_promulgacion(self, sample_xml: str) -> None:
        norma = parse_norma_xml(sample_xml)
        assert norma.promulgacion is not None
        assert "EDUARDO FREI" in norma.promulgacion

    def test_parse_anexos(self, sample_xml: str) -> None:
        norma = parse_norma_xml(sample_xml)
        assert len(norma.anexos) == 1
        assert norma.anexos[0].titulo is not None

    def test_url_property(self, sample_xml: str) -> None:
        norma = parse_norma_xml(sample_xml)
        assert norma.url == "https://www.leychile.cl/Navegar?idNorma=141599"

    def test_xml_invalido(self) -> None:
        with pytest.raises(ParseError):
            parse_norma_xml("<not valid xml")
