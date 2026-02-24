# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Purpose

Reference repository documenting access to Chilean legal norms via the BCN (Biblioteca del Congreso Nacional) system — Proyecto Ley Chile. Documentation-only, no source code.

## Repository Structure

- `acceso_normas_otros_sistemas_bcn.md` — Main document: BCN access methods + XML schema data dictionary (51 element definitions for the norm interchange format)
- `.specstory/history/` — Cursor AI session history (not project content)

## BCN Integration Reference

### Endpoints (no authentication required)

| Method | URL Pattern | Use |
|--------|-------------|-----|
| Direct URL | `http://www.leychile.cl/Navegar?idNorma={id}` | Human-readable norm page |
| Direct URL | `http://www.leychile.cl/Navegar?idLey={num}` | By law number |
| Web Service XML | `http://www.leychile.cl/Consulta/obtxml?opt=7&idNorma={id}` | Machine-readable XML |
| Web Service XML | `http://www.leychile.cl/Consulta/obtxml?opt=7&idLey={num}&notaPIE=1` | XML with BCN footnotes |
| SPARQL | `https://datos.bcn.cl/sparql` | Linked Data queries |
| XSD Schema | `http://www.leychile.cl/esquemas/EsquemaIntercambioNorma-v1-0.xsd` | XML validation schema |
| Example XML | `http://www.leychile.cl/esquemas/NormaEjemploIntercambioV4.xml` | Sample norm document |
| XSLT | `http://www.leychile.cl/esquemas/TestEjemploIntercambioV3.xsl` | XML→HTML transform |

### Web Service Parameters

- `opt=7` — Required, indicates norm request
- `idNorma` or `idLey` — Norm identifier (one required)
- `notaPIE=1` — Optional, includes BCN editorial footnotes

### XML Norm Structure (NormaType)

Top-level hierarchy: `Identificador` → `Encabezado` → `EstructurasFuncionales` (articulado) → `Promulgación` → `Anexos` → `ArchivosBinarios` (PDFs).

Key identifiers: `normaId` (unique BCN ID), `fechaVersion` (defaults to latest), `derogado` (repeal status), `TipoNormaType` (Ley, Decreto, Código, Resolución, etc.).

### SPARQL Queries

Prefix: `bcnnorms: <http://datos.bcn.cl/ontologies/bcn-norms#>`

Example — search norms by title keyword:
```sparql
SELECT ?id ?title WHERE {
  ?n a bcnnorms:Norm; dc:identifier ?id; dc:title ?title.
  FILTER regex(?title, "KEYWORD")
} LIMIT 10
```

## Language

All documentation and communication in Spanish (es-CL).
