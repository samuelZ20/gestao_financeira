"""Formatos de entrada e saída das contas a pagar (RF014 a RF018)."""
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Status = Literal["pendente", "paga", "atrasada"]


class ContaEntrada(BaseModel):
    """Dados enviados pelo front ao cadastrar (RF014) ou alterar (RF016)."""

    descricao: str = Field(max_length=150)
    valor: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    vencimento: date
    categoria_id: int

    @field_validator("descricao")
    @classmethod
    def descricao_obrigatoria(cls, texto: str) -> str:
        texto = texto.strip()
        if not texto:
            raise ValueError("A descrição é obrigatória.")
        return texto


class ContaSaida(BaseModel):
    """Conta devolvida pela API (RF015)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    descricao: str
    valor: Decimal
    vencimento: date
    categoria_id: int
    status: Status
    lancamento_id: int | None  # preenchido quando a conta é paga (RF018)