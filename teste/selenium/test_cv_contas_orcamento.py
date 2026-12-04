"""Casos de validação de Contas a pagar e Orçamento (CV-13 a CV-18) automatizados com Selenium.

Os passos seguem teste/validacao/casos-contas-orcamento.md. Cada teste cria uma
conta nova (fixture "usuario"), então pode rodar quantas vezes quiser.
"""
from datetime import date, timedelta

import httpx
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from ajudantes import API, clicar_botao, entrar, esperar, token_de

HOJE = date.today()


# ---------- Ajudantes deste arquivo ----------


def sem_espaco_especial(texto):
    """O navegador escreve "R$ 99,90" com espaço não separável; troca por espaço comum."""
    return texto.replace("\xa0", " ")


def ir_para(driver, menu, titulo):
    """Clica no item do menu e espera o título da tela."""
    esperar(driver, f"//nav//a[normalize-space()='{menu}']").click()
    esperar(driver, f"//h1[normalize-space()='{titulo}']")


def entrada(driver, rotulo):
    """O <input> que está dentro do <label> do modal com este texto."""
    return esperar(driver, f"//form[@class='modal']//label[contains(., '{rotulo}')]//input")


def escolher(driver, rotulo, opcao):
    """Escolhe a opção no <select> do modal (espera as categorias carregarem)."""
    xpath = f"//form[@class='modal']//label[contains(., '{rotulo}')]//select"
    WebDriverWait(driver, 5).until(
        EC.presence_of_element_located((By.XPATH, f"{xpath}/option[normalize-space()='{opcao}']")))
    Select(esperar(driver, xpath)).select_by_visible_text(opcao)


def preencher_data(driver, rotulo, dia):
    """Preenche um campo de data sem depender do formato do Windows (DD/MM ou MM/DD).

    O React só percebe a mudança se o valor for trocado pelo "setter" nativo
    e o evento "input" for disparado.
    """
    driver.execute_script(
        "const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;"
        "setter.call(arguments[0], arguments[1]);"
        "arguments[0].dispatchEvent(new Event('input', { bubbles: true }));",
        entrada(driver, rotulo),
        dia.isoformat(),
    )


def aviso_verde(driver):
    return esperar(driver, "//p[contains(@class, 'aviso-ok')]").text


def id_da_categoria(cabecalho, nome):
    lista = httpx.get(f"{API}/categorias", headers=cabecalho).json()
    return next(c["id"] for c in lista if c["nome"] == nome)


def criar_conta_pela_api(cabecalho, descricao, valor, vencimento, categoria):
    httpx.post(
        f"{API}/contas",
        json={"descricao": descricao, "valor": valor, "vencimento": vencimento.isoformat(),
              "categoria_id": id_da_categoria(cabecalho, categoria)},
        headers=cabecalho,
    ).raise_for_status()


def definir_limite_pela_api(cabecalho, categoria, valor):
    httpx.put(
        f"{API}/orcamentos",
        json={"categoria_id": id_da_categoria(cabecalho, categoria),
              "mes": HOJE.month, "ano": HOJE.year, "valor_limite": valor},
        headers=cabecalho,
    ).raise_for_status()


def lancar_despesa_pela_api(cabecalho, descricao, valor, categoria):
    httpx.post(
        f"{API}/lancamentos",
        json={"tipo": "despesa", "descricao": descricao, "valor": valor,
              "data": HOJE.isoformat(), "categoria_id": id_da_categoria(cabecalho, categoria)},
        headers=cabecalho,
    ).raise_for_status()


def registrar_despesa_pela_tela(driver, descricao, valor, categoria):
    """Usa o botão "+ Novo lançamento" do topo, como o usuário faria."""
    clicar_botao(driver, "+ Novo lançamento")
    clicar_botao(driver, "Despesa")
    entrada(driver, "Descrição").send_keys(descricao)
    entrada(driver, "Valor").send_keys(valor)
    escolher(driver, "Categoria", categoria)
    clicar_botao(driver, "Salvar transação")


def linha(driver, texto):
    """A linha (<tr>) da tabela que contém este texto."""
    return esperar(driver, f"//tbody/tr[td[contains(normalize-space(), '{texto}')]]")


def cartao_conta(driver, texto):
    """O cartão (<article>) da conta a pagar que tem esta descrição."""
    return esperar(
        driver,
        f"//article[contains(@class, 'conta-cartao')]"
        f"[.//h3[contains(normalize-space(), '{texto}')]]",
    )


# ---------- Casos ----------


def test_cv13_conta_com_valor_zero(driver, usuario):
    # Arrange
    entrar(driver, usuario)
    ir_para(driver, "Contas a pagar", "Contas a pagar")

    # Act: preencher com valor 0 e salvar
    clicar_botao(driver, "+ Nova conta")
    entrada(driver, "Descrição").send_keys("conta luz")
    entrada(driver, "Valor").send_keys("0")
    preencher_data(driver, "Vencimento", HOJE + timedelta(days=16))
    escolher(driver, "Categoria", "Casa")
    clicar_botao(driver, "Salvar conta")

    # Assert: o formulário continua aberto, com o erro embaixo do Valor
    erro = esperar(driver, "//form[@class='modal']//label[contains(., 'Valor')]//small[@class='erro']")
    assert erro.text == "O valor deve ser maior que zero."


def test_cv14_conta_vencida_aparece_como_atrasada(driver, usuario):
    # Arrange
    entrar(driver, usuario)
    ir_para(driver, "Contas a pagar", "Contas a pagar")

    # Act: cadastrar uma conta com vencimento no passado
    clicar_botao(driver, "+ Nova conta")
    entrada(driver, "Descrição").send_keys("internet")
    entrada(driver, "Valor").send_keys("99,90")
    preencher_data(driver, "Vencimento", HOJE - timedelta(days=14))
    escolher(driver, "Categoria", "Casa")
    clicar_botao(driver, "Salvar conta")

    # Assert: aviso, selo "Atrasada", linha destacada e resumo (RN05)
    assert aviso_verde(driver) == "Conta cadastrada."
    conta = cartao_conta(driver, "internet")
    assert conta.find_element("xpath", ".//span[contains(@class, 'status')]").text == "Atrasada"
    assert "linha-atrasada" in conta.get_attribute("class")
    resumo = esperar(driver, "//p[@class='resumo-contas']")
    assert "Atrasadas: 1" in resumo.text


def test_cv15_pagar_conta_registra_a_despesa_no_extrato(driver, usuario):
    # Arrange pela API: uma conta atrasada
    criar_conta_pela_api(token_de(usuario), "internet", "99.90", HOJE - timedelta(days=14), "Casa")
    entrar(driver, usuario)
    ir_para(driver, "Contas a pagar", "Contas a pagar")

    # Act: marcar como paga
    cartao_conta(driver, "internet").find_element("xpath", ".//button[normalize-space()='Marcar como paga']").click()

    # Assert 1: aviso (IS_ContaPaga) e selo "Paga"
    assert aviso_verde(driver).startswith(
        'Conta "internet" paga. A despesa foi registrada no extrato.')
    WebDriverWait(driver, 5).until(
        lambda d: cartao_conta(d, "internet").find_element(
            "xpath", ".//span[contains(@class, 'status')]").text == "Paga")

    # Assert 2: a despesa está no Extrato, com a data de hoje e o selo "conta paga" (RN06)
    ir_para(driver, "Extrato", "Extrato")
    despesa = linha(driver, "internet")
    assert despesa.find_element("xpath", ".//span[@class='selo']").text == "conta paga"
    assert HOJE.strftime("%d/%m/%Y") in despesa.text
    assert "R$ 99,90" in sem_espaco_especial(despesa.text)


def test_cv16_limite_vazio(driver, usuario):
    # Arrange
    entrar(driver, usuario)
    ir_para(driver, "Categorias", "Categorias")

    # Act: abrir o limite de Transporte e salvar sem valor
    linha(driver, "Transporte").find_element("xpath", ".//button[normalize-space()='Definir limite']").click()
    esperar(driver, "//form[@class='modal']/h2[normalize-space()='Limite de Transporte']")
    clicar_botao(driver, "Salvar")

    # Assert: o formulário continua aberto, com o erro (IE_LimiteInvalido)
    erro = esperar(driver, "//form[@class='modal']//label[contains(., 'Valor limite')]//small[@class='erro']")
    assert erro.text == "Informe um limite maior que zero."


def test_cv17_alerta_ao_chegar_em_90_por_cento(driver, usuario):
    # Arrange pela API: limite de 100 em Transporte
    definir_limite_pela_api(token_de(usuario), "Transporte", "100.00")
    entrar(driver, usuario)
    ir_para(driver, "Categorias", "Categorias")

    # Act: registrar uma despesa de 95 em Transporte
    registrar_despesa_pela_tela(driver, "Combustível", "95", "Transporte")

    # Assert: alerta de atenção (RN28) e barra laranja com 95%
    assert aviso_verde(driver) == (
        "Lançamento registrado com sucesso! ⚠️ Atenção: 95% do orçamento de Transporte já foi usado.")
    uso = linha(driver, "Transporte").find_element("xpath", ".//div[@class='orcamento-uso']")
    assert "R$ 95,00 de R$ 100,00 (95%)" in sem_espaco_especial(uso.text)
    assert uso.find_element("xpath", ".//span[@class='barra-atencao']")


def test_cv18_alerta_de_limite_ultrapassado(driver, usuario):
    # Arrange pela API: limite de 100 e 95 já gastos em Transporte
    cabecalho = token_de(usuario)
    definir_limite_pela_api(cabecalho, "Transporte", "100.00")
    lancar_despesa_pela_api(cabecalho, "Combustível", "95.00", "Transporte")
    entrar(driver, usuario)

    # Act: registrar mais 10 em Transporte
    registrar_despesa_pela_tela(driver, "Estacionamento", "10", "Transporte")

    # Assert 1: alerta de limite ultrapassado (RN28)
    assert aviso_verde(driver) == (
        "Lançamento registrado com sucesso! ⚠️ Limite ultrapassado: 105% do orçamento de Transporte usado.")

    # Assert 2: no Dashboard, a barra de Transporte fica vermelha com 105%
    ir_para(driver, "Dashboard", "Dashboard")
    bloco = esperar(driver, "//section[h2[normalize-space()='Orçamento do mês']]")
    assert "R$ 105,00 de R$ 100,00 (105%)" in sem_espaco_especial(bloco.text)
    assert bloco.find_element("xpath", ".//span[@class='barra-ultrapassado']")
