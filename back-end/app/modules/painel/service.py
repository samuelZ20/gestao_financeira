"""Cálculos do painel (RF025 a RF027). Só lê dados; nada aqui altera o banco."""
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Categoria, ContaPagar, Lancamento
from app.modules.painel.schemas import (
    ContasResumo,
    DespesaCategoria,
    DespesasPorCategoriaSaida,
    MesResumo,
    ResumoSaida,
    UltimosMesesSaida,
)

QTD_ULTIMAS_TRANSACOES = 5
DIAS_PROXIMAS = 7  # RF015: contas que vencem nos próximos 7 dias
QTD_MESES_GRAFICO = 6  # RF027
ZERO = Decimal("0")


def _limites_do_mes(ano: int, mes: int) -> tuple[date, date]:
    """Primeiro dia do mês e primeiro dia do mês seguinte (fim exclusivo)."""
    inicio = date(ano, mes, 1)
    proximo = date(ano + 1, 1, 1) if mes == 12 else date(ano, mes + 1, 1)
    return inicio, proximo


def _meses_atras(ano: int, mes: int, quantidade: int) -> tuple[int, int]:
    """O (ano, mês) que fica `quantidade` meses antes do informado."""
    posicao = ano * 12 + (mes - 1) - quantidade
    return posicao // 12, posicao % 12 + 1


def _soma_por_tipo(tipo: str):
    """Expressão SQL: soma dos valores do tipo dado (0 quando não há nenhum)."""
    return func.coalesce(func.sum(case((Lancamento.tipo == tipo, Lancamento.valor), else_=0)), 0)


def calcular_saldo(db: Session, usuario_id: int, hoje: date) -> Decimal:
    """RN03: receitas menos despesas de todos os lançamentos até hoje."""
    receitas, despesas = db.execute(
        select(_soma_por_tipo("receita"), _soma_por_tipo("despesa")).where(
            Lancamento.usuario_id == usuario_id, Lancamento.data <= hoje
        )
    ).one()
    return Decimal(receitas) - Decimal(despesas)


def totais_do_mes(db: Session, usuario_id: int, ano: int, mes: int) -> tuple[Decimal, Decimal]:
    """Total de receitas e de despesas do mês escolhido."""
    inicio, fim = _limites_do_mes(ano, mes)
    receitas, despesas = db.execute(
        select(_soma_por_tipo("receita"), _soma_por_tipo("despesa")).where(
            Lancamento.usuario_id == usuario_id,
            Lancamento.data >= inicio,
            Lancamento.data < fim,
        )
    ).one()
    return Decimal(receitas), Decimal(despesas)


def ultimas_transacoes(db: Session, usuario_id: int) -> list[Lancamento]:
    """Os lançamentos mais recentes (de qualquer mês), do mais novo para o mais antigo."""
    consulta = (
        select(Lancamento)
        .options(joinedload(Lancamento.categoria))  # evita uma consulta por linha
        .where(Lancamento.usuario_id == usuario_id)
        .order_by(Lancamento.data.desc(), Lancamento.id.desc())
        .limit(QTD_ULTIMAS_TRANSACOES)
    )
    return list(db.scalars(consulta))


def resumo_de_contas(db: Session, usuario_id: int, hoje: date) -> ContasResumo:
    """Contas atrasadas e contas que vencem nos próximos 7 dias (RN05).

    Uma conta pendente com vencimento anterior a hoje já conta como atrasada,
    mesmo que o status ainda não tenha sido atualizado no banco.
    """
    limite = hoje + timedelta(days=DIAS_PROXIMAS)
    nao_paga = ContaPagar.status != "paga"

    base = select(ContaPagar).where(ContaPagar.usuario_id == usuario_id, nao_paga)
    atrasadas = db.scalars(
        base.where(ContaPagar.vencimento < hoje).order_by(ContaPagar.vencimento)
    )
    proximas = db.scalars(
        base.where(ContaPagar.vencimento >= hoje, ContaPagar.vencimento <= limite).order_by(
            ContaPagar.vencimento
        )
    )
    return ContasResumo(atrasadas=list(atrasadas), proximas=list(proximas))


def montar_resumo(
    db: Session, usuario_id: int, ano: int, mes: int, hoje: date | None = None
) -> ResumoSaida:
    """RF025: saldo, receitas e despesas do mês, últimas transações e contas."""
    hoje = hoje or date.today()
    receitas, despesas = totais_do_mes(db, usuario_id, ano, mes)
    return ResumoSaida(
        ano=ano,
        mes=mes,
        saldo=calcular_saldo(db, usuario_id, hoje),
        receitas_mes=receitas,
        despesas_mes=despesas,
        ultimas_transacoes=ultimas_transacoes(db, usuario_id),
        contas=resumo_de_contas(db, usuario_id, hoje),
    )


def despesas_por_categoria(
    db: Session, usuario_id: int, ano: int, mes: int
) -> DespesasPorCategoriaSaida:
    """RF026: despesas do mês somadas por categoria, da maior para a menor."""
    inicio, fim = _limites_do_mes(ano, mes)
    soma = func.sum(Lancamento.valor)
    linhas = db.execute(
        select(Categoria.id, Categoria.nome, soma)
        .join(Categoria, Categoria.id == Lancamento.categoria_id)
        .where(
            Lancamento.usuario_id == usuario_id,
            Lancamento.tipo == "despesa",
            Lancamento.data >= inicio,
            Lancamento.data < fim,
        )
        .group_by(Categoria.id, Categoria.nome)
        .order_by(soma.desc(), Categoria.nome)
    ).all()

    total = sum((Decimal(valor) for _, _, valor in linhas), ZERO)
    itens = [
        DespesaCategoria(
            categoria_id=categoria_id,
            categoria=nome,
            valor=Decimal(valor),
            percentual=(Decimal(valor) * 100 / total).quantize(
                Decimal("0.1"), rounding=ROUND_HALF_UP
            ),
        )
        for categoria_id, nome, valor in linhas
    ]
    return DespesasPorCategoriaSaida(ano=ano, mes=mes, total=total, itens=itens)


def ultimos_meses(
    db: Session, usuario_id: int, hoje: date | None = None
) -> UltimosMesesSaida:
    """RF027: receitas e despesas de cada um dos últimos 6 meses (o atual incluso).

    Meses sem lançamentos aparecem com zero, para o gráfico não "pular" meses.
    """
    hoje = hoje or date.today()
    ano_ini, mes_ini = _meses_atras(hoje.year, hoje.month, QTD_MESES_GRAFICO - 1)
    inicio = date(ano_ini, mes_ini, 1)
    _, fim = _limites_do_mes(hoje.year, hoje.month)

    ano_mes = (
        func.extract("year", Lancamento.data),
        func.extract("month", Lancamento.data),
    )
    linhas = db.execute(
        select(*ano_mes, _soma_por_tipo("receita"), _soma_por_tipo("despesa"))
        .where(
            Lancamento.usuario_id == usuario_id,
            Lancamento.data >= inicio,
            Lancamento.data < fim,
        )
        .group_by(*ano_mes)
    ).all()
    por_mes = {(int(a), int(m)): (Decimal(r), Decimal(d)) for a, m, r, d in linhas}

    meses = []
    for atras in range(QTD_MESES_GRAFICO - 1, -1, -1):
        ano, mes = _meses_atras(hoje.year, hoje.month, atras)
        receitas, despesas = por_mes.get((ano, mes), (ZERO, ZERO))
        meses.append(MesResumo(ano=ano, mes=mes, receitas=receitas, despesas=despesas))
    return UltimosMesesSaida(meses=meses)