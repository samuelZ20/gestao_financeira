"""Rotas das contas a pagar (RF014 a RF018)."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_usuario_atual_id
from app.modules.contas import service
from app.modules.contas.schemas import ContaEntrada, ContaSaida

router = APIRouter(prefix="/contas", tags=["Contas a pagar"])

Db = Annotated[Session, Depends(get_db)]
UsuarioId = Annotated[int, Depends(get_usuario_atual_id)]

@router.get("", response_model=list[ContaSaida])
def listar_contas(
    db: Db,
    usuario_id: UsuarioId,
    status: str | None = Query(default=None, pattern="^(pendente|paga|atrasada)$"),
):
    """RF015 - Consultar contas a pagar (filtro opcional por status)."""
    return service.listar(db, usuario_id, status)

@router.post("", response_model=ContaSaida, status_code=201)
def cadastrar_conta(dados: ContaEntrada, db: Db, usuario_id: UsuarioId):
    """RF014 - Cadastrar conta a pagar."""
    return service.cadastrar(db, usuario_id, dados)