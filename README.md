# Sistema de Gerenciamento de Biblioteca — Projeto Integrado (Arquitetura de Dados)

Sistema de gerenciamento de biblioteca desenvolvido em **Python** aplicando princípios de **Programação Orientada a Objetos (POO)**, modularização, tratamento de exceções e persistência de dados em JSON.

## Funcionalidades

- **Cadastro de Livros**: título, autor, ano de publicação e número de cópias disponíveis (com opção de adicionar novas cópias ao acervo).
- **Cadastro de Usuários**: número de identificação único, nome e contato.
- **Empréstimo de Livros**: valida existência do livro e do usuário, verifica disponibilidade e atualiza automaticamente o saldo de cópias disponíveis.
- **Devolução de Livros**: registra a data de devolução do empréstimo ativo e restaura o número de cópias disponíveis.
- **Consulta de Livros**: pesquisa por título, autor, ano de publicação ou combinação de critérios.
- **Relatórios**: livros disponíveis, livros emprestados, usuários cadastrados, catálogo completo, histórico de empréstimos e resumo geral.
- **Persistência em JSON**: os dados são salvos automaticamente em `dados/biblioteca.json`.

## Estrutura do Projeto

```text
Arquitetura_de_Dados/
├── main.py                     # Ponto de entrada da aplicação
├── README.md                   # Documentação do projeto
├── biblioteca/
│   ├── __init__.py             # Exportações do pacote
│   ├── exceptions.py           # Hierarquia de exceções de domínio
│   ├── models.py               # Entidades POO: Livro, Usuario e Emprestimo
│   ├── storage.py              # Persistência em arquivo JSON
│   ├── service.py              # Regras de negócio (SistemaBiblioteca)
│   └── cli.py                  # Interface interativa via console
└── tests/
    ├── __init__.py
    └── test_biblioteca.py      # Suíte de testes unitários e de integração
```

## Como Executar

Pré-requisito: Python 3.10+ (nenhuma biblioteca externa é necessária).

```powershell
python main.py
```

## Como Executar os Testes

```powershell
python -m unittest discover -s tests -v
```
