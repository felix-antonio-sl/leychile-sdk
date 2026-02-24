"""Extracción de keywords y regex SPARQL desde lenguaje natural."""

from __future__ import annotations

import json
import os
import re

SYSTEM_PROMPT = """Eres un asistente experto en legislación chilena. Tu tarea es analizar una pregunta en lenguaje natural y generar parámetros de búsqueda óptimos para el endpoint SPARQL de la Biblioteca del Congreso Nacional (BCN).

El endpoint SPARQL busca normas por título usando regex. Los títulos están en MAYÚSCULAS y en español formal legal (ej: "LEY DE BASES SOBRE CONTRATOS ADMINISTRATIVOS", "CÓDIGO DEL TRABAJO", "SOBRE PROTECCION DE LA VIDA PRIVADA").

Debes retornar un JSON con:
- "keywords": lista de 1-3 palabras clave principales
- "searches": lista de 1-3 regex SPARQL para buscar títulos de normas. Usa `|` para alternativas, `.*` para comodines. Los regex deben ser case-insensitive.
- "tipo_norma": tipo sugerido si es obvio (Ley, Decreto, Resolución, Código, DFL) o null

Ejemplos:
Pregunta: "¿Qué dice la ley sobre protección de datos personales?"
{"keywords": ["datos personales", "protección"], "searches": ["PROTECCI.N.*DATOS.*PERSONALES|DATOS.*PERSONALES", "VIDA PRIVADA"], "tipo_norma": "Ley"}

Pregunta: "¿Cuáles son los derechos laborales del trabajador?"
{"keywords": ["derechos laborales", "código del trabajo"], "searches": ["C.DIGO.*TRABAJO", "DERECHOS.*TRABAJADOR|LABORAL"], "tipo_norma": null}

Pregunta: "Necesito saber sobre compras públicas"
{"keywords": ["compras públicas", "contratación"], "searches": ["BASES.*CONTRATOS.*ADMINISTRATIVOS|COMPRAS.*P.BLICAS", "CONTRATACI.N.*P.BLICA"], "tipo_norma": "Ley"}

Pregunta: "¿Qué norma regula el teletrabajo?"
{"keywords": ["teletrabajo"], "searches": ["TELETRABAJO|TRABAJO.*DISTANCIA"], "tipo_norma": null}

Responde SOLO con el JSON, sin texto adicional."""


def extract_search_params(pregunta: str, api_key: str | None = None, model: str = "gpt-4o-mini") -> dict:
    """Extrae parámetros de búsqueda de una pregunta en lenguaje natural.

    Si hay API key de OpenAI disponible, usa el LLM. Si no, usa heurísticas.

    Returns:
        dict con keys: keywords (list[str]), searches (list[str]), tipo_norma (str|None)
    """
    api_key = api_key or os.environ.get("OPENAI_API_KEY")

    if api_key:
        return _extract_with_llm(pregunta, api_key, model)
    return _extract_with_heuristics(pregunta)


def _extract_with_llm(pregunta: str, api_key: str, model: str) -> dict:
    """Extrae parámetros usando OpenAI."""
    try:
        from openai import OpenAI
    except ImportError as e:
        raise ImportError(
            "Se requiere el paquete 'openai'. Instalar con: pip install openai"
        ) from e

    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": pregunta},
        ],
        temperature=0,
        max_tokens=300,
    )
    text = response.choices[0].message.content.strip()
    # Limpiar posibles markdown code blocks
    text = re.sub(r"^```json\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        return _extract_with_heuristics(pregunta)

    return {
        "keywords": result.get("keywords", []),
        "searches": result.get("searches", []),
        "tipo_norma": result.get("tipo_norma"),
    }


_STOPWORDS = frozenset({
    "qué", "que", "cuál", "cual", "cuáles", "cuales", "cómo", "como",
    "dice", "decir", "la", "el", "los", "las", "un", "una", "unos", "unas",
    "de", "del", "en", "por", "para", "con", "al", "y", "o", "a", "e",
    "se", "es", "son", "no", "sí", "si", "más", "ya", "su", "sus",
    "sobre", "según", "chile", "chilena", "chileno", "ley", "leyes",
    "norma", "normas", "necesito", "saber", "quiero", "conocer",
    "regula", "regulan", "establece", "dice", "indica",
})


def _extract_with_heuristics(pregunta: str) -> dict:
    """Extrae keywords con heurísticas simples (fallback sin LLM)."""
    clean = pregunta.lower()
    clean = re.sub(r"[¿?¡!,.:;\"']", "", clean)
    words = clean.split()

    # Filtrar stopwords manteniendo posición
    content_words = [(i, w) for i, w in enumerate(words) if w not in _STOPWORDS and len(w) > 2]

    # Construir frases: agrupar palabras consecutivas de contenido
    phrases: list[str] = []
    if content_words:
        current_phrase = [content_words[0][1]]
        for j in range(1, len(content_words)):
            prev_idx = content_words[j - 1][0]
            curr_idx = content_words[j][0]
            # Si están separadas por máx 1 stopword, unir en frase
            if curr_idx - prev_idx <= 2:
                current_phrase.append(content_words[j][1])
            else:
                phrases.append(" ".join(current_phrase))
                current_phrase = [content_words[j][1]]
        phrases.append(" ".join(current_phrase))

    # keywords = frases completas
    keywords = phrases if phrases else [w for _, w in content_words[:3]]

    # Construir regex SPARQL multi-estrategia
    searches: list[str] = []
    for phrase in keywords[:2]:
        phrase_words = phrase.split()
        # Estrategia 1: frase completa con .* entre palabras
        regex = re.sub(r"\s+", ".*", phrase).upper()
        for char, repl in [("á", "A"), ("é", "E"), ("í", "I"), ("ó", "O"), ("ú", "U")]:
            regex = regex.replace(char.upper(), repl)
        searches.append(regex)

        # Estrategia 2: si la frase tiene 3+ palabras, buscar las 2 últimas
        # (suele ser el concepto clave, ej: "datos personales")
        if len(phrase_words) >= 3:
            sub = " ".join(phrase_words[-2:])
            sub_regex = re.sub(r"\s+", ".*", sub).upper()
            for char, repl in [("á", "A"), ("é", "E"), ("í", "I"), ("ó", "O"), ("ú", "U")]:
                sub_regex = sub_regex.replace(char.upper(), repl)
            searches.append(sub_regex)

            # Estrategia 3: buscar las 2 primeras si son distintas de las últimas
            if phrase_words[:2] != phrase_words[-2:]:
                sub2 = " ".join(phrase_words[:2])
                sub2_regex = re.sub(r"\s+", ".*", sub2).upper()
                for char, repl in [("á", "A"), ("é", "E"), ("í", "I"), ("ó", "O"), ("ú", "U")]:
                    sub2_regex = sub2_regex.replace(char.upper(), repl)
                searches.append(sub2_regex)

    # Intentar detectar tipo de norma
    tipo_norma = None
    lower = pregunta.lower()
    if "decreto" in lower:
        tipo_norma = "Decreto"
    elif "resolución" in lower or "resolucion" in lower:
        tipo_norma = "Resolución"

    return {
        "keywords": keywords,
        "searches": searches if searches else [".*"],
        "tipo_norma": tipo_norma,
    }
