"""Parser de XML de normas BCN a modelos Pydantic."""

from __future__ import annotations

from datetime import date

from lxml import etree

from leychile.exceptions import ParseError
from leychile.models import Anexo, EstructuraFuncional, Norma

NAMESPACE = "http://www.leychile.cl/esquemas"
NS = {"n": NAMESPACE}

_BOOL_MAP = {
    "derogado": True,
    "no derogado": False,
    "tratado": True,
    "no tratado": False,
    "transitorio": True,
    "no transitorio": False,
}


def parse_norma_xml(xml_content: str) -> Norma:
    """Parsea XML de BCN y retorna un objeto Norma."""
    try:
        root = etree.fromstring(xml_content.encode("utf-8"))
    except etree.XMLSyntaxError as e:
        raise ParseError(f"XML inválido: {e}") from e

    norma_id = int(root.get("normaId", "0"))
    fecha_version = _parse_date(root.get("fechaVersion"))
    derogado = _BOOL_MAP.get(root.get("derogado", ""), False)
    es_tratado = _BOOL_MAP.get(root.get("esTratado", ""), False)

    # Identificador
    ident = root.find("n:Identificador", NS)
    fecha_promulgacion = _parse_date(ident.get("fechaPromulgacion")) if ident is not None else None
    fecha_publicacion = _parse_date(ident.get("fechaPublicacion")) if ident is not None else None

    tipo = ""
    numero = ""
    if ident is not None:
        tipo_num = ident.find(".//n:TipoNumero", NS)
        if tipo_num is not None:
            tipo = _text(tipo_num.find("n:Tipo", NS))
            numero = _text(tipo_num.find("n:Numero", NS))

    organismos: list[str] = []
    if ident is not None:
        for org in ident.findall(".//n:Organismo", NS):
            if org.text:
                organismos.append(org.text.strip())

    # Metadatos
    meta = root.find("n:Metadatos", NS)
    titulo = _text(meta.find("n:TituloNorma", NS)) if meta is not None else ""
    materias = [_text(m) for m in (meta.findall(".//n:Materia", NS) if meta is not None else [])]
    nombres_uso_comun = [
        _text(n) for n in (meta.findall(".//n:NombreUsoComun", NS) if meta is not None else [])
    ]
    fuente = _text(meta.find("n:IdentificacionFuente", NS)) if meta is not None else None
    numero_fuente = _text(meta.find("n:NumeroFuente", NS)) if meta is not None else None

    # Encabezado
    enc = root.find("n:Encabezado", NS)
    encabezado = _text(enc.find("n:Texto", NS)) if enc is not None else ""

    # Estructuras funcionales
    ef_root = root.find("n:EstructurasFuncionales", NS)
    estructuras = _parse_estructuras(ef_root) if ef_root is not None else []

    # Promulgación
    prom = root.find("n:Promulgacion", NS)
    promulgacion = _text(prom.find("n:Texto", NS)) if prom is not None else None

    # Anexos
    anexos_elem = root.find("n:Anexos", NS)
    anexos = _parse_anexos(anexos_elem) if anexos_elem is not None else []

    return Norma(
        norma_id=norma_id,
        tipo=tipo,
        numero=numero,
        titulo=titulo,
        organismos=organismos,
        fecha_promulgacion=fecha_promulgacion,
        fecha_publicacion=fecha_publicacion,
        fecha_version=fecha_version,
        derogado=derogado,
        es_tratado=es_tratado,
        materias=materias,
        nombres_uso_comun=nombres_uso_comun,
        fuente=fuente,
        numero_fuente=numero_fuente,
        encabezado=encabezado,
        estructuras=estructuras,
        promulgacion=promulgacion,
        anexos=anexos,
    )


def _parse_estructuras(parent: etree._Element) -> list[EstructuraFuncional]:
    resultado: list[EstructuraFuncional] = []
    for ef in parent.findall("n:EstructuraFuncional", NS):
        tipo_parte = ef.get("tipoParte", "")
        fecha_v = _parse_date(ef.get("fechaVersion"))
        derogado = _BOOL_MAP.get(ef.get("derogado", ""), False)
        transitorio = _BOOL_MAP.get(ef.get("transitorio", ""), False)
        id_parte = int(ef.get("idParte", "0"))

        texto = _text(ef.find("n:Texto", NS))

        meta = ef.find("n:Metadatos", NS)
        nombre = None
        titulo_parte = None
        if meta is not None:
            np = meta.find("n:NombreParte", NS)
            if np is not None and np.get("presente") == "si":
                nombre = (np.text or "").strip()
            tp = meta.find("n:TituloParte", NS)
            if tp is not None and tp.get("presente") == "si":
                titulo_parte = (tp.text or "").strip()

        # Hijos recursivos
        hijos_elem = ef.find("n:EstructurasFuncionales", NS)
        hijos = _parse_estructuras(hijos_elem) if hijos_elem is not None else []

        resultado.append(
            EstructuraFuncional(
                tipo_parte=tipo_parte,
                nombre=nombre,
                titulo_parte=titulo_parte,
                texto=texto,
                fecha_version=fecha_v,
                derogado=derogado,
                transitorio=transitorio,
                id_parte=id_parte,
                hijos=hijos,
            )
        )
    return resultado


def _parse_anexos(parent: etree._Element) -> list[Anexo]:
    anexos: list[Anexo] = []
    for a in parent.findall("n:Anexo", NS):
        texto = _text(a.find("n:Texto", NS))
        meta = a.find("n:Metadatos", NS)
        titulo = None
        if meta is not None:
            t = meta.find("n:Titulo", NS)
            if t is not None and t.text:
                titulo = t.text.strip()
        anexos.append(Anexo(texto=texto, titulo=titulo))
    return anexos


def _text(elem: etree._Element | None) -> str:
    if elem is None:
        return ""
    return (elem.text or "").strip()


def _parse_date(val: str | None) -> date | None:
    if not val:
        return None
    try:
        return date.fromisoformat(val)
    except ValueError:
        return None
