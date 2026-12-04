"""Casos de validação de Acesso (CV-01 a CV-04) automatizados com Selenium.

Os passos seguem teste/validacao/casos-acesso-categorias.md.
"""
from ajudantes import SENHA, URL, campo, clicar_botao, email_novo, esperar, esperar_endereco


def preencher_cadastro(driver, nome, email):
    driver.get(f"{URL}/login")
    esperar(driver, "//a[normalize-space()='Criar conta']").click()
    campo(driver, "Nome").send_keys(nome)
    campo(driver, "E-mail").send_keys(email)
    campo(driver, "Senha").send_keys(SENHA)
    campo(driver, "Li e aceito a política de privacidade").click()  # a caixinha
    clicar_botao(driver, "Criar minha conta")


def test_cv01_criar_conta_com_dados_validos(driver):
    # Arrange: um e-mail que ainda não existe
    email = email_novo()

    # Act
    preencher_cadastro(driver, "Teste", email)

    # Assert: entra direto no Extrato, com o botão Sair
    esperar_endereco(driver, "/extrato")
    assert esperar(driver, "//button[normalize-space()='Sair']").is_displayed()


def test_cv02_cadastro_com_email_ja_cadastrado(driver, usuario):
    # Arrange: a fixture "usuario" já criou uma conta com esse e-mail

    # Act: tentar criar outra conta com o mesmo e-mail
    preencher_cadastro(driver, "OutroTeste", usuario["email"])

    # Assert: a mensagem aparece e continua no cadastro
    mensagem = esperar(driver, "//small[normalize-space()='Este e-mail já está cadastrado.']")
    assert mensagem.is_displayed()
    assert driver.current_url.endswith("/cadastro")


def test_cv03_login_com_senha_errada(driver, usuario):
    # Arrange
    driver.get(f"{URL}/login")

    # Act: e-mail certo, senha errada
    campo(driver, "E-mail").send_keys(usuario["email"])
    campo(driver, "Senha").send_keys("senhaerrada")
    clicar_botao(driver, "Entrar no Meu Bolso")

    # Assert
    mensagem = esperar(driver, "//p[@role='alert']")
    assert mensagem.text == "E-mail ou senha inválidos."
    assert driver.current_url.endswith("/login")


def test_cv04_tela_interna_sem_login_volta_para_o_login(driver):
    # Act: abrir uma tela interna direto pelo endereço, sem estar logado
    driver.get(f"{URL}/categorias")

    # Assert: foi levado para o login
    esperar_endereco(driver, "/login")
    assert esperar(driver, "//button[normalize-space()='Entrar no Meu Bolso']").is_displayed()