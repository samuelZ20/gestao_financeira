from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.modules.lancamentos.schemas import CategoriaResumo, Tipo


class TransacaoSaida(BaseModel):
    """Uma linha da lista "últimas transações"."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    tipo: Tipo
    descricao: str
    valor: Decimal
    data: date
    categoria: CategoriaResumo


class ContaResumo(BaseModel):
    """Uma conta a pagar mostrada no painel."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    descricao: str
    valor: Decimal
    vencimento: date


class ContasResumo(BaseModel):
    atrasadas: list[ContaResumo]
    proximas: list[ContaResumo]  # vencem nos próximos 7 dias


class ResumoSaida(BaseModel):
    """Resposta do RF025: o que o I_Dashboard mostra."""

    ano: int
    mes: int
    saldo: Decimal  # acumulado até hoje (RN03), não depende do mês escolhido
    receitas_mes: Decimal
    despesas_mes: Decimal
    ultimas_transacoes: list[TransacaoSaida]
    contas: ContasResumo


class DespesaCategoria(BaseModel):
    categoria_id: int
    categoria: str
    valor: Decimal
    percentual: Decimal  # de 0 a 100, com 1 casa decimal


class DespesasPorCategoriaSaida(BaseModel):
    """Resposta do RF026. Lista vazia = "Sem despesas neste mês."."""

    ano: int
    mes: int
    total: Decimal
    itens: list[DespesaCategoria]  # do maior para o menor


class MesResumo(BaseModel):
    ano: int
    mes: int
    receitas: Decimal
    despesas: Decimal


class UltimosMesesSaida(BaseModel):
    """Resposta do RF027: do mês mais antigo para o mais recente."""

    meses: list[MesResumo]