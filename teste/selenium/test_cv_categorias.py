"""Casos de validação de Categorias (CV-05 e CV-06) automatizados com Selenium.

Os passos seguem teste/validacao/casos-acesso-categorias.md.
"""
import httpx

from ajudantes import API, clicar_botao, entrar, esperar, token_de


def abrir_categorias(driver):
    esperar(driver, "//a[normalize-space()='Categorias']").click()
    esperar(driver, "//h1[normalize-space()='Categorias']")


def test_cv05_categoria_com_nome_repetido(driver, usuario):
    # Arrange: toda conta nova já tem a categoria padrão "Mercado" (despesa)
    entrar(driver, usuario)
    abrir_categorias(driver)

    # Act: tentar criar "MERCADO" do tipo Despesa (o tipo já vem marcado)
    clicar_botao(driver, "+ Nova categoria")
    esperar(driver, "//div[@role='dialog']//input").send_keys("MERCADO")
    clicar_botao(driver, "Salvar categoria")

    # Assert: a mensagem aparece embaixo do Nome e a janela continua aberta
    mensagem = esperar(driver, "//div[@role='dialog']//small[@class='erro']")
    assert mensagem.text == "Você já tem uma categoria com esse nome."


def test_cv06_excluir_categoria_que_tem_lancamentos(driver, usuario):
    # Arrange pela API (mais rápido que pela tela): categoria Pets com 1 despesa
    cabecalho = token_de(usuario)
    pets = httpx.post(
        f"{API}/categorias", json={"nome": "Pets", "tipo": "despesa"}, headers=cabecalho
    ).json()
    httpx.post(
        f"{API}/lancamentos",
        json={"tipo": "despesa", "descricao": "Ração", "valor": "50.00", "categoria_id": pets["id"]},
        headers=cabecalho,
    ).raise_for_status()

    entrar(driver, usuario)
    abrir_categorias(driver)

    # Act: Excluir na linha do Pets e confirmar na janela
    esperar(driver, "//tr[td[contains(., 'Pets')]]//button[normalize-space()='Excluir']").click()
    esperar(driver, "//div[@role='dialog']//button[normalize-space()='Excluir']").click()

    # Assert: aviso vermelho e o Pets continua na lista
    aviso = esperar(driver, "//p[contains(@class, 'aviso-erro')]")
    assert aviso.text == "Esta categoria já tem lançamentos ou contas e não pode ser excluída."
    assert esperar(driver, "//td[contains(., 'Pets')]").is_displayed()