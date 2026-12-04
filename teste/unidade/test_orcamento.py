"""Testes do módulo Orçamento (RF019 e RF020).

Regras cobertas: RN07 (uso = despesas do mês ÷ limite), RN12 (um limite por
categoria, mês e ano), RN18 (cada um só vê os seus), RN27 (limite maior que
zero e só para despesa) e RN28 (alerta em 90% e acima de 100%).

Todos rodam como a usuária 1 (ver conftest.py).
"""
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models import Lancamento, Orcamento

# Categorias do conftest: 1 = receita da usuária 1; 2 (Alimentação) e
# 3 (Lazer) = despesas dela; 4 = despesa da usuária 2
MES, ANO = 12, 2026


def limite(valor="1000.00", categoria_id=2, mes=MES, ano=ANO):
    """Monta o JSON enviado ao PUT /orcamentos."""
    return {"categoria_id": categoria_id, "mes": mes, "ano": ano, "valor_limite": valor}


def definir(client, **campos):
    resposta = client.put("/orcamentos", json=limite(**campos))
    assert resposta.status_code == 200, resposta.text
    return resposta.json()


def gastar(db, valor, categoria_id=2, dia=date(ANO, MES, 10), tipo="despesa", usuario_id=1):
    """Grava um lançamento direto no banco, como se viesse do Extrato."""
    db.add(Lancamento(usuario_id=usuario_id, categoria_id=categoria_id, tipo=tipo,
                      valor=Decimal(valor), data=dia, descricao="Gasto"))
    db.commit()


def uso(client, mes=MES, ano=ANO):
    return client.get("/orcamentos", params={"mes": mes, "ano": ano}).json()


# ---------- RF019: definir, alterar e remover ----------

def test_rf019_define_limite_da_categoria(client):
    criado = definir(client)
    assert (criado["categoria_nome"], Decimal(criado["valor_limite"])) == (
        "Alimentação", Decimal("1000"))
    assert (Decimal(criado["gasto"]), criado["percentual"], criado["alerta"]) == (
        Decimal("0"), 0.0, None)


def test_rn12_definir_de_novo_altera_em_vez_de_duplicar(client, db):
    definir(client, valor="1000.00")
    definir(client, valor="1500.00")
    [orcamento] = db.scalars(select(Orcamento)).all()
    assert orcamento.valor_limite == Decimal("1500")


def test_rn12_meses_diferentes_tem_limites_separados(client, db):
    definir(client, mes=11)
    definir(client, mes=12)
    assert len(db.scalars(select(Orcamento)).all()) == 2


@pytest.mark.parametrize("valor", ["0", "-50"])
def test_rn27_recusa_limite_zero_ou_negativo(client, valor):
    assert client.put("/orcamentos", json=limite(valor=valor)).status_code == 422


def test_rn27_recusa_categoria_de_receita(client):
    resposta = client.put("/orcamentos", json=limite(categoria_id=1))
    assert resposta.status_code == 422
    assert resposta.json()["campo"] == "categoria_id"


def test_rn18_recusa_categoria_de_outro_usuario(client):
    assert client.put("/orcamentos", json=limite(categoria_id=4)).status_code == 422


def test_rf019_recusa_mes_invalido(client):
    assert client.put("/orcamentos", json=limite(mes=13)).status_code == 422


def test_rf019_remove_limite(client, db):
    criado = definir(client)
    assert client.delete(f"/orcamentos/{criado['id']}").status_code == 204
    assert db.scalars(select(Orcamento)).all() == []


def test_rf019_remover_limite_inexistente_da_404(client):
    assert client.delete("/orcamentos/999").status_code == 404


# ---------- RF020: acompanhar o uso ----------

def test_rn07_uso_soma_so_as_despesas_da_categoria_no_mes(client, db):
    definir(client, valor="1000.00")
    gastar(db, "300.00")
    gastar(db, "200.00")
    gastar(db, "999.00", categoria_id=3)  # outra categoria
    gastar(db, "999.00", dia=date(ANO, 11, 30))  # outro mês
    gastar(db, "999.00", dia=date(ANO + 1, 1, 1))  # mês seguinte
    [item] = uso(client)
    assert (Decimal(item["gasto"]), item["percentual"], item["alerta"]) == (
        Decimal("500"), 50.0, None)


@pytest.mark.parametrize(
    ("gasto", "alerta"),
    [("899.99", None), ("900.00", "atencao"), ("1000.00", "atencao"), ("1000.01", "ultrapassado")],
)
def test_rn28_alertas_em_90_e_acima_de_100(client, db, gasto, alerta):
    definir(client, valor="1000.00")
    gastar(db, gasto)
    assert uso(client)[0]["alerta"] == alerta


def test_rf020_lista_so_o_mes_pedido_em_ordem_de_nome(client):
    definir(client, categoria_id=3)  # Lazer
    definir(client, categoria_id=2)  # Alimentação
    definir(client, categoria_id=2, mes=11)
    assert [i["categoria_nome"] for i in uso(client)] == ["Alimentação", "Lazer"]


def test_rf020_sem_mes_usa_o_mes_atual(client):
    hoje = date.today()
    definir(client, mes=hoje.month, ano=hoje.year)
    assert len(client.get("/orcamentos").json()) == 1


def test_rn18_nao_lista_limite_de_outro_usuario(client, db):
    db.add(Orcamento(usuario_id=2, categoria_id=4, mes=MES, ano=ANO,
                     valor_limite=Decimal("100")))
    db.commit()
    assert uso(client) == []


def test_rf020_alerta_depois_de_um_lancamento(client, db):
    definir(client, valor="100.00")
    gastar(db, "95.00")
    resposta = client.get("/orcamentos/alerta",
                          params={"categoria_id": 2, "data": f"{ANO}-{MES:02d}-15"}).json()
    assert (resposta["percentual"], resposta["alerta"]) == (95.0, "atencao")


def test_rf020_alerta_de_categoria_sem_limite_e_vazio(client):
    resposta = client.get("/orcamentos/alerta", params={"categoria_id": 3})
    assert resposta.status_code == 200
    assert resposta.json() is None