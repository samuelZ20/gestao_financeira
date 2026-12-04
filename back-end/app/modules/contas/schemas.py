"""Formatos de entrada e saída das contas a pagar (RF014 a RF018)."""
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

Status = Literal["pendente", "paga", "atrasada"]

DIAS_AVISO_VENCIMENTO = 7  # RF015: destaca as contas que vencem nos próximos 7 dias


class ContaEntrada(BaseModel):
    """Dados enviados pelo front ao cadastrar (RF014) ou alterar (RF016)."""

    descricao: str = Field(max_length=150)
    valor: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    vencimento: date
    categoria_id: int
    ja_foi_paga: bool = False  # RF014: cadastra e já paga, usando o fluxo do RF018
    recorrente: bool = False  # RN30: "Repetir todo mês"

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
    recorrente: bool = False  # RN30: "Repetir todo mês"

    @computed_field
    @property
    def vence_em_breve(self) -> bool:
        """RF015: pendente e vencendo entre hoje e os próximos 7 dias."""
        hoje = date.today()
        limite = hoje + timedelta(days=DIAS_AVISO_VENCIMENTO)
        return self.status == "pendente" and hoje <= self.vencimento <= limite