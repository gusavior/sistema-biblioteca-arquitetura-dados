"""Módulo de persistência em arquivo JSON para o sistema da biblioteca.

Permite salvar e carregar o estado completo do acervo, usuários e empréstimos
sem depender de bibliotecas externas.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from biblioteca.exceptions import BibliotecaError


class RepositorioJSON:
    """Responsável pela leitura e escrita dos dados da biblioteca em JSON."""

    def __init__(self, caminho_arquivo: str | Path) -> None:
        self._caminho = Path(caminho_arquivo)

    @property
    def caminho(self) -> Path:
        """Retorna o caminho do arquivo JSON utilizado para persistência."""
        return self._caminho

    def salvar(self, dados: Dict[str, Any]) -> None:
        """Salva os dados da biblioteca em formato JSON com codificação UTF-8."""
        try:
            self._caminho.parent.mkdir(parents=True, exist_ok=True)
            with self._caminho.open("w", encoding="utf-8") as arquivo:
                json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        except OSError as exc:
            raise BibliotecaError(
                f"Não foi possível salvar os dados em '{self._caminho}': {exc}"
            ) from exc

    def carregar(self) -> Optional[Dict[str, Any]]:
        """Carrega os dados salvos ou retorna None se o arquivo ainda não existir."""
        if not self._caminho.exists():
            return None
        try:
            with self._caminho.open("r", encoding="utf-8") as arquivo:
                dados = json.load(arquivo)
            if not isinstance(dados, dict):
                raise BibliotecaError("O arquivo de dados está corrompido (estrutura inválida).")
            return dados
        except (OSError, json.JSONDecodeError) as exc:
            raise BibliotecaError(
                f"Não foi possível carregar os dados de '{self._caminho}': {exc}"
            ) from exc
