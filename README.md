# leychile

SDK Python para acceder programáticamente al web service de **Ley Chile** (Biblioteca del Congreso Nacional de Chile).

Permite obtener normas jurídicas chilenas (leyes, decretos, códigos, resoluciones), buscar por palabra clave vía SPARQL, y realizar consultas en lenguaje natural.

## Instalación

```bash
pip install .
```

Con soporte para consultas en lenguaje natural (OpenAI):

```bash
pip install ".[nlp]"
```

**Requisitos:** Python >= 3.10

## Uso rápido

```python
from leychile import LeychileClient

client = LeychileClient()

# Obtener una norma por número de ley
norma = client.get_norma(id_ley=19628)
print(norma.titulo)   # SOBRE PROTECCION DE LA VIDA PRIVADA
print(norma.url)       # https://www.leychile.cl/Navegar?idNorma=141599
print(len(norma.articulos))  # 30
```

## Funcionalidades

### Obtener norma por ID

```python
with LeychileClient() as client:
    # Por número de ley
    norma = client.get_norma(id_ley=21645)

    # Por ID de norma BCN
    norma = client.get_norma(id_norma=1199604)

    # Con notas al pie de BCN
    norma = client.get_norma(id_ley=19628, notas_pie=True)
```

### Navegar artículos

```python
norma = client.get_norma(id_ley=19628)

# Lista plana de todos los artículos
for art in norma.articulos:
    print(f"{art.nombre}: {art.texto[:80]}...")

# Buscar artículo específico
art_1 = norma.get_articulo("1")
```

### Buscar normas por palabra clave (SPARQL)

```python
resultados = client.search("teletrabajo", limit=10)
for r in resultados:
    print(f"{r.titulo} ({r.uri})")
```

### Consulta SPARQL arbitraria

```python
query = """
SELECT ?title ?code WHERE {
  ?n a bcnnorms:Norm ;
     dc:title ?title ;
     bcnnorms:leychileCode ?code .
  FILTER regex(?title, "EDUCACION", "i")
} LIMIT 5
"""
resultados = client.sparql_query(query)
```

### Consulta en lenguaje natural

Extrae keywords automáticamente, busca en BCN vía SPARQL multi-estrategia, y recupera las normas completas. Funciona con heurísticas (sin API key) o con OpenAI para mejores resultados.

```python
# Sin OpenAI (heurísticas)
client = LeychileClient()
result = client.query("¿Qué norma regula el teletrabajo?")

# Con OpenAI (mejores resultados)
import os
client = LeychileClient(openai_api_key=os.environ["OPENAI_API_KEY"])
result = client.query("¿Qué norma regula el teletrabajo?")

# Resultados
print(result.keywords)   # ['teletrabajo']
print(result.searches)   # ['TELETRABAJO']

for hit in result.hits:
    print(f"[{hit.norma_id}] {hit.titulo}")

for norma in result.normas:
    print(f"{norma.tipo} {norma.numero}: {norma.titulo}")
    print(f"  {len(norma.articulos)} artículos")
```

### XML crudo

```python
xml = client.get_norma_xml(id_ley=19628)
```

## Modelos

| Modelo | Descripción |
|--------|-------------|
| `Norma` | Norma jurídica completa con metadatos, estructura y artículos |
| `Articulo` | Artículo individual (nombre, texto, derogado) |
| `EstructuraFuncional` | Jerarquía de la norma (títulos, capítulos, párrafos) — recursiva |
| `Anexo` | Anexo de una norma |
| `SearchResult` | Resultado de búsqueda SPARQL |
| `SearchHit` | Resultado de búsqueda con norma_id para recuperación |
| `QueryResult` | Resultado completo de consulta en lenguaje natural |

## Excepciones

```
LeychileError
├── NormaNotFound    # Norma no existe
├── ServiceError     # Error HTTP del web service (incluye status_code)
└── ParseError       # XML inválido o no parseable
```

## Caché

Las normas se cachean en SQLite (`~/.cache/leychile/cache.db`) por 24 horas. Configurable:

```python
client = LeychileClient(cache_ttl=3600)       # 1 hora
client = LeychileClient(cache_ttl=0)           # Sin caché
client.clear_cache()                            # Limpiar caché
```

## Dependencias

- **httpx** >= 0.27 — cliente HTTP
- **lxml** >= 5.0 — parsing XML
- **pydantic** >= 2.0 — modelos de datos
- **openai** >= 1.0 — opcional, para consultas en lenguaje natural

## Tests

```bash
pip install ".[dev]"
pytest
```

## Licencia

MIT
