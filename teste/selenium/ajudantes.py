"""Funções que os testes com Selenium usam para mexer na tela e preparar dados."""
import uuid

import httpx
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

URL = "http://localhost:5173"  # front-end (o que o usuário vê)
API = "http://localhost:8000"  # back-end (usado só para preparar dados)
SENHA = "12345678"
TEMPO_TELA = 15  # segundos esperando a tela; a 1ª carga do npm run dev pode ser lenta


# ---------- Preparar dados pela API (o "Arrange") ----------


def email_novo():
    """Um e-mail que nunca foi usado, para o teste poder rodar quantas vezes quiser."""
    return f"selenium_{uuid.uuid4().hex[:8]}@teste.com"


def token_de(usuario):
    """Faz login pela API e devolve o cabeçalho com o token."""
    resposta = httpx.post(
        f"{API}/acesso/login", json={"email": usuario["email"], "senha": usuario["senha"]}
    )
    resposta.raise_for_status()
    return {"Authorization": f"Bearer {resposta.json()['access_token']}"}


# ---------- Mexer na tela ----------


def esperar(driver, xpath):
    """Espera até TEMPO_TELA segundos o elemento aparecer na tela e devolve ele."""
    return WebDriverWait(driver, TEMPO_TELA).until(EC.visibility_of_element_located((By.XPATH, xpath)))


def esperar_endereco(driver, trecho):
    """Espera até TEMPO_TELA segundos o endereço da página conter o trecho (ex.: "/extrato")."""
    WebDriverWait(driver, TEMPO_TELA).until(EC.url_contains(trecho))


def clicar_botao(driver, texto):
    """Clica no botão que tem exatamente este texto."""
    esperar(driver, f"//button[normalize-space()='{texto}']").click()


def campo(driver, rotulo):
    """O campo que está dentro do <label> com este texto (ex.: "E-mail")."""
    return esperar(driver, f"//label[contains(., '{rotulo}')]//input")


def entrar(driver, usuario):
    """Faz login pela tela, como o usuário faria."""
    driver.get(f"{URL}/login")
    campo(driver, "E-mail").send_keys(usuario["email"])
    campo(driver, "Senha").send_keys(usuario["senha"])
    clicar_botao(driver, "Entrar no Meu Bolso")
    esperar_endereco(driver, "/extrato")