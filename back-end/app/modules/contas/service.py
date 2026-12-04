"""Regras de negócio das contas a pagar (RF014 a RF018)."""
import calendar
from datetime import date

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Categoria, ContaPagar, Lancamento
from app.modules.contas.schemas import ContaEntrada
from app.modules.lancamentos import service as lancamentos_service
from app.modules.lancamentos.schemas import LancamentoEntrada
from app.modules.lancamentos.service import RegraDeNegocioError


def _buscar_categoria_despesa(db: Session, usuario_id: int, categoria_id: int) -> Categoria:
    """RN25: a conta só aceita categoria de despesa do próprio usuário (RN18)."""
    categoria = db.scalar(
        select(Categoria).where(
            Categoria.id == categoria_id, Categoria.usuario_id == usuario_id
        )
    )
    if categoria is None:
        raise RegraDeNegocioError("Categoria não encontrada.", 422, "categoria_id")
    if categoria.tipo != "despesa":
        raise RegraDeNegocioError(
            "Escolha uma categoria de despesa.", 422, "categoria_id"
        )
    return categoria


def _buscar_do_usuario(db: Session, usuario_id: int, conta_id: int) -> ContaPagar:
    """RN18: só enxerga conta do próprio usuário.

    Trava a linha até o commit (FOR UPDATE). Assim, dois cliques seguidos
    em "Marcar como paga" não criam dois lançamentos (RN26).
    """
    conta = db.scalar(
        select(ContaPagar)
        .where(ContaPagar.id == conta_id, ContaPagar.usuario_id == usuario_id)
        .with_for_update()
    )
    if conta is None:
        raise RegraDeNegocioError("Conta não encontrada.", 404)
    return conta


def _status_em_aberto(conta: ContaPagar) -> str:
    """RN05: conta não paga é atrasada se já venceu, senão pendente."""
    return "atrasada" if conta.vencimento < date.today() else "pendente"


def mesmo_dia_no_mes_seguinte(vencimento: date) -> date:
    """RN30: mesmo dia no mês seguinte; se o dia não existir, o último dia do mês.

    Ex.: 10/12 -> 10/01 do ano seguinte; 31/01 -> 28/02 (ou 29 em ano bissexto).
    """
    ano, mes = (vencimento.year + 1, 1) if vencimento.month == 12 else (
        vencimento.year, vencimento.month + 1
    )
    ultimo_dia = calendar.monthrange(ano, mes)[1]
    return date(ano, mes, min(vencimento.day, ultimo_dia))


def _criar_proxima_recorrente(db: Session, usuario_id: int, conta: ContaPagar) -> None:
    """RN30: ao pagar uma conta recorrente, cria a do mês seguinte, sem commit.

    Não duplica: se já existe uma conta igual (descrição, categoria e
    vencimento), não cria outra. Assim, pagar, desfazer e pagar de novo
    não gera duas.
    """
    vencimento = mesmo_dia_no_mes_seguinte(conta.vencimento)
    ja_existe = db.scalar(
        select(ContaPagar.id).where(
            ContaPagar.usuario_id == usuario_id,
            ContaPagar.descricao == conta.descricao,
            ContaPagar.categoria_id == conta.categoria_id,
            ContaPagar.vencimento == vencimento,
        )
    )
    if ja_existe is not None:
        return
    proxima = ContaPagar(
        usuario_id=usuario_id,
        descricao=conta.descricao,
        valor=conta.valor,
        vencimento=vencimento,
        categoria_id=conta.categoria_id,
        recorrente=True,
    )
    proxima.status = _status_em_aberto(proxima)
    db.add(proxima)


def _pagar(db: Session, usuario_id: int, conta: ContaPagar) -> None:
    """RF018: cria a despesa da conta e liga os dois, sem fazer commit (RN06).

    Quem chama faz um único commit: ou a conta e o lançamento ficam salvos
    juntos, ou nenhum dos dois (NF005).
    """
    if conta.status == "paga":  # RN26: uma conta gera um único lançamento
        raise RegraDeNegocioError("Esta conta já foi paga.", 409)

    lancamento = lancamentos_service.criar_por_conta(
        db,
        usuario_id,
        LancamentoEntrada(
            tipo="despesa",
            descricao=conta.descricao,
            valor=conta.valor,
            data=date.today(),  # a despesa entra no dia do pagamento
            categoria_id=conta.categoria_id,
        ),
    )
    # O banco exige status "paga" e lancamento_id preenchidos juntos
    conta.lancamento_id = lancamento.id
    conta.status = "paga"

    # RN30: na mesma transação do pagamento, a conta recorrente "reinicia"
    if conta.recorrente:
        _criar_proxima_recorrente(db, usuario_id, conta)


def _salvar(db: Session, conta: ContaPagar) -> ContaPagar:
    """Confirma a transação e devolve a conta atualizada."""
    db.commit()
    db.refresh(conta)
    return conta


def cadastrar(db: Session, usuario_id: int, dados: ContaEntrada) -> ContaPagar:
    """RF014: cria a conta. Com "já foi paga", também gera a despesa (RF018)."""
    _buscar_categoria_despesa(db, usuario_id, dados.categoria_id)

    conta = ContaPagar(
        usuario_id=usuario_id,
        descricao=dados.descricao,
        valor=dados.valor,
        vencimento=dados.vencimento,
        categoria_id=dados.categoria_id,
        recorrente=dados.recorrente,
    )
    conta.status = _status_em_aberto(conta)
    db.add(conta)

    if dados.ja_foi_paga:
        db.flush()  # grava a conta ainda em aberto, sem confirmar
        _pagar(db, usuario_id, conta)
    return _salvar(db, conta)


def _marcar_atrasadas(db: Session, usuario_id: int) -> None:
    """RN05: conta pendente com vencimento antes de hoje passa a atrasada."""
    db.execute(
        update(ContaPagar)
        .where(
            ContaPagar.usuario_id == usuario_id,
            ContaPagar.status == "pendente",
            ContaPagar.vencimento < date.today(),
        )
        .values(status="atrasada")
    )
    db.commit()


def listar(db: Session, usuario_id: int, status: str | None = None) -> list[ContaPagar]:
    """RF015: lista as contas do usuário (RN18), da que vence primeiro à última.

    Antes de listar, atualiza as atrasadas (RN05). Se o status vier,
    traz só as contas daquele status.
    """
    _marcar_atrasadas(db, usuario_id)

    consulta = select(ContaPagar).where(ContaPagar.usuario_id == usuario_id)
    if status:
        consulta = consulta.where(ContaPagar.status == status)
    return list(db.scalars(consulta.order_by(ContaPagar.vencimento, ContaPagar.id)))


def marcar_como_paga(db: Session, usuario_id: int, conta_id: int) -> ContaPagar:
    """RF018: paga a conta e registra a despesa na mesma transação (RN06)."""
    conta = _buscar_do_usuario(db, usuario_id, conta_id)
    _pagar(db, usuario_id, conta)
    return _salvar(db, conta)


def desfazer_pagamento(db: Session, usuario_id: int, conta_id: int) -> ContaPagar:
    """RF018: volta a conta para em aberto e apaga a despesa gerada (RN10).

    RN30: a conta do mês seguinte, se já foi criada, continua existindo.
    """
    conta = _buscar_do_usuario(db, usuario_id, conta_id)
    if conta.status != "paga":
        raise RegraDeNegocioError("Esta conta não está paga.", 409)

    lancamento_id = conta.lancamento_id
    # Primeiro a conta deixa de apontar para o lançamento; só depois ele é apagado
    conta.lancamento_id = None
    conta.status = _status_em_aberto(conta)
    db.flush()
    lancamentos_service.excluir_por_conta(db, usuario_id, lancamento_id)
    return _salvar(db, conta)


def alterar(
    db: Session, usuario_id: int, conta_id: int, dados: ContaEntrada
) -> ContaPagar:
    """RF016: altera a conta. Se já está paga, atualiza junto a despesa (RN10).

    O campo "ja_foi_paga" não vale aqui: para pagar ou desfazer, use o RF018.
    """
    conta = _buscar_do_usuario(db, usuario_id, conta_id)
    _buscar_categoria_despesa(db, usuario_id, dados.categoria_id)  # RN25

    conta.descricao = dados.descricao
    conta.valor = dados.valor
    conta.vencimento = dados.vencimento
    conta.categoria_id = dados.categoria_id
    conta.recorrente = dados.recorrente  # RN30: vale dali para frente

    if conta.status == "paga":
        # A despesa acompanha a conta, mas mantém a data em que foi paga
        lancamento = db.get(Lancamento, conta.lancamento_id)
        lancamentos_service.alterar_por_conta(
            db,
            usuario_id,
            conta.lancamento_id,
            LancamentoEntrada(
                tipo="despesa",
                descricao=conta.descricao,
                valor=conta.valor,
                data=lancamento.data,
                categoria_id=conta.categoria_id,
            ),
        )
    else:
        conta.status = _status_em_aberto(conta)  # RN05: o vencimento pode ter mudado
    return _salvar(db, conta)


def excluir(db: Session, usuario_id: int, conta_id: int) -> None:
    """RF017: exclui a conta. Se está paga, exclui junto a despesa (RN10)."""
    conta = _buscar_do_usuario(db, usuario_id, conta_id)
    lancamento_id = conta.lancamento_id

    # Primeiro sai a conta, que aponta para o lançamento; depois o lançamento
    db.delete(conta)
    db.flush()
    if lancamento_id is not None:
        lancamentos_service.excluir_por_conta(db, usuario_id, lancamento_id)
    db.commit()