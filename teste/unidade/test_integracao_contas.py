"""Testes da integração Lançamentos x Contas a pagar (tarefa #29, RN10).

A conta paga e o lançamento dela mudam na mesma transação: estas funções do
service de lançamentos não fazem commit, quem chama (o módulo de contas) faz.
"""
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select, update

from app.models import ContaPagar, Lancamento
from app.modules.lancamentos import service
from app.modules.lancamentos.schemas import LancamentoEntrada
from app.modules.lancamentos.service import RegraDeNegocioError


def dados(valor="100.00", categoria_id=2, tipo="despesa", descricao="Conta de luz"):
    return LancamentoEntrada(
        tipo=tipo, descricao=descricao, valor=Decimal(valor),
        data=date(2026, 12, 10), categoria_id=categoria_id,
    )


def conta_pendente(db):
    item = ContaPagar(
        usuario_id=1, categoria_id=2, descricao="Conta de luz",
        valor=Decimal("100"), vencimento=date(2026, 12, 10),
    )
    db.add(item)
    db.commit()
    return item


def pagar(db, conta):
    """O que o módulo de contas faz em RF018: cria o lançamento e liga a conta."""
    lancamento = service.criar_por_conta(db, 1, dados())
    conta.status = "paga"
    conta.lancamento_id = lancamento.id
    db.commit()  # um único commit para os dois (RN10)
    return lancamento


def test_criar_por_conta_nao_confirma_sozinho(db):
    service.criar_por_conta(db, 1, dados())
    db.rollback()  # a conta falhou depois: nada pode ter ficado salvo
    assert db.scalars(select(Lancamento)).all() == []


def test_pagar_conta_gera_a_despesa_ligada_a_ela(db):
    lancamento = pagar(db, conta_pendente(db))
    salvo = db.get(Lancamento, lancamento.id)
    assert (salvo.tipo, salvo.valor, salvo.descricao) == ("despesa", Decimal("100"), "Conta de luz")
    assert service.gerado_por_conta(db, salvo.id) is True


def test_rn10_lancamento_de_conta_paga_continua_bloqueado_na_api(client, db):
    lancamento = pagar(db, conta_pendente(db))
    corpo = {"tipo": "despesa", "descricao": "x", "valor": "1", "categoria_id": 2}
    assert client.put(f"/lancamentos/{lancamento.id}", json=corpo).status_code == 409
    assert client.delete(f"/lancamentos/{lancamento.id}").status_code == 409


def test_alterar_por_conta_atualiza_o_lancamento_mesmo_com_o_bloqueio(db):
    lancamento = pagar(db, conta_pendente(db))
    service.alterar_por_conta(db, 1, lancamento.id, dados("250.00", 3, descricao="Luz de dezembro"))
    db.commit()
    salvo = db.get(Lancamento, lancamento.id)
    assert (salvo.valor, salvo.categoria_id, salvo.descricao) == (
        Decimal("250"), 3, "Luz de dezembro")


def test_alterar_por_conta_continua_validando_a_rn02(db):
    lancamento = pagar(db, conta_pendente(db))
    with pytest.raises(RegraDeNegocioError):  # categoria 1 é de receita
        service.alterar_por_conta(db, 1, lancamento.id, dados(categoria_id=1))


def test_marcar_como_aberta_exclui_o_lancamento_da_conta(db):
    conta = conta_pendente(db)
    lancamento = pagar(db, conta)
    # Primeiro a conta solta o lançamento (status e vínculo no mesmo UPDATE)...
    db.execute(update(ContaPagar).where(ContaPagar.id == conta.id)
               .values(status="pendente", lancamento_id=None))
    # ...depois o lançamento é apagado, e só então vem o commit.
    service.excluir_por_conta(db, 1, lancamento.id)
    db.commit()
    assert db.get(Lancamento, lancamento.id) is None


def test_rn18_funcoes_de_conta_nao_alcancam_lancamento_de_outro_usuario(db):
    de_outro = Lancamento(usuario_id=2, categoria_id=4, tipo="despesa",
                          valor=Decimal("10"), data=date(2026, 12, 1), descricao="Do Beto")
    db.add(de_outro)
    db.commit()
    with pytest.raises(RegraDeNegocioError):
        service.alterar_por_conta(db, 1, de_outro.id, dados())
    with pytest.raises(RegraDeNegocioError):
        service.excluir_por_conta(db, 1, de_outro.id)