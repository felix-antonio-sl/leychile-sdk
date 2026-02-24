"""Tests para el módulo de extracción NLP."""

import json
from unittest.mock import MagicMock, patch

import pytest

from leychile.nlp import _extract_with_heuristics, extract_search_params


class TestExtractWithHeuristics:
    """Tests para la extracción heurística (sin LLM)."""

    def test_single_keyword(self):
        result = _extract_with_heuristics("¿Qué dice sobre teletrabajo?")
        assert "teletrabajo" in result["keywords"]
        assert len(result["searches"]) >= 1
        assert "TELETRABAJO" in result["searches"][0]

    def test_multi_word_phrase(self):
        result = _extract_with_heuristics("datos personales")
        keywords = result["keywords"]
        # Debe agrupar "datos personales" como una frase
        assert any("datos" in kw and "personales" in kw for kw in keywords)

    def test_long_phrase_sub_strategy(self):
        """Frases de 3+ palabras generan sub-estrategia con las últimas 2 palabras."""
        result = _extract_with_heuristics("protección datos personales")
        searches = result["searches"]
        assert len(searches) >= 2
        # Debe haber un regex con las últimas 2 palabras
        assert any("DATOS" in s and "PERSONALES" in s for s in searches)

    def test_stopwords_removed(self):
        result = _extract_with_heuristics(
            "¿Cuáles son las normas sobre compras públicas?"
        )
        keywords = result["keywords"]
        # "cuáles", "son", "las", "normas", "sobre" son stopwords
        assert not any(kw in ("cuáles", "son", "las", "sobre") for kw in keywords)
        assert any("compras" in kw for kw in keywords)

    def test_regex_uppercase(self):
        result = _extract_with_heuristics("teletrabajo")
        for s in result["searches"]:
            assert s == s.upper()

    def test_accents_normalized_in_regex(self):
        result = _extract_with_heuristics("protección")
        # En el regex, la Ó debería quedar normalizada
        for s in result["searches"]:
            assert "Ó" not in s

    def test_tipo_norma_decreto(self):
        result = _extract_with_heuristics("¿Qué decreto regula esto?")
        assert result["tipo_norma"] == "Decreto"

    def test_tipo_norma_resolucion(self):
        result = _extract_with_heuristics("busca una resolución sobre medioambiente")
        assert result["tipo_norma"] == "Resolución"

    def test_tipo_norma_none_by_default(self):
        result = _extract_with_heuristics("¿Qué dice sobre teletrabajo?")
        assert result["tipo_norma"] is None

    def test_empty_question_returns_wildcard(self):
        result = _extract_with_heuristics("")
        assert result["searches"] == [".*"]

    def test_result_structure(self):
        result = _extract_with_heuristics("cualquier pregunta")
        assert "keywords" in result
        assert "searches" in result
        assert "tipo_norma" in result
        assert isinstance(result["keywords"], list)
        assert isinstance(result["searches"], list)


class TestExtractSearchParams:
    """Tests para extract_search_params (dispatch LLM vs heurísticas)."""

    def test_without_api_key_uses_heuristics(self):
        """Sin API key, debe usar heurísticas."""
        result = extract_search_params("teletrabajo", api_key=None)
        assert "keywords" in result
        assert "searches" in result

    @patch.dict("os.environ", {}, clear=True)
    def test_no_env_key_uses_heuristics(self):
        """Sin OPENAI_API_KEY en env, debe usar heurísticas."""
        result = extract_search_params("teletrabajo")
        assert "keywords" in result

    @patch("leychile.nlp._extract_with_llm")
    def test_with_api_key_uses_llm(self, mock_llm):
        mock_llm.return_value = {
            "keywords": ["teletrabajo"],
            "searches": ["TELETRABAJO"],
            "tipo_norma": None,
        }
        result = extract_search_params("teletrabajo", api_key="sk-fake")
        mock_llm.assert_called_once_with("teletrabajo", "sk-fake", "gpt-4o-mini")
        assert result["keywords"] == ["teletrabajo"]

    @patch("leychile.nlp._extract_with_llm")
    def test_custom_model(self, mock_llm):
        mock_llm.return_value = {
            "keywords": [],
            "searches": [],
            "tipo_norma": None,
        }
        extract_search_params("test", api_key="sk-fake", model="gpt-4o")
        mock_llm.assert_called_once_with("test", "sk-fake", "gpt-4o")
