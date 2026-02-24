# Herramientas disponibles

## leychile MCP Server

Acceso programático a la Biblioteca del Congreso Nacional de Chile (BCN).

### Tools

| Tool | Uso | Cuándo usar |
|---|---|---|
| `get_norma` | Obtener metadatos de una ley/decreto | Cuando conoces el número de ley o ID |
| `get_articulo` | Leer un artículo específico | Cuando necesitas el texto exacto de un artículo |
| `buscar_articulos` | Buscar texto dentro de los artículos de una norma | Cuando sabes la ley pero no el artículo |
| `search_normas` | Buscar normas por keyword vía SPARQL | Cuando no conoces qué ley aplica |
| `consulta_legal` | Consulta en lenguaje natural | Primer paso cuando el tema es amplio |

### Estrategia de búsqueda

1. **Si conoces la ley:** `get_norma` → `get_articulo` o `buscar_articulos`
2. **Si no conoces la ley:** `consulta_legal` o `search_normas` → luego `get_norma`
3. **Para cruzar referencias:** cuando un artículo cita otra ley, usar `get_articulo` en la ley referenciada
4. **Para verificar vigencia:** `get_norma` incluye campo `derogado`

### Leyes frecuentes (derecho administrativo)

| Ley | Nombre | Contenido clave |
|---|---|---|
| 18.834 | Estatuto Administrativo | Régimen funcionarios públicos |
| 18.575 | Bases Administración del Estado | Principios, organización, probidad |
| 19.175 | Gobiernos Regionales | Atribuciones GORE, gobernador |
| 19.882 | Alta Dirección Pública | Sistema ADP, comités de selección |
| 15.076 | Estatuto Médicos Funcionarios | Régimen médicos sector público |
| 19.664 | Ley Médica (EDF) | Etapa destinación/formación, carrera |
| 20.261 | Probidad Administrativa | Declaraciones de intereses/patrimonio |
| 19.880 | Bases Procedimientos Administrativos | Actos administrativos, plazos, recursos |
| 19.886 | Compras Públicas | Licitaciones, convenios marco |

### Fuentes complementarias (no disponibles vía tool, pero relevantes)

- **Dictámenes CGR:** jurisprudencia administrativa vinculante
- **Jurisprudencia judicial:** tribunales civiles y Corte Suprema
- **Circulares y oficios:** interpretaciones ministeriales
