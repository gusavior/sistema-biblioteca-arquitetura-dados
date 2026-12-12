"""Exceções personalizadas para o Sistema de Gerenciamento de Biblioteca.

Centralizar as exceções de domínio facilita o tratamento de erros na interface
de usuário e torna as regras de negócio explícitas e testáveis.
"""


class BibliotecaError(Exception):
    """Exceção base para todos os erros do sistema da biblioteca."""


class DadosInvalidosError(BibliotecaError):
    """Lançada quando um dado informado não atende às regras de validação."""


class RegistroDuplicadoError(BibliotecaError):
    """Lançada quando há tentativa de cadastrar um registro já existente."""


class LivroNaoEncontradoError(BibliotecaError):
    """Lançada quando um livro solicitado não é localizado no acervo."""


class UsuarioNaoEncontradoError(BibliotecaError):
    """Lançada quando um usuário solicitado não está cadastrado."""


class LivroIndisponivelError(BibliotecaError):
    """Lançada ao tentar emprestar um livro sem cópias disponíveis."""


class EmprestimoNaoEncontradoError(BibliotecaError):
    """Lançada quando um registro de empréstimo não é encontrado."""


class EmprestimoJaDevolvidoError(BibliotecaError):
    """Lançada ao tentar devolver um empréstimo que já foi concluído."""
