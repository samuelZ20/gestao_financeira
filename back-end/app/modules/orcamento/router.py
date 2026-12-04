"""Rotas do orçamento por categoria (RF019 e RF020)."""
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_usuario_atual_id
from app.modules.orcamento import service
from app.modules.orcamento.schemas import LimiteEntrada, UsoOrcamento

router = APIRouter(prefix="/orcamentos", tags=["Orçamento"])

Db = Annotated[Session, Depends(get_db)]
UsuarioId = Annotated[int, Depends(get_usuario_atual_id)]


@router.get("", response_model=list[UsoOrcamento])
def listar_orcamentos(
    db: Db,
    usuario_id: UsuarioId,
    mes: int | None = Query(default=None, ge=1, le=12),
    ano: int | None = Query(default=None, ge=1000, le=9999),
):
    """RF020 - Acompanhar uso do orçamento (sem mês e ano, usa o mês atual)."""
    hoje = date.today()
    return service.listar(db, usuario_id, mes or hoje.month, ano or hoje.year)


@router.get("/alerta", response_model=UsoOrcamento | None)
def alerta_da_categoria(
    db: Db,
    usuario_id: UsuarioId,
    categoria_id: int,
    data: date | None = None,
):
    """RF020 - Uso da categoria no mês da data (para o alerta após salvar)."""
    return service.uso_da_categoria(db, usuario_id, categoria_id, data or date.today())


@router.put("", response_model=UsoOrcamento)
def definir_limite(dados: LimiteEntrada, db: Db, usuario_id: UsuarioId):
    """RF019 - Definir ou alterar o limite da categoria no mês."""
    return service.definir(db, usuario_id, dados)


@router.delete("/{orcamento_id}", status_code=204)
def remover_limite(orcamento_id: int, db: Db, usuario_id: UsuarioId):
    """RF019 - Remover o limite do mês."""
    service.remover(db, usuario_id, orcamento_id)
    return Response(status_code=204)
