## Acceso a las normas desde otros sistemas del Proyecto Ley Chile

### 📌 **Resumen del Proyecto**

- **Nombre:** Proyecto Ley Chile  
- **Objetivo:** Facilitar el acceso a normas jurídicas chilenas desde otros sistemas, permitiendo su integración con instituciones públicas y privadas.  
- **Métodos de acceso:**  
  - **Acceso directo:** Enlace URL con identificador de norma o ley.  
  - **Web Service:** Permite obtener normas en formato XML.  

---

### 🔗 **Acceso Directo a Normas**

- Se puede acceder a la versión actualizada de una norma a través de un **hipervínculo** con parámetros:
  - **idNorma:** Identificación única de la norma.
  - **idLey:** Número de la ley.  
- **Ejemplos de enlaces:**  
  - `http://www.leychile.cl/Navegar?idNorma=141599`  
  - `http://www.leychile.cl/Navegar?idLey=19628`  

---

### ⚙️ **Estructura de una Norma**

Cada norma se organiza en partes jerárquicas, incluyendo:  
✅ **Encabezado**  
✅ **Última versión**  
✅ **Estructura funcional**: artículos, libros, títulos, capítulos, etc.  
✅ **Promulgación**   mu
✅ **Anexos**  

📌 **Modelo XML de la norma**:  

- Se estructura en formato XML con los siguientes elementos clave:  
  - **Identificación**  
  - **Encabezado**  
  - **Articulado** (estructura funcional)  
  - **Promulgación**  
  - **Metadatos**  
  - **Archivos adjuntos (PDF, imágenes en JPG, etc.)**  

---

### 🚀 **Web Service para Acceso a Normas**

- Servicio basado en **HTTP** para recuperar el XML de una norma.  
- Parámetros disponibles:  
  - `opt=7` → Indica que se solicita una norma.  
  - `idNorma` o `idLey` → Identificación de la norma a consultar.  
  - `notaPIE=1` → Incluye notas al pie añadidas por la **BCN** (Biblioteca del Congreso Nacional).  

📌 **Ejemplos de consulta:**  

- `http://www.leychile.cl/Consulta/obtxml?opt=7&idLey=18575`  
- `http://www.leychile.cl/Consulta/obtxml?opt=7&idNorma=206396`  
- `http://www.leychile.cl/Consulta/obtxml?opt=7&idLey=18575&notaPIE=1`  

---

### 📄 **Esquema XML y Diccionario de Datos**

- **Estructura de datos** basada en XML Schema (`EsquemaIntercambioNorma-v1-0.xsd`).  
- Elementos y tipos de datos definidos para cada parte de una norma.  
- Incluye **metadatos**, identificación de normas, estructura funcional, anexos, etc.  

🔗 **Enlaces de referencia:**  

- **Esquema XSD:** `http://www.leychile.cl/esquemas/EsquemaIntercambioNorma-v1-0.xsd`  
- **Ejemplo XML:** `http://www.leychile.cl/esquemas/NormaEjemploIntercambioV4.xml`  
- **Transformación XSLT:** `http://www.leychile.cl/esquemas/TestEjemploIntercambioV3.xsl`  

---

### ✅ **Conclusión**

El **Proyecto Ley Chile** permite a otros sistemas acceder de manera automática y estructurada a la normativa chilena, usando acceso directo vía URL o integración mediante Web Service y XML.

💡 **Para desarrolladores**: La documentación proporciona los esquemas y estructuras necesarias para consumir estos servicios en cualquier aplicación gubernamental o privada.

### Esquema para las normas chilenas. Se compone de una secuencia de partes estructurales

Términos y Descripciones
 1. Norma
 • Representa una norma chilena y se compone de varias partes estructurales.
 2. NormaType
 • Define la estructura de datos de la norma completa, incluyendo Identificación, Encabezado, Artículos, Promulgación y Anexos.
 3. Identificador
 • Contiene la información básica para identificar una norma.
 4. Metadatos
 • Contiene información adicional de la norma, representada en un conjunto de metadatos.
 5. Encabezado
 • Contiene el texto inicial de la norma que no está asociado a ningún artículo.
 6. EstructurasFuncionales
 • Contiene el articulado de la norma, que puede incluir una jerarquía de agrupadores. Una norma puede no contener artículos.
 7. EstructuraFuncional
 • Representa un artículo o agrupador dentro de la norma.
 8. Promulgación
 • Contiene el texto de la parte final de la norma, sin estar asociado a un artículo.
 9. Anexos
 • Agrupa textos adicionales al articulado principal.
 10. Anexo
 • Contiene la estructura de un anexo dentro de la norma.
 11. ArchivosBinarios
 • Contiene archivos adjuntos en formato PDF.
 12. SchemaVersion
 • Atributo que indica la versión del esquema y permite validar que las instancias coincidan con esta versión.
 13. normaId
 • Identificador único de la norma usado en los servicios de la Biblioteca del Congreso Nacional (BCN).
 14. fechaVersion
 • Fecha de la versión de la norma (por defecto, la última versión vigente).
 15. derogado
 • Indica si la norma está derogada (derogado o no derogado).
 16. esTratado
 • Indica si la norma es un tratado (tratado o no tratado).
 17. EncabezadoType
 • Define la estructura del encabezado de la norma, que corresponde a un preámbulo antes del articulado.
 18. ArticuloType
 • Define la estructura de un artículo o agrupador de la norma, permitiendo una representación flexible y jerárquica.
 19. PromulgacionType
 • Define la estructura de la promulgación de la norma, que incluye el texto final sin artículos.
 20. AnexosType
 • Define la estructura de los anexos dentro de una norma.
 21. CuerpoTextoType
 • Define cómo se almacenan los textos en las distintas partes de la norma, incluyendo imágenes en base64.
 22. IdentificadorType
 • Estructura de datos que identifica unívocamente una norma.
 23. TiposNumeros
 • Contiene la identificación del tipo y número de la norma (ej., “Ley 111” o “Decreto 1”).
 24. Organismos
 • Contiene los organismos que dieron origen a la norma.
 25. TipoNumeroType
 • Agrupa el par tipo de norma/número de la norma.
 26. MetadatosNormaType
 • Contiene los metadatos asociados a la norma como un todo.
 27. TituloNorma
 • Nombre oficial de la norma.
 28. Materias
 • Descriptores normalizados de la materia a nivel de norma.
 29. NombresUsoComun
 • Nombres con los que se conoce comúnmente la norma.
 30. PaisesTratados
 • Países con los que se realiza un tratado.
 31. TipoTratado
 • Indica si un tratado es bilateral o multilateral.
 32. FechaTratado
 • Fecha de publicación o entrada en vigencia del tratado.
 33. FechaDerogacion
 • Fecha de derogación de la norma, si aplica.
 34. IdentificacionFuente
 • Fuente en la que se publicó la norma original (ej., Diario Oficial).
 35. NumeroFuente
 • Número de edición de la fuente que originó la norma.
 36. MetadatosArticuloType
 • Metadatos asociados a un artículo o agrupador específico.
 37. NombreParte
 • Nombre o número del artículo (ej., “Artículo 1”, “Artículo 2 BIS”).
 38. TituloParte
 • Título de un agrupador (ej., “Capítulo I”, “Título Preliminar”).
 39. MetadatosAnexoType
 • Metadatos específicos de un anexo.
 40. AlternativaIdentificacionParteType
 • Define si un artículo o agrupador tiene un nombre o título asignado.
 41. SiNoType
 • Atributo que indica si o no para la presencia de ciertos elementos.
 42. TipoNormaType
 • Lista de tipos de normas posibles, como Ley, Decreto, Código, Resolución, etc.
 43. IdentificacionFuenteType
 • Lista de fuentes de publicación de normas, como Diario Oficial o Boletín de Leyes.
 44. DerogadoType
 • Valores posibles para el estado de derogación de una norma (derogado o no derogado).
 45. EsTratadoType
 • Valores posibles para indicar si una norma es un tratado (tratado o no tratado).
 46. TipoTratadoType
 • Valores posibles para el tipo de tratado (bilateral o multilateral).
 47. TransitorioType
 • Indica si una parte de la norma es transitoria (transitorio o no transitorio).
 48. TipoParteType
 • Tipos de partes de una norma, como Libro, Título, Artículo, Capítulo, Disposición Transitoria.
 49. ParametroStringCortoType
 • Tipo de datos para definir strings cortos (máx. 100 caracteres).
 50. ParametroStringType
 • Tipo de datos para definir la mayoría de los elementos de texto en la norma (1 a 200 caracteres).
 51. ParametroFechaType
 • Tipo de datos para definir fechas, con un rango mínimo de 1800-01-01.

Esta lista destila los términos clave y sus definiciones según el esquema XML del sistema de normas chilenas.
