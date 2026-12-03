"""Testes de unidade do Painel (RF025 a RF027).

Regras cobertas: RN03 (saldo calculado, acumulado até hoje), RN05 (conta
atrasada) e RN18 (só os dados do próprio usuário).
"""
from datetime import date, timedelta
from decimal import Decimal

from app.models import ContaPagar, Lancamento
from app.modules.painel import service

HOJE = date(2026, 12, 15)  # data fixa para os testes do serviço


def lanc(db, tipo, valor, dia, categoria_id=None, usuario_id=1, descricao="x"):
    """Cria um lançamento direto no banco (mais simples que pela rota)."""
    if categoria_id is None:
        categoria_id = 1 if tipo == "receita" else 2
    item = Lancamento(
        usuario_id=usuario_id, categoria_id=categoria_id, tipo=tipo,
        valor=Decimal(str(valor)), data=dia, descricao=descricao,
    )
    db.add(item)
    db.commit()
    return item


def conta(db, vencimento, status="pendente", usuario_id=1, descricao="Luz"):
    # O banco exige: conta "paga" sempre aponta para o lançamento que ela gerou
    gerado = lanc(db, "despesa", 100, vencimento, descricao=descricao) if status == "paga" else None
    item = ContaPagar(
        usuario_id=usuario_id, categoria_id=2, descricao=descricao,
        valor=Decimal("100"), vencimento=vencimento, status=status,
        lancamento_id=gerado.id if gerado else None,
    )
    db.add(item)
    db.commit()
    return item


# ---------- RF025 / RN03: saldo ----------
def test_rn03_saldo_e_receitas_menos_despesas_de_todos_os_meses(db):
    lanc(db, "receita", 1000, date(2026, 10, 5))
    lanc(db, "despesa", 300, date(2026, 11, 10))
    lanc(db, "despesa", 120, date(2026, 12, 2))
    resumo = service.montar_resumo(db, 1, 2026, 12, hoje=HOJE)
    assert resumo.saldo == Decimal("580")  # 1000 - 300 - 120


def test_rn03_lancamento_com_data_futura_nao_entra_no_saldo(db):
    lanc(db, "receita", 500, date(2026, 12, 1))
    lanc(db, "despesa", 200, date(2026, 12, 30))  # depois de HOJE
    assert service.montar_resumo(db, 1, 2026, 12, hoje=HOJE).saldo == Decimal("500")


def test_receitas_e_despesas_do_mes_so_somam_o_mes_escolhido(db):
    lanc(db, "receita", 1000, date(2026, 11, 30))
    lanc(db, "receita", 400, date(2026, 12, 1))
    lanc(db, "despesa", 90, date(2026, 12, 31))
    dezembro = service.montar_resumo(db, 1, 2026, 12, hoje=HOJE)
    assert (dezembro.receitas_mes, dezembro.despesas_mes) == (Decimal("400"), Decimal("90"))
    novembro = service.montar_resumo(db, 1, 2026, 11, hoje=HOJE)
    assert (novembro.receitas_mes, novembro.despesas_mes) == (Decimal("1000"), Decimal("0"))
    assert dezembro.saldo == novembro.saldo  # o saldo é acumulado, não depende do mês


def test_usuario_sem_lancamentos_tem_tudo_zerado(db):
    resumo = service.montar_resumo(db, 1, 2026, 12, hoje=HOJE)
    assert resumo.saldo == resumo.receitas_mes == resumo.despesas_mes == Decimal("0")
    assert resumo.ultimas_transacoes == []


def test_ultimas_transacoes_sao_as_5_mais_recentes(db):
    for dia in range(1, 8):
        lanc(db, "despesa", dia, date(2026, 12, dia), descricao=f"dia {dia}")
    itens = service.montar_resumo(db, 1, 2026, 12, hoje=HOJE).ultimas_transacoes
    assert [i.descricao for i in itens] == ["dia 7", "dia 6", "dia 5", "dia 4", "dia 3"]


# ---------- RF025: contas a pagar (RN05) ----------
def test_contas_atrasadas_e_proximas_7_dias(db):
    conta(db, HOJE - timedelta(days=3), descricao="Vencida")
    conta(db, HOJE, descricao="Vence hoje")
    conta(db, HOJE + timedelta(days=7), descricao="Vence em 7 dias")
    conta(db, HOJE + timedelta(days=8), descricao="Vence em 8 dias")  # fora
    contas = service.resumo_de_contas(db, 1, HOJE)
    assert [c.descricao for c in contas.atrasadas] == ["Vencida"]
    assert [c.descricao for c in contas.proximas] == ["Vence hoje", "Vence em 7 dias"]


def test_conta_paga_nao_aparece_no_resumo(db):
    conta(db, HOJE - timedelta(days=10), status="paga")
    contas = service.resumo_de_contas(db, 1, HOJE)
    assert contas.atrasadas == [] and contas.proximas == []


# ---------- RF026: despesas por categoria ----------
def test_despesas_por_categoria_somam_ordenam_e_calculam_percentual(db):
    lanc(db, "despesa", 300, date(2026, 12, 3), categoria_id=2)  # Alimentação
    lanc(db, "despesa", 100, date(2026, 12, 9), categoria_id=2)
    lanc(db, "despesa", 100, date(2026, 12, 10), categoria_id=3)  # Lazer
    lanc(db, "receita", 5000, date(2026, 12, 5))  # receita não entra
    lanc(db, "despesa", 999, date(2026, 11, 30), categoria_id=3)  # outro mês
    r = service.despesas_por_categoria(db, 1, 2026, 12)
    assert r.total == Decimal("500")
    assert [(i.categoria, i.valor, i.percentual) for i in r.itens] == [
        ("Alimentação", Decimal("400"), Decimal("80.0")),
        ("Lazer", Decimal("100"), Decimal("20.0")),
    ]


def test_mes_sem_despesas_devolve_lista_vazia(db):
    lanc(db, "receita", 1000, date(2026, 12, 5))
    r = service.despesas_por_categoria(db, 1, 2026, 12)
    assert r.itens == [] and r.total == Decimal("0")


# ---------- RF027: últimos 6 meses ----------
def test_ultimos_6_meses_em_ordem_com_zero_nos_meses_vazios(db):
    lanc(db, "receita", 1000, date(2026, 7, 10))  # primeiro mês da janela (jul a dez)
    lanc(db, "despesa", 50, date(2026, 6, 30))  # fora: antes de julho
    lanc(db, "despesa", 80, date(2026, 12, 1))
    meses = service.ultimos_meses(db, 1, hoje=HOJE).meses
    assert [(m.ano, m.mes) for m in meses] == [
        (2026, 7), (2026, 8), (2026, 9), (2026, 10), (2026, 11), (2026, 12)
    ]
    assert meses[0].receitas == Decimal("1000")
    assert meses[1].receitas == meses[1].despesas == Decimal("0")
    assert meses[5].despesas == Decimal("80")


def test_ultimos_meses_atravessa_a_virada_do_ano(db):
    meses = service.ultimos_meses(db, 1, hoje=date(2027, 2, 10)).meses
    assert [(m.ano, m.mes) for m in meses] == [
        (2026, 9), (2026, 10), (2026, 11), (2026, 12), (2027, 1), (2027, 2)
    ]


# ---------- RN18: isolamento entre usuários ----------
def test_rn18_painel_ignora_dados_de_outro_usuario(db):
    lanc(db, "receita", 777, date(2026, 12, 1), categoria_id=4, usuario_id=2)
    lanc(db, "despesa", 50, date(2026, 12, 2), categoria_id=4, usuario_id=2)
    conta(db, HOJE - timedelta(days=1), usuario_id=2)
    resumo = service.montar_resumo(db, 1, 2026, 12, hoje=HOJE)
    assert resumo.saldo == Decimal("0") and resumo.ultimas_transacoes == []
    assert resumo.contas.atrasadas == []
    assert service.despesas_por_categoria(db, 1, 2026, 12).itens == []


# ---------- Rotas (contrato da API) ----------
def test_rotas_do_painel_respondem_com_o_formato_esperado(client, db):
    hoje = date.today()
    lanc(db, "receita", 500, hoje, descricao="Salário")
    lanc(db, "despesa", 120, hoje, descricao="Mercado")

    resumo = client.get("/painel/resumo").json()
    assert resumo["saldo"] == "380.00"
    assert resumo["receitas_mes"] == "500.00" and resumo["despesas_mes"] == "120.00"
    assert resumo["ultimas_transacoes"][0]["categoria"]["nome"]

    por_categoria = client.get("/painel/despesas-por-categoria").json()
    assert por_categoria["itens"][0]["categoria"] == "Alimentação"
    assert por_categoria["itens"][0]["percentual"] == "100.0"

    assert len(client.get("/painel/ultimos-meses").json()["meses"]) == 6


def test_rota_do_resumo_recusa_mes_invalido(client):
    assert client.get("/painel/resumo", params={"mes": 13}).status_code == 422