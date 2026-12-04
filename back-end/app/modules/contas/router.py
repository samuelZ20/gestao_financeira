"""Rotas das contas a pagar (RF014 a RF018)."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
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


@router.post("/{conta_id}/pagar", response_model=ContaSaida)
def marcar_conta_como_paga(conta_id: int, db: Db, usuario_id: UsuarioId):
    """RF018 - Marcar conta como paga (gera a despesa no extrato)."""
    return service.marcar_como_paga(db, usuario_id, conta_id)


@router.post("/{conta_id}/desfazer-pagamento", response_model=ContaSaida)
def desfazer_pagamento_da_conta(conta_id: int, db: Db, usuario_id: UsuarioId):
    """RF018 - Desfazer o pagamento (apaga a despesa gerada)."""
    return service.desfazer_pagamento(db, usuario_id, conta_id)


@router.put("/{conta_id}", response_model=ContaSaida)
def alterar_conta(conta_id: int, dados: ContaEntrada, db: Db, usuario_id: UsuarioId):
    """RF016 - Alterar conta a pagar."""
    return service.alterar(db, usuario_id, conta_id, dados)


@router.delete("/{conta_id}", status_code=204)
def excluir_conta(conta_id: int, db: Db, usuario_id: UsuarioId):
    """RF017 - Excluir conta a pagar (a confirmação é feita na tela)."""
    service.excluir(db, usuario_id, conta_id)
    return Response(status_code=204)