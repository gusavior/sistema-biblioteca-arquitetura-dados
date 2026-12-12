"""Testes unitários e de integração para o Sistema de Gerenciamento de Biblioteca."""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from biblioteca.cli import InterfaceConsole
from biblioteca.exceptions import (
    BibliotecaError,
    DadosInvalidosError,
    EmprestimoJaDevolvidoError,
    EmprestimoNaoEncontradoError,
    LivroIndisponivelError,
    LivroNaoEncontradoError,
    RegistroDuplicadoError,
    UsuarioNaoEncontradoError,
)
from biblioteca.service import SistemaBiblioteca
from biblioteca.storage import RepositorioJSON


class TestCadastroLivros(unittest.TestCase):
    """Testa o cadastro e validação de livros no acervo."""

    def setUp(self) -> None:
        self.sistema = SistemaBiblioteca()

    def test_cadastrar_livro_valido(self) -> None:
        livro = self.sistema.cadastrar_livro("Dom Casmurro", "Machado de Assis", 1899, 3)
        self.assertEqual(livro.codigo, 1)
        self.assertEqual(livro.titulo, "Dom Casmurro")
        self.assertEqual(livro.autor, "Machado de Assis")
        self.assertEqual(livro.ano_publicacao, 1899)
        self.assertEqual(livro.total_copias, 3)
        self.assertEqual(livro.copias_disponiveis, 3)
        self.assertTrue(livro.esta_disponivel())

    def test_cadastrar_livro_campos_invalidos(self) -> None:
        with self.assertRaises(DadosInvalidosError):
            self.sistema.cadastrar_livro("   ", "Autor", 2000, 1)
        with self.assertRaises(DadosInvalidosError):
            self.sistema.cadastrar_livro("Título", "", 2000, 1)
        with self.assertRaises(DadosInvalidosError):
            self.sistema.cadastrar_livro("Título", "Autor", 0, 1)
        with self.assertRaises(DadosInvalidosError):
            self.sistema.cadastrar_livro("Título", "Autor", 3000, 1)
        with self.assertRaises(DadosInvalidosError):
            self.sistema.cadastrar_livro("Título", "Autor", 2000, 0)

    def test_nao_permite_livro_duplicado(self) -> None:
        self.sistema.cadastrar_livro("Dom Casmurro", "Machado de Assis", 1899, 2)
        with self.assertRaises(RegistroDuplicadoError):
            self.sistema.cadastrar_livro("dom casmurro", "MACHADO DE ASSIS", 1899, 1)

    def test_adicionar_copias_livro(self) -> None:
        livro = self.sistema.cadastrar_livro("Clean Code", "Robert C. Martin", 2008, 1)
        self.sistema.adicionar_copias_livro(livro.codigo, 2)
        self.assertEqual(livro.total_copias, 3)
        self.assertEqual(livro.copias_disponiveis, 3)

        with self.assertRaises(DadosInvalidosError):
            self.sistema.adicionar_copias_livro(livro.codigo, 0)


class TestCadastroUsuarios(unittest.TestCase):
    """Testa o cadastro e validação de usuários da biblioteca."""

    def setUp(self) -> None:
        self.sistema = SistemaBiblioteca()

    def test_cadastrar_usuario_valido(self) -> None:
        usuario = self.sistema.cadastrar_usuario("USR-01", "Ana Silva", "ana@email.com")
        self.assertEqual(usuario.numero_identificacao, "USR-01")
        self.assertEqual(usuario.nome, "Ana Silva")
        self.assertEqual(usuario.contato, "ana@email.com")

    def test_nao_permite_usuario_duplicado_case_insensitive(self) -> None:
        self.sistema.cadastrar_usuario("USR-01", "Ana Silva", "ana@email.com")
        with self.assertRaises(RegistroDuplicadoError):
            self.sistema.cadastrar_usuario("usr-01", "Outra Pessoa", "outro@email.com")

    def test_cadastrar_usuario_campos_invalidos(self) -> None:
        with self.assertRaises(DadosInvalidosError):
            self.sistema.cadastrar_usuario("", "Ana", "ana@email.com")
        with self.assertRaises(DadosInvalidosError):
            self.sistema.cadastrar_usuario("USR-02", "   ", "ana@email.com")
        with self.assertRaises(DadosInvalidosError):
            self.sistema.cadastrar_usuario("USR-02", "Ana", "")


class TestEmprestimoEDevolucao(unittest.TestCase):
    """Testa o fluxo completo de empréstimos, devoluções e exceções associadas."""

    def setUp(self) -> None:
        self.sistema = SistemaBiblioteca()
        self.livro = self.sistema.cadastrar_livro("Python Fluente", "Luciano Ramalho", 2023, 2)
        self.usuario1 = self.sistema.cadastrar_usuario("U001", "Carlos", "carlos@email.com")
        self.usuario2 = self.sistema.cadastrar_usuario("U002", "Mariana", "mariana@email.com")

    def test_realizar_emprestimo_e_atualizar_copias(self) -> None:
        emp = self.sistema.realizar_emprestimo(self.livro.codigo, self.usuario1.numero_identificacao)
        self.assertTrue(emp.ativo)
        self.assertEqual(self.livro.copias_disponiveis, 1)
        self.assertEqual(self.livro.copias_emprestadas, 1)

    def test_emprestimo_falha_quando_sem_copias_disponiveis(self) -> None:
        self.sistema.realizar_emprestimo(self.livro.codigo, self.usuario1.numero_identificacao)
        self.sistema.realizar_emprestimo(self.livro.codigo, self.usuario2.numero_identificacao)
        self.assertEqual(self.livro.copias_disponiveis, 0)
        self.assertFalse(self.livro.esta_disponivel())

        with self.assertRaises(LivroIndisponivelError):
            self.sistema.realizar_emprestimo(self.livro.codigo, self.usuario1.numero_identificacao)

    def test_emprestimo_livro_ou_usuario_inexistente(self) -> None:
        with self.assertRaises(LivroNaoEncontradoError):
            self.sistema.realizar_emprestimo(999, self.usuario1.numero_identificacao)

        with self.assertRaises(UsuarioNaoEncontradoError):
            self.sistema.realizar_emprestimo(self.livro.codigo, "INEXISTENTE")

    def test_devolucao_restaura_copias_e_bloqueia_devolucao_duplicada(self) -> None:
        emp = self.sistema.realizar_emprestimo(self.livro.codigo, self.usuario1.numero_identificacao)
        self.assertEqual(self.livro.copias_disponiveis, 1)

        devolvido = self.sistema.realizar_devolucao(emp.id_emprestimo)
        self.assertFalse(devolvido.ativo)
        self.assertIsNotNone(devolvido.data_devolucao)
        self.assertEqual(self.livro.copias_disponiveis, 2)

        with self.assertRaises(EmprestimoJaDevolvidoError):
            self.sistema.realizar_devolucao(emp.id_emprestimo)

    def test_devolucao_emprestimo_inexistente(self) -> None:
        with self.assertRaises(EmprestimoNaoEncontradoError):
            self.sistema.realizar_devolucao(404)


class TestConsultasERelatorios(unittest.TestCase):
    """Testa consultas por título, autor, ano e todos os relatórios."""

    def setUp(self) -> None:
        self.sistema = SistemaBiblioteca()
        self.l1 = self.sistema.cadastrar_livro("Dom Casmurro", "Machado de Assis", 1899, 1)
        self.l2 = self.sistema.cadastrar_livro(
            "Memórias Póstumas de Brás Cubas", "Machado de Assis", 1881, 2
        )
        self.l3 = self.sistema.cadastrar_livro("Capitães da Areia", "Jorge Amado", 1937, 2)
        self.u1 = self.sistema.cadastrar_usuario("U01", "João", "joao@email.com")
        self.u2 = self.sistema.cadastrar_usuario("U02", "Beatriz", "bia@email.com")

    def test_consulta_por_titulo_autor_e_ano(self) -> None:
        por_titulo = self.sistema.consultar_por_titulo("casmurro")
        self.assertEqual([l.codigo for l in por_titulo], [self.l1.codigo])

        por_autor = self.sistema.consultar_por_autor("machado")
        self.assertEqual([l.codigo for l in por_autor], [self.l1.codigo, self.l2.codigo])

        por_ano = self.sistema.consultar_por_ano(1937)
        self.assertEqual([l.codigo for l in por_ano], [self.l3.codigo])

        combinada = self.sistema.consultar_livros(autor="Machado", ano_publicacao=1881)
        self.assertEqual([l.codigo for l in combinada], [self.l2.codigo])

        sem_resultado = self.sistema.consultar_por_titulo("Inexistente")
        self.assertEqual(sem_resultado, [])

    def test_consulta_sem_criterios_lanca_erro(self) -> None:
        with self.assertRaises(DadosInvalidosError):
            self.sistema.consultar_livros()
        with self.assertRaises(DadosInvalidosError):
            self.sistema.consultar_livros(titulo="   ")

    def test_relatorios_consistentes(self) -> None:
        emp1 = self.sistema.realizar_emprestimo(self.l1.codigo, self.u1.numero_identificacao)
        emp2 = self.sistema.realizar_emprestimo(self.l2.codigo, self.u1.numero_identificacao)
        self.sistema.realizar_devolucao(emp2.id_emprestimo)

        # l1 tinha apenas 1 cópia -> não deve aparecer nos disponíveis
        disponiveis = self.sistema.relatorio_livros_disponiveis()
        self.assertEqual([l.codigo for l in disponiveis], [self.l2.codigo, self.l3.codigo])

        # Apenas emp1 está ativo
        emprestados = self.sistema.relatorio_livros_emprestados()
        self.assertEqual(len(emprestados), 1)
        self.assertEqual(emprestados[0]["id_emprestimo"], emp1.id_emprestimo)
        self.assertEqual(emprestados[0]["titulo_livro"], "Dom Casmurro")
        self.assertEqual(emprestados[0]["nome_usuario"], "João")

        # Relatório de usuários (ordenado por nome: Beatriz, João)
        usuarios = self.sistema.relatorio_usuarios_cadastrados()
        self.assertEqual([u["nome"] for u in usuarios], ["Beatriz", "João"])
        self.assertEqual(usuarios[0]["emprestimos_ativos"], 0)
        self.assertEqual(usuarios[1]["emprestimos_ativos"], 1)

        # Histórico contém ambos os empréstimos
        historico = self.sistema.relatorio_historico_emprestimos()
        self.assertEqual(len(historico), 2)
        self.assertEqual(historico[0]["status"], "Ativo")
        self.assertEqual(historico[1]["status"], "Devolvido")

        # Resumo geral
        resumo = self.sistema.gerar_resumo_geral()
        self.assertEqual(resumo["total_titulos"], 3)
        self.assertEqual(resumo["total_copias"], 5)
        self.assertEqual(resumo["copias_disponiveis"], 4)
        self.assertEqual(resumo["copias_emprestadas"], 1)
        self.assertEqual(resumo["total_usuarios"], 2)
        self.assertEqual(resumo["emprestimos_ativos"], 1)
        self.assertEqual(resumo["devolucoes_concluidas"], 1)


class TestPersistenciaJSON(unittest.TestCase):
    """Testa a persistência e recarregamento de dados em arquivo JSON."""

    def test_salvar_e_recarregar_estado_completo(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            caminho = Path(tmpdir) / "biblioteca_teste.json"
            repo = RepositorioJSON(caminho)

            sistema1 = SistemaBiblioteca(repositorio=repo)
            livro = sistema1.cadastrar_livro("1984", "George Orwell", 1949, 2)
            usuario = sistema1.cadastrar_usuario("CPF-123", "Lucas", "lucas@email.com")
            emp = sistema1.realizar_emprestimo(livro.codigo, usuario.numero_identificacao)

            # Recarrega em uma nova instância
            sistema2 = SistemaBiblioteca(repositorio=RepositorioJSON(caminho))
            livro_carregado = sistema2.obter_livro(livro.codigo)
            self.assertEqual(livro_carregado.titulo, "1984")
            self.assertEqual(livro_carregado.copias_disponiveis, 1)

            usuario_carregado = sistema2.obter_usuario("cpf-123")
            self.assertEqual(usuario_carregado.nome, "Lucas")

            # Novo livro deve receber código sequencial seguinte (2)
            livro2 = sistema2.cadastrar_livro("A Revolução dos Bichos", "George Orwell", 1945, 1)
            self.assertEqual(livro2.codigo, 2)

            # Devolução do empréstimo carregado deve funcionar normalmente
            sistema2.realizar_devolucao(emp.id_emprestimo)
            self.assertEqual(sistema2.obter_livro(livro.codigo).copias_disponiveis, 2)

    def test_arquivo_json_corrompido_lanca_erro(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            caminho = Path(tmpdir) / "corrompido.json"
            caminho.write_text("{invalido", encoding="utf-8")
            with self.assertRaises(BibliotecaError):
                SistemaBiblioteca(repositorio=RepositorioJSON(caminho))


class TestInterfaceConsole(unittest.TestCase):
    """Testa os fluxos da interface de console simulando entradas do usuário."""

    def test_fluxo_completo_menu_console(self) -> None:
        sistema = SistemaBiblioteca()
        cli = InterfaceConsole(sistema)

        # Sequência: carregar exemplo -> consultar por autor -> realizar empréstimo
        # -> relatório resumo -> devolver -> sair
        entradas = [
            "8", "",                          # Carregar dados de exemplo + ENTER
            "6", "2", "Machado", "",          # Consultar por autor + ENTER
            "4", "1", "USR-001", "",          # Emprestar livro 1 para USR-001 + ENTER
            "7", "6", "",                     # Relatório: Resumo geral + ENTER
            "5", "1", "",                     # Devolver empréstimo #1 + ENTER
            "0",                              # Sair
        ]

        saida = io.StringIO()
        with patch("builtins.input", side_effect=entradas), redirect_stdout(saida):
            cli.executar()

        texto = saida.getvalue()
        self.assertIn("Dados de exemplo carregados", texto)
        self.assertIn("Dom Casmurro", texto)
        self.assertIn("Empréstimo registrado com sucesso!", texto)
        self.assertIn("Devolução registrada com sucesso!", texto)
        self.assertIn("Encerrando o sistema", texto)
        self.assertEqual(sistema.gerar_resumo_geral()["emprestimos_ativos"], 0)
        self.assertEqual(sistema.gerar_resumo_geral()["devolucoes_concluidas"], 1)


if __name__ == "__main__":
    unittest.main()
