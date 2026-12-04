from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_usuario_atual_id
from app.modules.metas import service
from app.modules.metas.schemas import DesejoComSituacao, DesejoEntrada, DesejoSaida

router = APIRouter(prefix="/desejos", tags=["Metas"])

Db = Annotated[Session, Depends(get_db)]
UsuarioId = Annotated[int, Depends(get_usuario_atual_id)]


@router.get("", response_model=list[DesejoComSituacao])
def listar_desejos(db: Db, usuario_id: UsuarioId):
    """RF022 - Consultar desejos e situação (RN08)."""
    return service.listar_com_situacao(db, usuario_id)


@router.post("", response_model=DesejoSaida, status_code=201)
def cadastrar_desejo(dados: DesejoEntrada, db: Db, usuario_id: UsuarioId):
    """RF021 - Cadastrar desejo."""
    return service.cadastrar(db, usuario_id, dados)


@router.put("/{desejo_id}", response_model=DesejoSaida)
def alterar_desejo(desejo_id: int, dados: DesejoEntrada, db: Db, usuario_id: UsuarioId):
    """RF023 - Alterar desejo."""
    return service.alterar(db, usuario_id, desejo_id, dados)


@router.delete("/{desejo_id}", status_code=204)
def excluir_desejo(desejo_id: int, db: Db, usuario_id: UsuarioId):
    """RF024 - Excluir desejo."""
    service.excluir(db, usuario_id, desejo_id)
    return Response(status_code=204)
