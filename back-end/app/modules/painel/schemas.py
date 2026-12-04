from datetime import date
from decimal import Decimal
from typing import Literal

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

    inicio: date  # período escolhido (as duas datas entram)
    fim: date
    saldo: Decimal  # acumulado até hoje (RN03), não depende do período escolhido
    receitas: Decimal  # do período
    despesas: Decimal  # do período
    transacoes: list[TransacaoSaida]  # as mais recentes do período (até o `limite` pedido)
    total_transacoes: int  # quantas existem no período (para o botão "Ver mais")
    contas: ContasResumo


class DespesaCategoria(BaseModel):
    categoria_id: int
    categoria: str
    valor: Decimal
    percentual: Decimal  # de 0 a 100, com 1 casa decimal


class DespesasPorCategoriaSaida(BaseModel):
    """Resposta do RF026. Lista vazia = "Sem despesas neste período."."""

    inicio: date
    fim: date
    total: Decimal
    itens: list[DespesaCategoria]  # do maior para o menor


class MesResumo(BaseModel):
    ano: int
    mes: int
    receitas: Decimal
    despesas: Decimal


class PontoEvolucao(BaseModel):
    """Um dia, um mês ou um ano do gráfico (conforme o agrupamento)."""

    inicio: date  # o dia, o dia 1 do mês ou o dia 1 de janeiro
    receitas: Decimal
    despesas: Decimal


class EvolucaoSaida(BaseModel):
    """Receitas e despesas do período, do mais antigo para o mais recente."""

    agrupamento: Literal["dia", "mes", "ano"]
    pontos: list[PontoEvolucao]


class UltimosMesesSaida(BaseModel):
    """Resposta do RF027: do mês mais antigo para o mais recente."""

    meses: list[MesResumo]
