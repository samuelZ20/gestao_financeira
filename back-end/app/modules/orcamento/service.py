"""Regras de negócio do orçamento por categoria (RF019 e RF020)."""
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Categoria, Lancamento, Orcamento
from app.modules.lancamentos.service import RegraDeNegocioError
from app.modules.orcamento.schemas import LimiteEntrada, UsoOrcamento

ALERTA_ATENCAO = Decimal("90")  # RN28: a partir de 90% (inclusive)
ALERTA_ULTRAPASSADO = Decimal("100")  # RN28: acima de 100%


def _buscar_categoria_despesa(db: Session, usuario_id: int, categoria_id: int) -> Categoria:
    """RN27: limite só para categoria de despesa do próprio usuário (RN18)."""
    categoria = db.scalar(
        select(Categoria).where(
            Categoria.id == categoria_id, Categoria.usuario_id == usuario_id
        )
    )
    if categoria is None:
        raise RegraDeNegocioError("Categoria não encontrada.", 422, "categoria_id")
    if categoria.tipo != "despesa":
        raise RegraDeNegocioError(
            "O limite só pode ser definido para categoria de despesa.", 422, "categoria_id"
        )
    return categoria


def _periodo(mes: int, ano: int) -> tuple[date, date]:
    """Primeiro dia do mês e primeiro dia do mês seguinte."""
    inicio = date(ano, mes, 1)
    fim = date(ano + 1, 1, 1) if mes == 12 else date(ano, mes + 1, 1)
    return inicio, fim


def _gasto_no_mes(db: Session, usuario_id: int, categoria_id: int, mes: int, ano: int) -> Decimal:
    """RN07: soma das despesas da categoria no mês (zero se não houver)."""
    inicio, fim = _periodo(mes, ano)
    total = db.scalar(
        select(func.coalesce(func.sum(Lancamento.valor), 0)).where(
            Lancamento.usuario_id == usuario_id,
            Lancamento.categoria_id == categoria_id,
            Lancamento.tipo == "despesa",
            Lancamento.data >= inicio,
            Lancamento.data < fim,
        )
    )
    return Decimal(total)


def _alerta(percentual: Decimal) -> str | None:
    """RN28: atenção a partir de 90%; ultrapassado acima de 100%."""
    if percentual > ALERTA_ULTRAPASSADO:
        return "ultrapassado"
    if percentual >= ALERTA_ATENCAO:
        return "atencao"
    return None


def _montar_uso(db: Session, orcamento: Orcamento, categoria_nome: str) -> UsoOrcamento:
    """RF020: junta o limite com o gasto do mês e calcula o percentual (RN07)."""
    gasto = _gasto_no_mes(
        db, orcamento.usuario_id, orcamento.categoria_id, orcamento.mes, orcamento.ano
    )
    percentual = gasto / orcamento.valor_limite * 100
    return UsoOrcamento(
        id=orcamento.id,
        categoria_id=orcamento.categoria_id,
        categoria_nome=categoria_nome,
        mes=orcamento.mes,
        ano=orcamento.ano,
        valor_limite=orcamento.valor_limite,
        gasto=gasto,
        percentual=round(float(percentual), 1),
        alerta=_alerta(percentual),
    )


def definir(db: Session, usuario_id: int, dados: LimiteEntrada) -> UsoOrcamento:
    """RF019: define ou altera o limite da categoria no mês.

    RN12: se a categoria já tem limite nesse mês e ano, o valor é trocado
    em vez de criar um segundo limite.
    """
    categoria = _buscar_categoria_despesa(db, usuario_id, dados.categoria_id)
    orcamento = db.scalar(
        select(Orcamento).where(
            Orcamento.usuario_id == usuario_id,
            Orcamento.categoria_id == dados.categoria_id,
            Orcamento.mes == dados.mes,
            Orcamento.ano == dados.ano,
        )
    )
    if orcamento is None:
        orcamento = Orcamento(
            usuario_id=usuario_id,
            categoria_id=dados.categoria_id,
            mes=dados.mes,
            ano=dados.ano,
        )
        db.add(orcamento)
    orcamento.valor_limite = dados.valor_limite

    db.commit()
    db.refresh(orcamento)
    return _montar_uso(db, orcamento, categoria.nome)


def listar(db: Session, usuario_id: int, mes: int, ano: int) -> list[UsoOrcamento]:
    """RF020: uso de cada categoria com limite no mês, em ordem de nome (RN18)."""
    linhas = db.execute(
        select(Orcamento, Categoria.nome)
        .join(Categoria, Categoria.id == Orcamento.categoria_id)
        .where(
            Orcamento.usuario_id == usuario_id,
            Orcamento.mes == mes,
            Orcamento.ano == ano,
        )
        .order_by(Categoria.nome)
    ).all()
    return [_montar_uso(db, orcamento, nome) for orcamento, nome in linhas]


def uso_da_categoria(
    db: Session, usuario_id: int, categoria_id: int, data: date
) -> UsoOrcamento | None:
    """RF020 (fluxo alternativo): uso da categoria no mês de uma data.

    Usado pela tela depois de registrar um lançamento ou pagar uma conta,
    para mostrar o alerta. Devolve None se a categoria não tem limite.
    """
    linha = db.execute(
        select(Orcamento, Categoria.nome)
        .join(Categoria, Categoria.id == Orcamento.categoria_id)
        .where(
            Orcamento.usuario_id == usuario_id,
            Orcamento.categoria_id == categoria_id,
            Orcamento.mes == data.month,
            Orcamento.ano == data.year,
        )
    ).first()
    if linha is None:
        return None
    orcamento, nome = linha
    return _montar_uso(db, orcamento, nome)


def remover(db: Session, usuario_id: int, orcamento_id: int) -> None:
    """RF019 (fluxo alternativo 2): remove o limite do mês."""
    orcamento = db.scalar(
        select(Orcamento).where(
            Orcamento.id == orcamento_id, Orcamento.usuario_id == usuario_id
        )
    )
    if orcamento is None:
        raise RegraDeNegocioError("Limite não encontrado.", 404)
    db.delete(orcamento)
    db.commit()
