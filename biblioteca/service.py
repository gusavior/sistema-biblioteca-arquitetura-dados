"""Camada de serviço (regras de negócio) do Sistema de Gerenciamento de Biblioteca.

Centraliza as operações de catalogação, cadastro de usuários, empréstimos,
devoluções, consultas e geração de relatórios.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from biblioteca.exceptions import (
    DadosInvalidosError,
    EmprestimoNaoEncontradoError,
    LivroNaoEncontradoError,
    RegistroDuplicadoError,
    UsuarioNaoEncontradoError,
)
from biblioteca.models import Emprestimo, Livro, Usuario
from biblioteca.storage import RepositorioJSON


class SistemaBiblioteca:
    """Gerencia o acervo de livros, usuários e o ciclo de empréstimos."""

    def __init__(self, repositorio: Optional[RepositorioJSON] = None) -> None:
        self._repositorio = repositorio
        self._livros: Dict[int, Livro] = {}
        self._usuarios: Dict[str, Usuario] = {}
        self._emprestimos: Dict[int, Emprestimo] = {}
        self._proximo_codigo_livro: int = 1
        self._proximo_id_emprestimo: int = 1

        if self._repositorio is not None:
            self._carregar_dados()

    # ------------------------------------------------------------------
    # Persistência
    # ------------------------------------------------------------------

    def _salvar_dados(self) -> None:
        """Persiste o estado atual caso um repositório tenha sido configurado."""
        if self._repositorio is None:
            return
        estado = {
            "proximo_codigo_livro": self._proximo_codigo_livro,
            "proximo_id_emprestimo": self._proximo_id_emprestimo,
            "livros": [livro.to_dict() for livro in self._livros.values()],
            "usuarios": [usuario.to_dict() for usuario in self._usuarios.values()],
            "emprestimos": [emp.to_dict() for emp in self._emprestimos.values()],
        }
        self._repositorio.salvar(estado)

    def _carregar_dados(self) -> None:
        """Carrega o estado previamente salvo no repositório, se existir."""
        if self._repositorio is None:
            return
        dados = self._repositorio.carregar()
        if not dados:
            return

        self._livros = {
            livro.codigo: livro
            for livro in (Livro.from_dict(item) for item in dados.get("livros", []))
        }
        self._usuarios = {
            usuario.numero_identificacao.lower(): usuario
            for usuario in (Usuario.from_dict(item) for item in dados.get("usuarios", []))
        }
        self._emprestimos = {
            emp.id_emprestimo: emp
            for emp in (Emprestimo.from_dict(item) for item in dados.get("emprestimos", []))
        }

        maior_codigo_livro = max(self._livros.keys(), default=0)
        maior_id_emprestimo = max(self._emprestimos.keys(), default=0)
        self._proximo_codigo_livro = max(
            int(dados.get("proximo_codigo_livro", 1)), maior_codigo_livro + 1
        )
        self._proximo_id_emprestimo = max(
            int(dados.get("proximo_id_emprestimo", 1)), maior_id_emprestimo + 1
        )

    # ------------------------------------------------------------------
    # Cadastro e gestão de livros
    # ------------------------------------------------------------------

    def cadastrar_livro(
        self,
        titulo: str,
        autor: str,
        ano_publicacao: int,
        total_copias: int,
    ) -> Livro:
        """Cadastra um novo livro no acervo e retorna a instância criada."""
        novo_livro = Livro(
            codigo=self._proximo_codigo_livro,
            titulo=titulo,
            autor=autor,
            ano_publicacao=ano_publicacao,
            total_copias=total_copias,
        )

        # Evita duplicidade exata de título + autor + ano
        for existente in self._livros.values():
            if (
                existente.titulo.casefold() == novo_livro.titulo.casefold()
                and existente.autor.casefold() == novo_livro.autor.casefold()
                and existente.ano_publicacao == novo_livro.ano_publicacao
            ):
                raise RegistroDuplicadoError(
                    f"O livro '{novo_livro.titulo}' de {novo_livro.autor} "
                    f"({novo_livro.ano_publicacao}) já está cadastrado com o código {existente.codigo}."
                )

        self._livros[novo_livro.codigo] = novo_livro
        self._proximo_codigo_livro += 1
        self._salvar_dados()
        return novo_livro

    def adicionar_copias_livro(self, codigo_livro: int, quantidade: int) -> Livro:
        """Adiciona novas cópias a um livro já existente no acervo."""
        livro = self.obter_livro(codigo_livro)
        livro.adicionar_copias(quantidade)
        self._salvar_dados()
        return livro

    def obter_livro(self, codigo_livro: int) -> Livro:
        """Busca um livro pelo código identificador ou lança LivroNaoEncontradoError."""
        livro = self._livros.get(codigo_livro)
        if livro is None:
            raise LivroNaoEncontradoError(
                f"Nenhum livro encontrado com o código {codigo_livro}."
            )
        return livro

    # ------------------------------------------------------------------
    # Cadastro e gestão de usuários
    # ------------------------------------------------------------------

    def cadastrar_usuario(
        self,
        numero_identificacao: str,
        nome: str,
        contato: str,
    ) -> Usuario:
        """Cadastra um novo usuário da biblioteca e retorna a instância criada."""
        usuario = Usuario(
            numero_identificacao=numero_identificacao,
            nome=nome,
            contato=contato,
        )
        chave = usuario.numero_identificacao.lower()
        if chave in self._usuarios:
            raise RegistroDuplicadoError(
                f"Já existe um usuário cadastrado com a identificação '{usuario.numero_identificacao}'."
            )

        self._usuarios[chave] = usuario
        self._salvar_dados()
        return usuario

    def obter_usuario(self, numero_identificacao: str) -> Usuario:
        """Busca um usuário pelo número de identificação ou lança UsuarioNaoEncontradoError."""
        if not isinstance(numero_identificacao, str) or not numero_identificacao.strip():
            raise DadosInvalidosError("O número de identificação do usuário não pode estar vazio.")
        chave = numero_identificacao.strip().lower()
        usuario = self._usuarios.get(chave)
        if usuario is None:
            raise UsuarioNaoEncontradoError(
                f"Nenhum usuário encontrado com a identificação '{numero_identificacao.strip()}'."
            )
        return usuario

    # ------------------------------------------------------------------
    # Empréstimo e devolução de livros
    # ------------------------------------------------------------------

    def realizar_emprestimo(self, codigo_livro: int, id_usuario: str) -> Emprestimo:
        """Registra o empréstimo de um livro disponível para um usuário cadastrado.

        Valida a existência do livro e do usuário, verifica a disponibilidade
        e atualiza o número de cópias disponíveis.
        """
        livro = self.obter_livro(codigo_livro)
        usuario = self.obter_usuario(id_usuario)

        # Valida disponibilidade e decrementa o número de cópias
        livro.emprestar_copia()

        emprestimo = Emprestimo(
            id_emprestimo=self._proximo_id_emprestimo,
            codigo_livro=livro.codigo,
            id_usuario=usuario.numero_identificacao,
        )
        self._emprestimos[emprestimo.id_emprestimo] = emprestimo
        self._proximo_id_emprestimo += 1
        self._salvar_dados()
        return emprestimo

    def realizar_devolucao(self, id_emprestimo: int) -> Emprestimo:
        """Registra a devolução de um empréstimo ativo e atualiza as cópias disponíveis."""
        emprestimo = self._emprestimos.get(id_emprestimo)
        if emprestimo is None:
            raise EmprestimoNaoEncontradoError(
                f"Nenhum empréstimo encontrado com o ID #{id_emprestimo}."
            )

        livro = self.obter_livro(emprestimo.codigo_livro)
        emprestimo.registrar_devolucao()
        livro.devolver_copia()
        self._salvar_dados()
        return emprestimo

    # ------------------------------------------------------------------
    # Consulta de livros
    # ------------------------------------------------------------------

    def consultar_livros(
        self,
        titulo: Optional[str] = None,
        autor: Optional[str] = None,
        ano_publicacao: Optional[int] = None,
    ) -> List[Livro]:
        """Consulta livros por título, autor e/ou ano de publicação.

        As buscas por título e autor são parciais e não diferenciam maiúsculas
        de minúsculas; a busca por ano exige correspondência exata.
        """
        if titulo is None and autor is None and ano_publicacao is None:
            raise DadosInvalidosError(
                "Informe ao menos um critério de consulta (título, autor ou ano de publicação)."
            )

        termo_titulo = titulo.strip().casefold() if titulo is not None else None
        termo_autor = autor.strip().casefold() if autor is not None else None

        if termo_titulo == "":
            termo_titulo = None
        if termo_autor == "":
            termo_autor = None

        if termo_titulo is None and termo_autor is None and ano_publicacao is None:
            raise DadosInvalidosError(
                "Informe ao menos um critério de consulta não vazio."
            )

        resultados: List[Livro] = []
        for livro in self._livros.values():
            if termo_titulo is not None and termo_titulo not in livro.titulo.casefold():
                continue
            if termo_autor is not None and termo_autor not in livro.autor.casefold():
                continue
            if ano_publicacao is not None and livro.ano_publicacao != ano_publicacao:
                continue
            resultados.append(livro)

        return sorted(resultados, key=lambda l: l.codigo)

    def consultar_por_titulo(self, titulo: str) -> List[Livro]:
        """Atalho para consultar livros por título."""
        return self.consultar_livros(titulo=titulo)

    def consultar_por_autor(self, autor: str) -> List[Livro]:
        """Atalho para consultar livros por autor."""
        return self.consultar_livros(autor=autor)

    def consultar_por_ano(self, ano_publicacao: int) -> List[Livro]:
        """Atalho para consultar livros por ano de publicação."""
        return self.consultar_livros(ano_publicacao=ano_publicacao)

    # ------------------------------------------------------------------
    # Relatórios
    # ------------------------------------------------------------------

    def listar_todos_livros(self) -> List[Livro]:
        """Retorna todos os livros cadastrados ordenados por código."""
        return sorted(self._livros.values(), key=lambda l: l.codigo)

    def relatorio_livros_disponiveis(self) -> List[Livro]:
        """Retorna a lista de livros que possuem ao menos uma cópia disponível."""
        return sorted(
            (livro for livro in self._livros.values() if livro.esta_disponivel()),
            key=lambda l: l.codigo,
        )

    def relatorio_livros_emprestados(self) -> List[Dict[str, Any]]:
        """Retorna os empréstimos ativos enriquecidos com dados do livro e do usuário."""
        registros: List[Dict[str, Any]] = []
        for emp in sorted(self._emprestimos.values(), key=lambda e: e.id_emprestimo):
            if not emp.ativo:
                continue
            livro = self._livros.get(emp.codigo_livro)
            usuario = self._usuarios.get(emp.id_usuario.lower())
            registros.append(
                {
                    "id_emprestimo": emp.id_emprestimo,
                    "codigo_livro": emp.codigo_livro,
                    "titulo_livro": livro.titulo if livro else "(Livro removido)",
                    "autor_livro": livro.autor if livro else "-",
                    "id_usuario": emp.id_usuario,
                    "nome_usuario": usuario.nome if usuario else "(Usuário removido)",
                    "contato_usuario": usuario.contato if usuario else "-",
                    "data_emprestimo": emp.data_emprestimo,
                }
            )
        return registros

    def relatorio_usuarios_cadastrados(self) -> List[Dict[str, Any]]:
        """Retorna os usuários cadastrados junto à contagem de empréstimos ativos."""
        ativos_por_usuario: Dict[str, int] = {}
        for emp in self._emprestimos.values():
            if emp.ativo:
                chave = emp.id_usuario.lower()
                ativos_por_usuario[chave] = ativos_por_usuario.get(chave, 0) + 1

        registros: List[Dict[str, Any]] = []
        for usuario in sorted(self._usuarios.values(), key=lambda u: u.nome.casefold()):
            registros.append(
                {
                    "numero_identificacao": usuario.numero_identificacao,
                    "nome": usuario.nome,
                    "contato": usuario.contato,
                    "emprestimos_ativos": ativos_por_usuario.get(
                        usuario.numero_identificacao.lower(), 0
                    ),
                }
            )
        return registros

    def relatorio_historico_emprestimos(self) -> List[Dict[str, Any]]:
        """Retorna o histórico completo de empréstimos (ativos e devolvidos)."""
        registros: List[Dict[str, Any]] = []
        for emp in sorted(self._emprestimos.values(), key=lambda e: e.id_emprestimo):
            livro = self._livros.get(emp.codigo_livro)
            usuario = self._usuarios.get(emp.id_usuario.lower())
            registros.append(
                {
                    "id_emprestimo": emp.id_emprestimo,
                    "codigo_livro": emp.codigo_livro,
                    "titulo_livro": livro.titulo if livro else "(Livro removido)",
                    "id_usuario": emp.id_usuario,
                    "nome_usuario": usuario.nome if usuario else "(Usuário removido)",
                    "data_emprestimo": emp.data_emprestimo,
                    "data_devolucao": emp.data_devolucao,
                    "status": "Ativo" if emp.ativo else "Devolvido",
                }
            )
        return registros

    def gerar_resumo_geral(self) -> Dict[str, int]:
        """Retorna indicadores gerais consolidados do acervo e movimentações."""
        total_copias = sum(l.total_copias for l in self._livros.values())
        copias_disponiveis = sum(l.copias_disponiveis for l in self._livros.values())
        emprestimos_ativos = sum(1 for e in self._emprestimos.values() if e.ativo)
        devolucoes_concluidas = sum(1 for e in self._emprestimos.values() if not e.ativo)

        return {
            "total_titulos": len(self._livros),
            "total_copias": total_copias,
            "copias_disponiveis": copias_disponiveis,
            "copias_emprestadas": total_copias - copias_disponiveis,
            "total_usuarios": len(self._usuarios),
            "emprestimos_ativos": emprestimos_ativos,
            "devolucoes_concluidas": devolucoes_concluidas,
        }
