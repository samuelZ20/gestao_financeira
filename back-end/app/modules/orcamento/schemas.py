"""Formatos de entrada e saída do orçamento por categoria (RF019 e RF020)."""
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

Alerta = Literal["atencao", "ultrapassado"]


class LimiteEntrada(BaseModel):
    """Dados do formulário I_FormularioLimite (RF019)."""

    categoria_id: int
    mes: int = Field(ge=1, le=12)
    ano: int = Field(ge=1000, le=9999)
    valor_limite: Decimal = Field(gt=0, max_digits=12, decimal_places=2)  # RN27


class UsoOrcamento(BaseModel):
    """Limite de uma categoria no mês e quanto dele já foi usado (RF020)."""

    id: int
    categoria_id: int
    categoria_nome: str
    mes: int
    ano: int
    valor_limite: Decimal
    gasto: Decimal  # RN07: soma das despesas da categoria no mês
    percentual: float  # RN07: gasto ÷ limite, em %, com 1 casa decimal
    alerta: Alerta | None  # RN28: "atencao" a partir de 90%, "ultrapassado" acima de 100%
