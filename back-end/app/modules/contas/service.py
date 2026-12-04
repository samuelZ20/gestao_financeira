"""Regras de negócio das contas a pagar (RF014 a RF018)."""
from datetime import date

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Categoria, ContaPagar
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