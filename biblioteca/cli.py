"""Interface de usuário em console (CLI) para o Sistema de Gerenciamento de Biblioteca.

Fornece um menu interativo simples e organizado para operar todas as
funcionalidades do sistema com tratamento amigável de erros e exceções.
"""

from __future__ import annotations

from typing import Optional

from biblioteca.exceptions import BibliotecaError
from biblioteca.service import SistemaBiblioteca


class InterfaceConsole:
    """Controla a interação via terminal entre o usuário e o SistemaBiblioteca."""

    def __init__(self, sistema: SistemaBiblioteca) -> None:
        self._sistema = sistema

    # ------------------------------------------------------------------
    # Utilitários de leitura e formatação
    # ------------------------------------------------------------------

    @staticmethod
    def _exibir_cabecalho(titulo: str) -> None:
        linha = "=" * 62
        print(f"\n{linha}")
        print(f"{titulo:^62}")
        print(linha)

    @staticmethod
    def _ler_inteiro(prompt: str, permitir_vazio: bool = False) -> Optional[int]:
        while True:
            entrada = input(prompt).strip()
            if not entrada and permitir_vazio:
                return None
            try:
                return int(entrada)
            except ValueError:
                print("Erro: digite um número inteiro válido.")

    @staticmethod
    def _pausar() -> None:
        input("\nPressione ENTER para continuar...")

    # ------------------------------------------------------------------
    # Loop principal
    # ------------------------------------------------------------------

    def executar(self) -> None:
        """Inicia o menu principal do sistema."""
        while True:
            self._exibir_cabecalho("SISTEMA DE GERENCIAMENTO DE BIBLIOTECA")
            print("1. Cadastrar livro")
            print("2. Adicionar cópias a um livro existente")
            print("3. Cadastrar usuário")
            print("4. Realizar empréstimo")
            print("5. Registrar devolução")
            print("6. Consultar livros")
            print("7. Relatórios")
            print("8. Carregar dados de exemplo")
            print("0. Sair")

            opcao = input("\nEscolha uma opção: ").strip()

            try:
                if opcao == "1":
                    self._fluxo_cadastrar_livro()
                elif opcao == "2":
                    self._fluxo_adicionar_copias()
                elif opcao == "3":
                    self._fluxo_cadastrar_usuario()
                elif opcao == "4":
                    self._fluxo_realizar_emprestimo()
                elif opcao == "5":
                    self._fluxo_realizar_devolucao()
                elif opcao == "6":
                    self._fluxo_consultar_livros()
                elif opcao == "7":
                    self._fluxo_relatorios()
                elif opcao == "8":
                    self._fluxo_carregar_exemplo()
                elif opcao == "0":
                    print("\nEncerrando o sistema. Até logo!")
                    break
                else:
                    print("\nOpção inválida. Escolha um número do menu.")
            except BibliotecaError as erro:
                print(f"\n[Atenção] {erro}")
            except KeyboardInterrupt:
                print("\n\nOperação interrompida pelo usuário. Encerrando...")
                break
            except EOFError:
                print("\n\nEntrada encerrada. Saindo do sistema...")
                break

            self._pausar()

    # ------------------------------------------------------------------
    # Fluxos de operação
    # ------------------------------------------------------------------

    def _fluxo_cadastrar_livro(self) -> None:
        self._exibir_cabecalho("CADASTRO DE LIVRO")
        titulo = input("Título: ").strip()
        autor = input("Autor: ").strip()
        ano = self._ler_inteiro("Ano de publicação: ")
        copias = self._ler_inteiro("Número de cópias disponíveis: ")

        assert ano is not None and copias is not None
        livro = self._sistema.cadastrar_livro(
            titulo=titulo,
            autor=autor,
            ano_publicacao=ano,
            total_copias=copias,
        )
        print(f"\nLivro cadastrado com sucesso!\n{livro}")

    def _fluxo_adicionar_copias(self) -> None:
        self._exibir_cabecalho("ADICIONAR CÓPIAS AO ACERVO")
        codigo = self._ler_inteiro("Código do livro: ")
        quantidade = self._ler_inteiro("Quantidade de cópias a adicionar: ")

        assert codigo is not None and quantidade is not None
        livro = self._sistema.adicionar_copias_livro(codigo, quantidade)
        print(f"\nAcervo atualizado com sucesso!\n{livro}")

    def _fluxo_cadastrar_usuario(self) -> None:
        self._exibir_cabecalho("CADASTRO DE USUÁRIO")
        numero_id = input("Número de identificação (ex.: matrícula/CPF): ").strip()
        nome = input("Nome completo: ").strip()
        contato = input("Contato (telefone ou e-mail): ").strip()

        usuario = self._sistema.cadastrar_usuario(
            numero_identificacao=numero_id,
            nome=nome,
            contato=contato,
        )
        print(f"\nUsuário cadastrado com sucesso!\n{usuario}")

    def _fluxo_realizar_emprestimo(self) -> None:
        self._exibir_cabecalho("EMPRÉSTIMO DE LIVRO")
        disponiveis = self._sistema.relatorio_livros_disponiveis()
        if not disponiveis:
            print("Não há livros disponíveis para empréstimo no momento.")
            return

        print("Livros disponíveis:")
        for livro in disponiveis:
            print(f"  {livro}")

        codigo = self._ler_inteiro("\nCódigo do livro desejado: ")
        id_usuario = input("Número de identificação do usuário: ").strip()

        assert codigo is not None
        emprestimo = self._sistema.realizar_emprestimo(codigo, id_usuario)
        livro_atualizado = self._sistema.obter_livro(codigo)
        print(
            f"\nEmpréstimo registrado com sucesso!\n"
            f"  {emprestimo}\n"
            f"  Cópias restantes de '{livro_atualizado.titulo}': "
            f"{livro_atualizado.copias_disponiveis}/{livro_atualizado.total_copias}"
        )

    def _fluxo_realizar_devolucao(self) -> None:
        self._exibir_cabecalho("DEVOLUÇÃO DE LIVRO")
        ativos = self._sistema.relatorio_livros_emprestados()
        if not ativos:
            print("Não há empréstimos ativos pendentes de devolução.")
            return

        print("Empréstimos ativos:")
        for reg in ativos:
            print(
                f"  ID #{reg['id_emprestimo']} | Livro [{reg['codigo_livro']}] "
                f"{reg['titulo_livro']} | Usuário: {reg['nome_usuario']} "
                f"({reg['id_usuario']}) | Retirado em: {reg['data_emprestimo']}"
            )

        id_emprestimo = self._ler_inteiro("\nInforme o ID do empréstimo a devolver: ")
        assert id_emprestimo is not None
        emprestimo = self._sistema.realizar_devolucao(id_emprestimo)
        livro_atualizado = self._sistema.obter_livro(emprestimo.codigo_livro)
        print(
            f"\nDevolução registrada com sucesso!\n"
            f"  {emprestimo}\n"
            f"  Cópias disponíveis de '{livro_atualizado.titulo}': "
            f"{livro_atualizado.copias_disponiveis}/{livro_atualizado.total_copias}"
        )

    def _fluxo_consultar_livros(self) -> None:
        self._exibir_cabecalho("CONSULTA DE LIVROS")
        print("1. Consultar por título")
        print("2. Consultar por autor")
        print("3. Consultar por ano de publicação")
        print("4. Consulta combinada (título, autor e/ou ano)")

        escolha = input("\nEscolha o tipo de consulta: ").strip()

        if escolha == "1":
            termo = input("Digite parte do título: ").strip()
            resultados = self._sistema.consultar_por_titulo(termo)
        elif escolha == "2":
            termo = input("Digite parte do nome do autor: ").strip()
            resultados = self._sistema.consultar_por_autor(termo)
        elif escolha == "3":
            ano = self._ler_inteiro("Digite o ano de publicação: ")
            assert ano is not None
            resultados = self._sistema.consultar_por_ano(ano)
        elif escolha == "4":
            print("(Deixe em branco os campos que não desejar filtrar)")
            titulo = input("Título: ").strip() or None
            autor = input("Autor: ").strip() or None
            ano = self._ler_inteiro("Ano de publicação: ", permitir_vazio=True)
            resultados = self._sistema.consultar_livros(
                titulo=titulo, autor=autor, ano_publicacao=ano
            )
        else:
            print("\nOpção de consulta inválida.")
            return

        if not resultados:
            print("\nNenhum livro encontrado para os critérios informados.")
            return

        print(f"\nForam encontrado(s) {len(resultados)} livro(s):")
        for livro in resultados:
            print(f"  {livro}")

    def _fluxo_relatorios(self) -> None:
        self._exibir_cabecalho("RELATÓRIOS DA BIBLIOTECA")
        print("1. Livros disponíveis")
        print("2. Livros emprestados (empréstimos ativos)")
        print("3. Usuários cadastrados")
        print("4. Catálogo completo de livros")
        print("5. Histórico completo de empréstimos")
        print("6. Resumo geral da biblioteca")

        escolha = input("\nEscolha o relatório: ").strip()

        if escolha == "1":
            livros = self._sistema.relatorio_livros_disponiveis()
            self._exibir_cabecalho("RELATÓRIO: LIVROS DISPONÍVEIS")
            if not livros:
                print("Nenhum livro disponível no momento.")
            else:
                for livro in livros:
                    print(f"  {livro}")

        elif escolha == "2":
            emprestados = self._sistema.relatorio_livros_emprestados()
            self._exibir_cabecalho("RELATÓRIO: LIVROS EMPRESTADOS")
            if not emprestados:
                print("Nenhum livro emprestado no momento.")
            else:
                for reg in emprestados:
                    print(
                        f"  Empréstimo #{reg['id_emprestimo']} | "
                        f"[{reg['codigo_livro']}] {reg['titulo_livro']} ({reg['autor_livro']}) | "
                        f"Usuário: {reg['nome_usuario']} [{reg['id_usuario']}] | "
                        f"Contato: {reg['contato_usuario']} | Data: {reg['data_emprestimo']}"
                    )

        elif escolha == "3":
            usuarios = self._sistema.relatorio_usuarios_cadastrados()
            self._exibir_cabecalho("RELATÓRIO: USUÁRIOS CADASTRADOS")
            if not usuarios:
                print("Nenhum usuário cadastrado.")
            else:
                for reg in usuarios:
                    print(
                        f"  [{reg['numero_identificacao']}] {reg['nome']} | "
                        f"Contato: {reg['contato']} | "
                        f"Empréstimos ativos: {reg['emprestimos_ativos']}"
                    )

        elif escolha == "4":
            livros = self._sistema.listar_todos_livros()
            self._exibir_cabecalho("RELATÓRIO: CATÁLOGO COMPLETO")
            if not livros:
                print("Nenhum livro cadastrado no acervo.")
            else:
                for livro in livros:
                    print(f"  {livro}")

        elif escolha == "5":
            historico = self._sistema.relatorio_historico_emprestimos()
            self._exibir_cabecalho("RELATÓRIO: HISTÓRICO DE EMPRÉSTIMOS")
            if not historico:
                print("Nenhum empréstimo registrado até o momento.")
            else:
                for reg in historico:
                    devolucao = reg["data_devolucao"] or "-"
                    print(
                        f"  #{reg['id_emprestimo']} | [{reg['codigo_livro']}] "
                        f"{reg['titulo_livro']} | Usuário: {reg['nome_usuario']} "
                        f"({reg['id_usuario']}) | Retirada: {reg['data_emprestimo']} | "
                        f"Devolução: {devolucao} | Status: {reg['status']}"
                    )

        elif escolha == "6":
            resumo = self._sistema.gerar_resumo_geral()
            self._exibir_cabecalho("RESUMO GERAL DA BIBLIOTECA")
            print(f"  Títulos cadastrados  : {resumo['total_titulos']}")
            print(f"  Total de cópias      : {resumo['total_copias']}")
            print(f"  Cópias disponíveis   : {resumo['copias_disponiveis']}")
            print(f"  Cópias emprestadas   : {resumo['copias_emprestadas']}")
            print(f"  Usuários cadastrados : {resumo['total_usuarios']}")
            print(f"  Empréstimos ativos   : {resumo['emprestimos_ativos']}")
            print(f"  Devoluções concluídas: {resumo['devolucoes_concluidas']}")
        else:
            print("\nOpção de relatório inválida.")

    def _fluxo_carregar_exemplo(self) -> None:
        """Popula o sistema com livros e usuários de exemplo (ignorando duplicados)."""
        livros_exemplo = [
            ("Dom Casmurro", "Machado de Assis", 1899, 3),
            ("Grande Sertão: Veredas", "João Guimarães Rosa", 1956, 2),
            ("Capitães da Areia", "Jorge Amado", 1937, 2),
            ("Arquitetura Limpa", "Robert C. Martin", 2017, 1),
            ("Python Fluente", "Luciano Ramalho", 2023, 2),
        ]
        usuarios_exemplo = [
            ("USR-001", "Ana Paula Silva", "ana.silva@email.com"),
            ("USR-002", "Carlos Eduardo Souza", "(11) 98888-1234"),
            ("USR-003", "Mariana Oliveira", "mariana.oliveira@email.com"),
        ]

        livros_adicionados = 0
        for titulo, autor, ano, copias in livros_exemplo:
            try:
                self._sistema.cadastrar_livro(titulo, autor, ano, copias)
                livros_adicionados += 1
            except BibliotecaError:
                pass

        usuarios_adicionados = 0
        for uid, nome, contato in usuarios_exemplo:
            try:
                self._sistema.cadastrar_usuario(uid, nome, contato)
                usuarios_adicionados += 1
            except BibliotecaError:
                pass

        print(
            f"\nDados de exemplo carregados: {livros_adicionados} livro(s) e "
            f"{usuarios_adicionados} usuário(s) adicionados."
        )
