"""Regras de negócio das contas a pagar (RF014 a RF018)."""
from datetime import date

from sqlalchemy import select, update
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