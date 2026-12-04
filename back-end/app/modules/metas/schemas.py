from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DesejoEntrada(BaseModel):
    """Dados enviados pelo front ao cadastrar (RF021) ou alterar (RF023) um desejo."""

    model_config = ConfigDict(str_strip_whitespace=True)  # tira espaços do começo e do fim

    # RN29: nome obrigatório. Depois de tirar os espaços, "   " vira "" e é recusado
    nome: str = Field(min_length=1, max_length=100)
    descricao: str | None = Field(default=None, max_length=200)  # opcional
    # RN29: valor maior que zero; cabe no Numeric(12, 2) do banco
    valor: Decimal = Field(gt=0, max_digits=12, decimal_places=2)

    @field_validator("descricao")
    @classmethod
    def descricao_vazia_vira_none(cls, valor: str | None) -> str | None:
        """Descrição em branco ("" ou só espaços) é guardada como None."""
        return valor or None


class DesejoSaida(BaseModel):
    """Desejo devolvido pela API (RF022)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    descricao: str | None
    valor: Decimal


class DesejoComSituacao(DesejoSaida):
    """Desejo da lista (RF022) com a situação de compra calculada pela RN08."""

    pode_comprar: bool  # saldo atual >= valor do desejo
    falta: Decimal  # quanto falta juntar (0 quando pode comprar)
    progresso: int  # de 0 a 100: quanto do valor o saldo já cobre
