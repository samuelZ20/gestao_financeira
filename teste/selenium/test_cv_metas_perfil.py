"""Casos de validação de Metas e Perfil (CV-19 a CV-24) automatizados com Selenium.

Os passos seguem teste/validacao/casos-metas-perfil.md. Cada teste cria uma
conta nova (fixture "usuario"), então pode rodar quantas vezes quiser.
"""
import httpx
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ajudantes import (
    API,
    TEMPO_TELA,
    campo,
    clicar_botao,
    entrar,
    esperar,
    esperar_endereco,
    token_de,
)

MODAL = "//div[@role='dialog']"


# ---------- Ajudantes deste arquivo ----------


def sem_espaco_especial(texto):
    """O navegador escreve "R$ 3.000,00" com espaço não separável; troca por espaço comum."""
    return texto.replace("\xa0", " ")


def abrir_metas(driver):
    esperar(driver, "//nav//a[normalize-space()='Metas']").click()
    esperar(driver, "//h1[normalize-space()='Metas']")


def campo_do_modal(driver, rotulo, tag="input"):
    """O <input> (ou <textarea>) que está dentro do <label> do modal com este texto."""
    return esperar(driver, f"{MODAL}//label[contains(., '{rotulo}')]//{tag}")


def cartao(driver, nome):
    """O cartão do desejo com este nome."""
    return esperar(driver, f"//article[.//h2[normalize-space()='{nome}']]")


def aviso(driver, texto):
    """O aviso (verde ou vermelho) com exatamente este texto."""
    return esperar(driver, f"//p[@role='status' and normalize-space()='{texto}']")


def criar_desejo(cabecalho, nome, valor):
    """Arrange pela API: cadastra um desejo (POST /desejos)."""
    httpx.post(
        f"{API}/desejos", json={"nome": nome, "valor": valor}, headers=cabecalho
    ).raise_for_status()


def lancar_receita(cabecalho, valor):
    """Arrange pela API: receita com data de hoje na categoria padrão "Salário"."""
    categorias = httpx.get(
        f"{API}/categorias", params={"tipo": "receita"}, headers=cabecalho
    ).json()
    salario = next(c for c in categorias if c["nome"] == "Salário")
    httpx.post(
        f"{API}/lancamentos",
        json={"tipo": "receita", "descricao": "Salário", "valor": valor, "categoria_id": salario["id"]},
        headers=cabecalho,
    ).raise_for_status()


def abrir_exclusao_da_conta(driver):
    """Vai ao Perfil pelo avatar e abre a janela de excluir a conta."""
    esperar(driver, "//a[@aria-label='Perfil']").click()
    esperar(driver, "//h1[normalize-space()='Perfil']")
    clicar_botao(driver, "Excluir minha conta")


# ---------- Metas ----------


def test_cv19_cadastrar_desejo_valido(driver, usuario):
    # Arrange
    entrar(driver, usuario)
    abrir_metas(driver)

    # Act: preencher o formulário e salvar
    clicar_botao(driver, "+ Novo desejo")
    campo_do_modal(driver, "Nome").send_keys("Notebook")
    campo_do_modal(driver, "Descrição", "textarea").send_keys("Para estudar")
    campo_do_modal(driver, "Valor").send_keys("4000")
    clicar_botao(driver, "Salvar desejo")

    # Assert: aviso verde e o cartão com os dados
    assert aviso(driver, "Desejo cadastrado.").is_displayed()
    texto = sem_espaco_especial(cartao(driver, "Notebook").text)
    assert "Para estudar" in texto
    assert "R$ 4.000,00" in texto


def test_cv20_desejo_com_valor_zero(driver, usuario):
    # Arrange
    entrar(driver, usuario)
    abrir_metas(driver)

    # Act
    clicar_botao(driver, "+ Novo desejo")
    campo_do_modal(driver, "Nome").send_keys("Fone")
    campo_do_modal(driver, "Valor").send_keys("0")
    clicar_botao(driver, "Salvar desejo")

    # Assert: a mensagem fica embaixo do Valor e a janela continua aberta
    mensagem = esperar(driver, f"{MODAL}//label[contains(., 'Valor')]//small")
    assert mensagem.text == "O valor deve ser maior que zero."
    assert esperar(driver, f"{MODAL}//h2[normalize-space()='Novo desejo']").is_displayed()


def test_cv21_situacao_pode_comprar_e_quanto_falta(driver, usuario):
    # Arrange pela API: saldo de R$ 1.000,00 e os desejos Notebook (4000) e Fone (500)
    cabecalho = token_de(usuario)
    lancar_receita(cabecalho, "1000.00")
    criar_desejo(cabecalho, "Notebook", "4000.00")
    criar_desejo(cabecalho, "Fone", "500.00")
    entrar(driver, usuario)

    # Act
    abrir_metas(driver)

    # Assert: Fone cabe no saldo; Notebook ainda não
    fone = cartao(driver, "Fone")
    assert fone.find_element(By.XPATH, ".//*[normalize-space()='Pode comprar']").is_displayed()

    notebook = cartao(driver, "Notebook")
    falta = notebook.find_element(By.XPATH, ".//p[starts-with(normalize-space(), 'Faltam')]")
    assert sem_espaco_especial(falta.text) == "Faltam R$ 3.000,00"
    # O percentual não tem rótulo próprio: é o texto que termina em "%"
    percentual = notebook.find_element(By.XPATH, ".//small[contains(., '%')]")
    assert percentual.text == "25%"


def test_cv22_excluir_desejo(driver, usuario):
    # Arrange pela API: dois desejos
    cabecalho = token_de(usuario)
    criar_desejo(cabecalho, "Notebook", "4000.00")
    criar_desejo(cabecalho, "Fone", "500.00")
    entrar(driver, usuario)
    abrir_metas(driver)

    # Act: Excluir no cartão do Fone e confirmar na janela
    cartao(driver, "Fone").find_element(By.XPATH, ".//button[normalize-space()='Excluir']").click()
    esperar(driver, f"{MODAL}//p[normalize-space()='Excluir o desejo Fone?']")
    esperar(driver, f"{MODAL}//button[normalize-space()='Excluir']").click()

    # Assert: aviso verde, o Fone some e o Notebook continua
    assert aviso(driver, "Desejo excluído.").is_displayed()
    WebDriverWait(driver, TEMPO_TELA).until(
        EC.invisibility_of_element_located((By.XPATH, "//article[.//h2[normalize-space()='Fone']]"))
    )
    assert cartao(driver, "Notebook").is_displayed()


# ---------- Perfil ----------


def test_cv23_excluir_conta_com_senha_errada(driver, usuario):
    # Arrange
    entrar(driver, usuario)
    abrir_exclusao_da_conta(driver)

    # Act
    campo_do_modal(driver, "Senha").send_keys("senhaerrada")
    esperar(driver, f"{MODAL}//button[normalize-space()='Excluir conta']").click()

    # Assert: mensagem embaixo da Senha, janela aberta e ainda logado no Perfil
    mensagem = esperar(driver, f"{MODAL}//label[contains(., 'Senha')]//small")
    assert mensagem.text == "Senha incorreta."
    assert "/perfil" in driver.current_url
    assert esperar(driver, "//button[normalize-space()='Sair']").is_displayed()


def test_cv24_excluir_conta_com_senha_certa(driver, usuario):
    # Arrange
    entrar(driver, usuario)
    abrir_exclusao_da_conta(driver)

    # Act 1: excluir com a senha certa
    campo_do_modal(driver, "Senha").send_keys(usuario["senha"])
    esperar(driver, f"{MODAL}//button[normalize-space()='Excluir conta']").click()

    # Assert 1: volta para o login com o aviso
    esperar_endereco(driver, "/login")
    assert aviso(driver, "Sua conta foi excluída.").is_displayed()

    # Act 2: tentar entrar de novo com a conta apagada
    campo(driver, "E-mail").send_keys(usuario["email"])
    campo(driver, "Senha").send_keys(usuario["senha"])
    clicar_botao(driver, "Entrar no Meu Bolso")

    # Assert 2: a conta não existe mais
    erro = esperar(driver, "//p[@role='alert']")
    assert erro.text == "E-mail ou senha inválidos."
    assert "/login" in driver.current_url
