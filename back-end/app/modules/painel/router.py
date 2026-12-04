from calendar import monthrange
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_usuario_atual_id
from app.modules.painel import service
from app.modules.painel.schemas import (
    DespesasPorCategoriaSaida,
    EvolucaoSaida,
    ResumoSaida,
    UltimosMesesSaida,
)

router = APIRouter(prefix="/painel", tags=["Painel"])

Db = Annotated[Session, Depends(get_db)]
UsuarioId = Annotated[int, Depends(get_usuario_atual_id)]

# O período é opcional: quando falta, vale o mês corrente (do dia 1 ao último dia).
Inicio = Annotated[date | None, Query(description="Primeiro dia do período (AAAA-MM-DD)")]
Fim = Annotated[date | None, Query(description="Último dia do período (AAAA-MM-DD)")]


def _periodo(inicio: date | None, fim: date | None) -> tuple[date, date]:
    """Completa o que faltar com o mês corrente e confere a ordem das datas."""
    hoje = date.today()
    inicio = inicio or hoje.replace(day=1)
    fim = fim or hoje.replace(day=monthrange(hoje.year, hoje.month)[1])
    if inicio > fim:
        raise HTTPException(422, "A data inicial não pode ser maior que a data final.")
    return inicio, fim


@router.get("/resumo", response_model=ResumoSaida)
def consultar_resumo(
    db: Db,
    usuario_id: UsuarioId,
    inicio: Inicio = None,
    fim: Fim = None,
    limite: Annotated[int, Query(ge=1, le=100, description="Quantas transações listar")] = 5,
):
    """RF025 - Consultar resumo do período."""
    inicio, fim = _periodo(inicio, fim)
    return service.montar_resumo(db, usuario_id, inicio, fim, limite=limite)


@router.get("/despesas-por-categoria", response_model=DespesasPorCategoriaSaida)
def consultar_despesas_por_categoria(
    db: Db, usuario_id: UsuarioId, inicio: Inicio = None, fim: Fim = None
):
    """RF026 - Ver gráfico de despesas por categoria."""
    inicio, fim = _periodo(inicio, fim)
    return service.despesas_por_categoria(db, usuario_id, inicio, fim)


@router.get("/evolucao", response_model=EvolucaoSaida)
def consultar_evolucao(db: Db, usuario_id: UsuarioId, inicio: Inicio = None, fim: Fim = None):
    """RF027 - Gráfico de receitas e despesas do período (por dia, mês ou ano)."""
    inicio, fim = _periodo(inicio, fim)
    return service.evolucao(db, usuario_id, inicio, fim)


@router.get("/ultimos-meses", response_model=UltimosMesesSaida)
def consultar_ultimos_meses(db: Db, usuario_id: UsuarioId):
    """RF027 - Ver gráfico de receitas e despesas dos últimos 6 meses."""
    return service.ultimos_meses(db, usuario_id)
