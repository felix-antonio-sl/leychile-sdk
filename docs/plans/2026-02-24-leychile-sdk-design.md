# Diseño: SDK Python `leychile`

## Objetivo

SDK Python instalable que simplifica el acceso programático al web service de Ley Chile (BCN), parseando XML a objetos Python tipados, con búsqueda SPARQL y caché local.

## Stack técnico

- **httpx**: Cliente HTTP (sync/async)
- **lxml**: Parsing XML robusto
- **Pydantic v2**: Modelos tipados con validación
- **SQLite**: Caché persistente con TTL

## API Surface

```python
from leychile import LeychileClient

client = LeychileClient()

# Obtener norma por ID o número de ley
norma = client.get_norma(id_norma=141599)
norma = client.get_norma(id_ley=19628)
norma = client.get_norma(id_ley=19628, notas_pie=True)

# Datos estructurados
norma.titulo                 # "SOBRE PROTECCION DE LA VIDA PRIVADA"
norma.tipo                   # "Ley"
norma.numero                 # "19628"
norma.organismos             # ["MINISTERIO SECRETARÍA GENERAL DE LA PRESIDENCIA"]
norma.derogado               # False
norma.fecha_publicacion      # date(1999, 8, 28)
norma.fecha_promulgacion     # date(1999, 8, 18)
norma.materias               # ["Derecho a la Privacidad", ...]
norma.nombres_uso_comun      # ["LEY DICOM"]

# Navegar artículos (aplana la jerarquía)
for art in norma.articulos:
    print(f"Art. {art.nombre}: {art.texto[:80]}...")

# Obtener artículo específico
art1 = norma.get_articulo("1")

# Navegar estructura jerárquica
for estructura in norma.estructuras:
    print(f"{estructura.tipo_parte}: {estructura.titulo_parte}")
    for sub in estructura.hijos:
        print(f"  {sub.nombre}: {sub.texto[:50]}...")

# Buscar vía SPARQL
resultados = client.search("protección datos")
for r in resultados:
    print(f"{r.id}: {r.titulo}")

# Obtener XML crudo
xml_str = client.get_norma_xml(id_ley=19628)

# Caché
client = LeychileClient(cache_ttl=86400)  # 24h
client.clear_cache()
```

## Modelos Pydantic

### Norma (modelo raíz)
- `norma_id: int` — ID único BCN
- `tipo: str` — "Ley", "Decreto", etc.
- `numero: str` — Número de la norma
- `titulo: str` — Título oficial
- `organismos: list[str]` — Organismos de origen
- `fecha_promulgacion: date`
- `fecha_publicacion: date`
- `fecha_version: date`
- `derogado: bool`
- `es_tratado: bool`
- `materias: list[str]`
- `nombres_uso_comun: list[str]`
- `fuente: str | None` — Diario Oficial, etc.
- `numero_fuente: str | None`
- `encabezado: str` — Texto preámbulo
- `estructuras: list[EstructuraFuncional]` — Jerarquía completa
- `articulos: list[Articulo]` — Vista plana de artículos
- `promulgacion: str | None`
- `anexos: list[Anexo]`

### EstructuraFuncional
- `tipo_parte: str` — "Título", "Capítulo", "Artículo", etc.
- `nombre: str | None` — Ej: "1", "2 BIS"
- `titulo_parte: str | None` — Ej: "Título Preliminar"
- `texto: str`
- `fecha_version: date`
- `derogado: bool`
- `transitorio: bool`
- `id_parte: int`
- `hijos: list[EstructuraFuncional]` — Subestructuras

### Articulo (vista simplificada)
- `nombre: str` — Nombre/número del artículo
- `texto: str`
- `derogado: bool`
- `transitorio: bool`
- `id_parte: int`

### Anexo
- `texto: str`
- `metadatos: dict`

### SearchResult (resultado SPARQL)
- `uri: str`
- `titulo: str`
- `id: str | None`

## Componentes internos

| Módulo | Archivo | Responsabilidad |
|--------|---------|----------------|
| Client | `client.py` | Clase principal, HTTP con httpx, orquesta parser+cache+sparql |
| Models | `models.py` | Modelos Pydantic tipados |
| Parser | `parser.py` | XML→Pydantic con lxml, manejo namespace BCN |
| SPARQL | `sparql.py` | Cliente SPARQL, queries predefinidas, parsing JSON |
| Cache | `cache.py` | SQLite con TTL, key=normaId+fechaVersion |
| Errors | `exceptions.py` | NormaNotFound, ServiceError, ParseError |

## Estructura de archivos

```
leychile/
├── __init__.py          # Exporta LeychileClient, modelos
├── client.py            # LeychileClient
├── models.py            # Pydantic models
├── parser.py            # XML parser
├── sparql.py            # SPARQL client
├── cache.py             # SQLite cache
├── exceptions.py        # Custom exceptions
tests/
├── __init__.py
├── test_client.py
├── test_parser.py
├── test_models.py
├── test_sparql.py
├── test_cache.py
├── conftest.py          # Fixtures compartidos
├── fixtures/
│   └── sample_norm.xml  # XML de ejemplo para tests
pyproject.toml
README.md
```

## Detalles técnicos

### CloudFront / User-Agent
BCN usa CloudFront que bloquea requests sin User-Agent de navegador. El SDK incluirá un UA por defecto:
```
Mozilla/5.0 (compatible; LeychileSDK/1.0; +https://github.com/...)
```

### Namespace XML
El namespace es `http://www.leychile.cl/esquemas`. lxml debe registrarlo para todas las queries XPath.

### Endpoints BCN
- XML: `https://www.leychile.cl/Consulta/obtxml?opt=7&idNorma={id}`
- XML por ley: `https://www.leychile.cl/Consulta/obtxml?opt=7&idLey={num}`
- XML con notas: agregar `&notaPIE=1`
- SPARQL: `https://datos.bcn.cl/sparql`
- URL humana: `https://www.leychile.cl/Navegar?idNorma={id}`

### Caché SQLite
- Ubicación: `~/.cache/leychile/cache.db`
- Tabla: `cache(key TEXT PRIMARY KEY, data BLOB, expires_at INTEGER)`
- Key: `norma:{normaId}:{fechaVersion}:{notaPIE}`
- TTL configurable, default 24h
- Desactivable con `cache_ttl=0`

### SPARQL
- Endpoint: `https://datos.bcn.cl/sparql`
- Format: `application/sparql-results+json`
- Prefix principal: `bcnnorms: <http://datos.bcn.cl/ontologies/bcn-norms#>`
