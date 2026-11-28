"""Fixtures dos testes de sistema com Selenium.

Pré-requisito: o sistema precisa estar rodando
(Docker com o banco, uvicorn na porta 8000 e npm run dev na porta 5173).
"""
import os

import httpx
import pytest
from selenium import webdriver

from ajudantes import API, SENHA, email_novo


@pytest.fixture
def driver():
    """Abre um Chrome novo (sem login salvo) e fecha no final do teste."""
    opcoes = webdriver.ChromeOptions()
    if os.getenv("SELENIUM_HEADLESS"):  # roda sem abrir a janela
        opcoes.add_argument("--headless=new")
    navegador = webdriver.Chrome(options=opcoes)
    yield navegador
    navegador.quit()  # roda depois do teste, mesmo se ele falhou


@pytest.fixture
def usuario():
    """Cria uma conta nova pela API e devolve os dados dela."""
    dados = {"nome": "Selenium", "email": email_novo(), "senha": SENHA, "aceita_politica": True}
    httpx.post(f"{API}/acesso/cadastro", json=dados).raise_for_status()
    return dados