"""Testes do módulo Contas a pagar (RF014 a RF018).

Regras cobertas: RN05 (atrasada), RN06 (paga vira despesa), RN10 (conta e
lançamento mudam juntos), RN18 (cada um só vê as suas), RN25 (só categoria
de despesa) e RN26 (uma conta gera um único lançamento).

As datas são calculadas a partir de hoje, para os testes não "vencerem" com
o tempo. Todos rodam como a usuária 1 (ver conftest.py).
"""
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.models import ContaPagar, Lancamento

HOJE = date.today()
ONTEM = HOJE - timedelta(days=1)
EM_3_DIAS = HOJE + timedelta(days=3)
EM_30_DIAS = HOJE + timedelta(days=30)

# Categorias do conftest: 1 = receita da usuária 1; 2 e 3 = despesas dela;
# 4 = despesa da usuária 2


def corpo(descricao="Conta de luz", valor="150.75", vencimento=EM_30_DIAS,
          categoria_id=2, **extra):
    """Monta o JSON enviado ao POST/PUT /contas."""
    return {
        "descricao": descricao,
        "valor": valor,
        "vencimento": vencimento.isoformat(),
        "categoria_id": categoria_id,
        **extra,
    }


def cadastrar(client, **campos):
    """Cadastra uma conta pela API e devolve o JSON da resposta."""
    resposta = client.post("/contas", json=corpo(**campos))
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def lancamentos(db):
    return db.scalars(select(Lancamento)).all()


# ---------- RF014: cadastrar ----------

def test_rf014_cadastra_conta_pendente(client):
    conta = cadastrar(client)
    assert conta["status"] == "pendente"
    assert conta["lancamento_id"] is None
    assert Decimal(conta["valor"]) == Decimal("150.75")


def test_rf014_conta_ja_vencida_nasce_atrasada(client):
    assert cadastrar(client, vencimento=ONTEM)["status"] == "atrasada"


def test_rn25_recusa_categoria_de_receita(client):
    resposta = client.post("/contas", json=corpo(categoria_id=1))
    assert resposta.status_code == 422
    assert resposta.json()["campo"] == "categoria_id"


def test_rn18_recusa_categoria_de_outro_usuario(client):
    assert client.post("/contas", json=corpo(categoria_id=4)).status_code == 422


def test_rf014_recusa_valor_zero_e_descricao_vazia(client):
    assert client.post("/contas", json=corpo(valor="0")).status_code == 422
    assert client.post("/contas", json=corpo(descricao="   ")).status_code == 422


def test_rf014_ja_foi_paga_cria_a_despesa_junto(client, db):
    conta = cadastrar(client, ja_foi_paga=True)
    assert conta["status"] == "paga"
    [lancamento] = lancamentos(db)
    assert lancamento.id == conta["lancamento_id"]


# ---------- RF015: consultar ----------

def test_rf015_lista_em_ordem_de_vencimento(client):
    cadastrar(client, descricao="Longe", vencimento=EM_30_DIAS)
    cadastrar(client, descricao="Perto", vencimento=EM_3_DIAS)
    nomes = [c["descricao"] for c in client.get("/contas").json()]
    assert nomes == ["Perto", "Longe"]


def test_rn05_pendente_vencida_vira_atrasada_na_consulta(client, db):
    # Conta gravada direto no banco como pendente, mas com vencimento ontem
    db.add(ContaPagar(usuario_id=1, categoria_id=2, descricao="Água",
                      valor=Decimal("80"), vencimento=ONTEM, status="pendente"))
    db.commit()
    [conta] = client.get("/contas").json()
    assert conta["status"] == "atrasada"


def test_rf015_destaca_conta_que_vence_em_ate_7_dias(client):
    cadastrar(client, descricao="Perto", vencimento=EM_3_DIAS)
    cadastrar(client, descricao="Longe", vencimento=EM_30_DIAS)
    destaque = {c["descricao"]: c["vence_em_breve"] for c in client.get("/contas").json()}
    assert destaque == {"Perto": True, "Longe": False}


def test_rf015_filtra_por_status(client):
    cadastrar(client, descricao="Atrasada", vencimento=ONTEM)
    cadastrar(client, descricao="Em dia")
    resposta = client.get("/contas", params={"status": "atrasada"}).json()
    assert [c["descricao"] for c in resposta] == ["Atrasada"]


def test_rn18_nao_lista_contas_de_outro_usuario(client, db):
    db.add(ContaPagar(usuario_id=2, categoria_id=4, descricao="Do Beto",
                      valor=Decimal("10"), vencimento=EM_30_DIAS))
    db.commit()
    assert client.get("/contas").json() == []


# ---------- RF018: marcar como paga ----------

def test_rn06_pagar_cria_a_despesa_no_extrato(client, db):
    conta = cadastrar(client)
    paga = client.post(f"/contas/{conta['id']}/pagar").json()
    assert paga["status"] == "paga"

    lancamento = db.get(Lancamento, paga["lancamento_id"])
    assert (lancamento.tipo, lancamento.valor, lancamento.descricao, lancamento.data) == (
        "despesa", Decimal("150.75"), "Conta de luz", HOJE)


def test_rn26_nao_paga_a_mesma_conta_duas_vezes(client, db):
    conta = cadastrar(client)
    client.post(f"/contas/{conta['id']}/pagar")
    segunda = client.post(f"/contas/{conta['id']}/pagar")
    assert segunda.status_code == 409
    assert len(lancamentos(db)) == 1


def test_rf018_desfazer_pagamento_apaga_a_despesa(client, db):
    conta = cadastrar(client, vencimento=ONTEM, ja_foi_paga=True)
    aberta = client.post(f"/contas/{conta['id']}/desfazer-pagamento").json()
    assert (aberta["status"], aberta["lancamento_id"]) == ("atrasada", None)
    assert lancamentos(db) == []


def test_rf018_desfazer_conta_nao_paga_da_erro(client):
    conta = cadastrar(client)
    assert client.post(f"/contas/{conta['id']}/desfazer-pagamento").status_code == 409


def test_rn18_nao_paga_conta_de_outro_usuario(client, db):
    alheia = ContaPagar(usuario_id=2, categoria_id=4, descricao="Do Beto",
                        valor=Decimal("10"), vencimento=EM_30_DIAS)
    db.add(alheia)
    db.commit()
    assert client.post(f"/contas/{alheia.id}/pagar").status_code == 404


# ---------- RF016: alterar ----------

def test_rf016_alterar_recalcula_o_status(client):
    conta = cadastrar(client)
    alterada = client.put(f"/contas/{conta['id']}",
                          json=corpo(descricao="Água", vencimento=ONTEM)).json()
    assert (alterada["descricao"], alterada["status"]) == ("Água", "atrasada")


def test_rn10_alterar_conta_paga_atualiza_a_despesa(client, db):
    conta = cadastrar(client, ja_foi_paga=True)
    client.put(f"/contas/{conta['id']}",
               json=corpo(descricao="Luz nova", valor="200.00", categoria_id=3))

    lancamento = db.get(Lancamento, conta["lancamento_id"])
    db.refresh(lancamento)
    assert (lancamento.descricao, lancamento.valor, lancamento.categoria_id) == (
        "Luz nova", Decimal("200"), 3)


def test_rn25_alterar_tambem_recusa_categoria_de_receita(client):
    conta = cadastrar(client)
    assert client.put(f"/contas/{conta['id']}", json=corpo(categoria_id=1)).status_code == 422


# ---------- RF017: excluir ----------

def test_rf017_exclui_conta_em_aberto(client, db):
    conta = cadastrar(client)
    assert client.delete(f"/contas/{conta['id']}").status_code == 204
    assert db.scalars(select(ContaPagar)).all() == []


def test_rn10_excluir_conta_paga_exclui_a_despesa(client, db):
    conta = cadastrar(client, ja_foi_paga=True)
    assert client.delete(f"/contas/{conta['id']}").status_code == 204
    assert lancamentos(db) == []


def test_rf017_excluir_conta_inexistente_da_404(client):
    assert client.delete("/contas/999").status_code == 404
