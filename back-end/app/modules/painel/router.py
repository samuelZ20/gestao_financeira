from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_usuario_atual_id
from app.modules.painel import service
from app.modules.painel.schemas import (
    DespesasPorCategoriaSaida,
    ResumoSaida,
    UltimosMesesSaida,
)

router = APIRouter(prefix="/painel", tags=["Painel"])

Db = Annotated[Session, Depends(get_db)]
UsuarioId = Annotated[int, Depends(get_usuario_atual_id)]

# Mês e ano são opcionais: quando faltam, vale o mês corrente.
Ano = Annotated[int, Query(default_factory=lambda: date.today().year, ge=2000, le=2100)]
Mes = Annotated[int, Query(default_factory=lambda: date.today().month, ge=1, le=12)]


@router.get("/resumo", response_model=ResumoSaida)
def consultar_resumo(db: Db, usuario_id: UsuarioId, ano: Ano, mes: Mes):
    """RF025 - Consultar resumo do mês."""
    return service.montar_resumo(db, usuario_id, ano, mes)


@router.get("/despesas-por-categoria", response_model=DespesasPorCategoriaSaida)
def consultar_despesas_por_categoria(db: Db, usuario_id: UsuarioId, ano: Ano, mes: Mes):
    """RF026 - Ver gráfico de despesas por categoria."""
    return service.despesas_por_categoria(db, usuario_id, ano, mes)


@router.get("/ultimos-meses", response_model=UltimosMesesSaida)
def consultar_ultimos_meses(db: Db, usuario_id: UsuarioId):
    """RF027 - Ver gráfico de receitas e despesas dos últimos 6 meses."""
    return service.ultimos_meses(db, usuario_id)