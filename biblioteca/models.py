"""Modelos de domínio do Sistema de Gerenciamento de Biblioteca.

Define as entidades principais utilizando princípios de Programação Orientada
a Objetos (POO): encapsulamento, validação de invariantes e serialização.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from biblioteca.exceptions import (
    DadosInvalidosError,
    EmprestimoJaDevolvidoError,
    LivroIndisponivelError,
)


def _validar_texto_obrigatorio(valor: str, nome_campo: str) -> str:
    """Valida e normaliza um campo textual obrigatório."""
    if not isinstance(valor, str) or not valor.strip():
        raise DadosInvalidosError(f"O campo '{nome_campo}' é obrigatório e não pode estar vazio.")
    return valor.strip()


class Livro:
    """Representa um livro catalogado no acervo da biblioteca."""

    def __init__(
        self,
        codigo: int,
        titulo: str,
        autor: str,
        ano_publicacao: int,
        total_copias: int,
        copias_disponiveis: Optional[int] = None,
    ) -> None:
        if not isinstance(codigo, int) or isinstance(codigo, bool) or codigo <= 0:
            raise DadosInvalidosError("O código do livro deve ser um número inteiro positivo.")

        self._codigo = codigo
        self.titulo = titulo
        self.autor = autor
        self.ano_publicacao = ano_publicacao

        if not isinstance(total_copias, int) or isinstance(total_copias, bool) or total_copias < 1:
            raise DadosInvalidosError("O número de cópias deve ser um inteiro maior ou igual a 1.")
        self._total_copias = total_copias

        if copias_disponiveis is None:
            self._copias_disponiveis = total_copias
        else:
            if (
                not isinstance(copias_disponiveis, int)
                or isinstance(copias_disponiveis, bool)
                or copias_disponiveis < 0
                or copias_disponiveis > total_copias
            ):
                raise DadosInvalidosError(
                    "O número de cópias disponíveis deve estar entre 0 e o total de cópias."
                )
            self._copias_disponiveis = copias_disponiveis

    @property
    def codigo(self) -> int:
        """Retorna o código identificador único do livro."""
        return self._codigo

    @property
    def titulo(self) -> str:
        """Retorna o título do livro."""
        return self._titulo

    @titulo.setter
    def titulo(self, valor: str) -> None:
        self._titulo = _validar_texto_obrigatorio(valor, "título")

    @property
    def autor(self) -> str:
        """Retorna o nome do autor do livro."""
        return self._autor

    @autor.setter
    def autor(self, valor: str) -> None:
        self._autor = _validar_texto_obrigatorio(valor, "autor")

    @property
    def ano_publicacao(self) -> int:
        """Retorna o ano de publicação do livro."""
        return self._ano_publicacao

    @ano_publicacao.setter
    def ano_publicacao(self, valor: int) -> None:
        ano_atual = datetime.now().year
        if (
            not isinstance(valor, int)
            or isinstance(valor, bool)
            or valor <= 0
            or valor > ano_atual + 1
        ):
            raise DadosInvalidosError(
                f"O ano de publicação deve ser um inteiro válido entre 1 e {ano_atual + 1}."
            )
        self._ano_publicacao = valor

    @property
    def total_copias(self) -> int:
        """Retorna a quantidade total de cópias pertencentes ao acervo."""
        return self._total_copias

    @property
    def copias_disponiveis(self) -> int:
        """Retorna a quantidade de cópias disponíveis para empréstimo."""
        return self._copias_disponiveis

    @property
    def copias_emprestadas(self) -> int:
        """Retorna a quantidade de cópias atualmente emprestadas."""
        return self._total_copias - self._copias_disponiveis

    def esta_disponivel(self) -> bool:
        """Indica se há pelo menos uma cópia disponível para empréstimo."""
        return self._copias_disponiveis > 0

    def emprestar_copia(self) -> None:
        """Decrementa em uma unidade o número de cópias disponíveis."""
        if not self.esta_disponivel():
            raise LivroIndisponivelError(
                f"O livro '{self.titulo}' (código {self.codigo}) não possui cópias disponíveis."
            )
        self._copias_disponiveis -= 1

    def devolver_copia(self) -> None:
        """Incrementa em uma unidade o número de cópias disponíveis."""
        if self._copias_disponiveis >= self._total_copias:
            raise DadosInvalidosError(
                f"Todas as cópias do livro '{self.titulo}' já estão disponíveis no acervo."
            )
        self._copias_disponiveis += 1

    def adicionar_copias(self, quantidade: int) -> None:
        """Adiciona novas cópias ao acervo do livro."""
        if not isinstance(quantidade, int) or isinstance(quantidade, bool) or quantidade < 1:
            raise DadosInvalidosError("A quantidade de cópias a adicionar deve ser maior que zero.")
        self._total_copias += quantidade
        self._copias_disponiveis += quantidade

    def to_dict(self) -> Dict[str, Any]:
        """Converte o objeto Livro para um dicionário serializável em JSON."""
        return {
            "codigo": self.codigo,
            "titulo": self.titulo,
            "autor": self.autor,
            "ano_publicacao": self.ano_publicacao,
            "total_copias": self.total_copias,
            "copias_disponiveis": self.copias_disponiveis,
        }

    @classmethod
    def from_dict(cls, dados: Dict[str, Any]) -> Livro:
        """Reconstrói um objeto Livro a partir de um dicionário."""
        return cls(
            codigo=int(dados["codigo"]),
            titulo=str(dados["titulo"]),
            autor=str(dados["autor"]),
            ano_publicacao=int(dados["ano_publicacao"]),
            total_copias=int(dados["total_copias"]),
            copias_disponiveis=int(dados["copias_disponiveis"]),
        )

    def __str__(self) -> str:
        return (
            f"[{self.codigo}] {self.titulo} — {self.autor} ({self.ano_publicacao}) | "
            f"Disponíveis: {self.copias_disponiveis}/{self.total_copias}"
        )


class Usuario:
    """Representa um usuário cadastrado na biblioteca."""

    def __init__(self, numero_identificacao: str, nome: str, contato: str) -> None:
        self._numero_identificacao = _validar_texto_obrigatorio(
            numero_identificacao, "número de identificação"
        )
        self.nome = nome
        self.contato = contato

    @property
    def numero_identificacao(self) -> str:
        """Retorna o identificador único do usuário (ex.: matrícula, RG ou CPF)."""
        return self._numero_identificacao

    @property
    def nome(self) -> str:
        """Retorna o nome completo do usuário."""
        return self._nome

    @nome.setter
    def nome(self, valor: str) -> None:
        self._nome = _validar_texto_obrigatorio(valor, "nome")

    @property
    def contato(self) -> str:
        """Retorna o contato do usuário (telefone ou e-mail)."""
        return self._contato

    @contato.setter
    def contato(self, valor: str) -> None:
        self._contato = _validar_texto_obrigatorio(valor, "contato")

    def to_dict(self) -> Dict[str, Any]:
        """Converte o objeto Usuario para um dicionário serializável em JSON."""
        return {
            "numero_identificacao": self.numero_identificacao,
            "nome": self.nome,
            "contato": self.contato,
        }

    @classmethod
    def from_dict(cls, dados: Dict[str, Any]) -> Usuario:
        """Reconstrói um objeto Usuario a partir de um dicionário."""
        return cls(
            numero_identificacao=str(dados["numero_identificacao"]),
            nome=str(dados["nome"]),
            contato=str(dados["contato"]),
        )

    def __str__(self) -> str:
        return f"[{self.numero_identificacao}] {self.nome} | Contato: {self.contato}"


class Emprestimo:
    """Representa um empréstimo de um livro realizado por um usuário."""

    def __init__(
        self,
        id_emprestimo: int,
        codigo_livro: int,
        id_usuario: str,
        data_emprestimo: Optional[str] = None,
        data_devolucao: Optional[str] = None,
    ) -> None:
        if not isinstance(id_emprestimo, int) or isinstance(id_emprestimo, bool) or id_emprestimo <= 0:
            raise DadosInvalidosError("O ID do empréstimo deve ser um inteiro positivo.")
        if not isinstance(codigo_livro, int) or isinstance(codigo_livro, bool) or codigo_livro <= 0:
            raise DadosInvalidosError("O código do livro deve ser um inteiro positivo.")

        self._id_emprestimo = id_emprestimo
        self._codigo_livro = codigo_livro
        self._id_usuario = _validar_texto_obrigatorio(id_usuario, "número de identificação")
        self._data_emprestimo = data_emprestimo or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._data_devolucao = data_devolucao

    @property
    def id_emprestimo(self) -> int:
        """Retorna o identificador único do empréstimo."""
        return self._id_emprestimo

    @property
    def codigo_livro(self) -> int:
        """Retorna o código do livro emprestado."""
        return self._codigo_livro

    @property
    def id_usuario(self) -> str:
        """Retorna o número de identificação do usuário solicitante."""
        return self._id_usuario

    @property
    def data_emprestimo(self) -> str:
        """Retorna a data e hora em que o empréstimo foi registrado."""
        return self._data_emprestimo

    @property
    def data_devolucao(self) -> Optional[str]:
        """Retorna a data e hora da devolução, ou None caso ainda esteja ativo."""
        return self._data_devolucao

    @property
    def ativo(self) -> bool:
        """Indica se o empréstimo ainda está em aberto (não devolvido)."""
        return self._data_devolucao is None

    def registrar_devolucao(self, data_devolucao: Optional[str] = None) -> None:
        """Marca o empréstimo como devolvido na data informada ou atual."""
        if not self.ativo:
            raise EmprestimoJaDevolvidoError(
                f"O empréstimo #{self.id_emprestimo} já foi devolvido em {self._data_devolucao}."
            )
        self._data_devolucao = data_devolucao or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self) -> Dict[str, Any]:
        """Converte o objeto Emprestimo para um dicionário serializável em JSON."""
        return {
            "id_emprestimo": self.id_emprestimo,
            "codigo_livro": self.codigo_livro,
            "id_usuario": self.id_usuario,
            "data_emprestimo": self.data_emprestimo,
            "data_devolucao": self.data_devolucao,
        }

    @classmethod
    def from_dict(cls, dados: Dict[str, Any]) -> Emprestimo:
        """Reconstrói um objeto Emprestimo a partir de um dicionário."""
        return cls(
            id_emprestimo=int(dados["id_emprestimo"]),
            codigo_livro=int(dados["codigo_livro"]),
            id_usuario=str(dados["id_usuario"]),
            data_emprestimo=str(dados["data_emprestimo"]),
            data_devolucao=dados.get("data_devolucao"),
        )

    def __str__(self) -> str:
        status = "Ativo" if self.ativo else f"Devolvido em {self.data_devolucao}"
        return (
            f"Empréstimo #{self.id_emprestimo} | Livro: {self.codigo_livro} | "
            f"Usuário: {self.id_usuario} | Retirado em: {self.data_emprestimo} | Status: {status}"
        )
