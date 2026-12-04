"""Casos de validação de Lançamentos e Dashboard (CV-07 a CV-11) automatizados com Selenium.

Os passos seguem teste/validacao/casos-lancamentos-painel.md.
"""
import httpx

from ajudantes import API, clicar_botao, entrar, esperar, token_de


def sem_espaco_especial(texto):
    """O navegador escreve "R$ 750,00" com espaço não separável; troca por espaço comum."""
    return texto.replace("\xa0", " ")


def categoria_do_tipo(cabecalho, tipo):
    """Id da primeira categoria do tipo pedido (toda conta nova já vem com categorias padrão)."""
    lista = httpx.get(f"{API}/categorias", headers=cabecalho).json()
    return next(c["id"] for c in lista if c["tipo"] == tipo)


def lancar(cabecalho, tipo, descricao, valor):
    httpx.post(
        f"{API}/lancamentos",
        json={"tipo": tipo, "descricao": descricao, "valor": valor,
              "categoria_id": categoria_do_tipo(cabecalho, tipo)},
        headers=cabecalho,
    ).raise_for_status()


def abrir_dashboard(driver):
    esperar(driver, "//a[normalize-space()='Dashboard']").click()
    esperar(driver, "//h1[normalize-space()='Dashboard']")


def test_cv07_lancamento_com_valor_zero(driver, usuario):
    # Arrange
    entrar(driver, usuario)

    # Act: abrir a janela, preencher descrição e valor 0 e salvar sem categoria
    clicar_botao(driver, "+ Nova transação")
    esperar(driver, "//label[contains(., 'Descrição')]//input").send_keys("Teste")
    esperar(driver, "//label[contains(., 'Valor')]//input").send_keys("0")
    clicar_botao(driver, "Salvar transação")

    # Assert: a janela continua aberta e mostra o erro embaixo do Valor
    erro = esperar(driver, "//label[contains(., 'Valor')]//small[@class='erro']")
    assert erro.text == "Informe um valor maior que zero."


def test_cv08_saldo_do_dashboard_e_receitas_menos_despesas(driver, usuario):
    # Arrange pela API: receita de 1000 e despesa de 250
    cabecalho = token_de(usuario)
    lancar(cabecalho, "receita", "Salário", "1000.00")
    lancar(cabecalho, "despesa", "Mercado do mês", "250.00")
    entrar(driver, usuario)

    # Act
    abrir_dashboard(driver)

    # Assert: 1000 - 250 = 750 (RN03)
    saldo = esperar(driver, "//div[@class='cartao'][span='Saldo atual']/strong")
    assert sem_espaco_especial(saldo.text) == "R$ 750,00"
    receitas = esperar(driver, "//div[@class='cartao'][span='Receitas do período']/strong")
    assert sem_espaco_especial(receitas.text) == "R$ 1.000,00"
    despesas = esperar(driver, "//div[@class='cartao'][span='Despesas do período']/strong")
    assert sem_espaco_especial(despesas.text) == "R$ 250,00"


def test_cv09_dashboard_sem_despesas_no_mes(driver, usuario):
    # Arrange: conta nova, sem nenhum lançamento
    entrar(driver, usuario)

    # Act
    abrir_dashboard(driver)

    # Assert
    aviso = esperar(driver, "//section[h2[normalize-space()='Despesas por categoria']]//p")
    assert aviso.text == "Sem despesas neste período."


def test_cv10_despesas_por_categoria_mostram_valor_e_percentual(driver, usuario):
    # Arrange: uma única despesa de 80 (100% do total)
    cabecalho = token_de(usuario)
    lancar(cabecalho, "despesa", "Compras", "80.00")
    entrar(driver, usuario)

    # Act
    abrir_dashboard(driver)

    # Assert: a linha da categoria mostra o valor e 100%
    linha = esperar(driver, "//section[h2[normalize-space()='Despesas por categoria']]//tbody/tr")
    texto = sem_espaco_especial(linha.text)
    assert "R$ 80,00" in texto and "100%" in texto


def test_cv11_filtro_por_intervalo_de_datas(driver, usuario):
    # Arrange: uma despesa de 40 feita hoje
    cabecalho = token_de(usuario)
    lancar(cabecalho, "despesa", "Lanche", "40.00")
    entrar(driver, usuario)
    abrir_dashboard(driver)
    despesas = "//div[@class='cartao'][span='Despesas do período']/strong"

    # Act 1: atalho "Última semana" inclui hoje
    clicar_botao(driver, "Última semana")

    # Assert 1
    assert sem_espaco_especial(esperar(driver, despesas).text) == "R$ 40,00"

    # Act 2: intervalo de anos passados (sem lançamentos)
    esperar(driver, "//label[contains(., 'De')]//input").send_keys("01012020")
    esperar(driver, "//label[contains(., 'Até')]//input").send_keys("31122020")

    # Assert 2: nada de despesas em 2020
    aviso = esperar(driver, "//section[h2[normalize-space()='Despesas por categoria']]//p")
    assert aviso.text == "Sem despesas neste período."