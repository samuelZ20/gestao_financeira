"""Regras de negócio das contas a pagar (RF014 a RF018)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Categoria, ContaPagar
from app.modules.contas.schemas import ContaEntrada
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


def cadastrar(db: Session, usuario_id: int, dados: ContaEntrada) -> ContaPagar:
    """RF014: cria a conta como pendente. A opção "já foi paga" usa o RF018."""
    _buscar_categoria_despesa(db, usuario_id, dados.categoria_id)

    conta = ContaPagar(
        usuario_id=usuario_id,
        descricao=dados.descricao,
        valor=dados.valor,
        vencimento=dados.vencimento,
        categoria_id=dados.categoria_id,
        status="pendente",
    )
    db.add(conta)
    db.commit()
    db.refresh(conta)
    return conta