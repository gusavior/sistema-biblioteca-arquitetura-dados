"""Ponto de entrada do Sistema de Gerenciamento de Biblioteca."""

from pathlib import Path

from biblioteca.cli import InterfaceConsole
from biblioteca.service import SistemaBiblioteca
from biblioteca.storage import RepositorioJSON


def main() -> None:
    """Inicializa o repositório JSON, o serviço e a interface de console."""
    caminho_dados = Path(__file__).resolve().parent / "dados" / "biblioteca.json"
    repositorio = RepositorioJSON(caminho_dados)
    sistema = SistemaBiblioteca(repositorio=repositorio)
    interface = InterfaceConsole(sistema)
    interface.executar()


if __name__ == "__main__":
    main()
