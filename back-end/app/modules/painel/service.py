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
    EvolucaoSaida,
    MesResumo,
    PontoEvolucao,
    ResumoSaida,
    UltimosMesesSaida,
)

QTD_ULTIMAS_TRANSACOES = 5
DIAS_PROXIMAS = 7  # RF015: contas que vencem nos próximos 7 dias
QTD_MESES_GRAFICO = 6  # RF027
MAX_DIAS_POR_DIA = 31  # até 31 dias: uma barra por dia
MAX_DIAS_POR_MES = 731  # até cerca de 2 anos: uma barra por mês; acima disso, por ano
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


def totais_do_periodo(
    db: Session, usuario_id: int, inicio: date, fim: date
) -> tuple[Decimal, Decimal]:
    """Total de receitas e de despesas do período (as duas datas entram)."""
    receitas, despesas = db.execute(
        select(_soma_por_tipo("receita"), _soma_por_tipo("despesa")).where(
            Lancamento.usuario_id == usuario_id,
            Lancamento.data >= inicio,
            Lancamento.data <= fim,
        )
    ).one()
    return Decimal(receitas), Decimal(despesas)


def transacoes_do_periodo(
    db: Session, usuario_id: int, inicio: date, fim: date, limite: int
) -> tuple[list[Lancamento], int]:
    """Os `limite` lançamentos mais recentes do período e quantos existem no total."""
    no_periodo = (
        Lancamento.usuario_id == usuario_id,
        Lancamento.data >= inicio,
        Lancamento.data <= fim,
    )
    consulta = (
        select(Lancamento)
        .options(joinedload(Lancamento.categoria))  # evita uma consulta por linha
        .where(*no_periodo)
        .order_by(Lancamento.data.desc(), Lancamento.id.desc())
        .limit(limite)
    )
    total = db.scalar(select(func.count(Lancamento.id)).where(*no_periodo))
    return list(db.scalars(consulta)), int(total or 0)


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
    db: Session,
    usuario_id: int,
    inicio: date,
    fim: date,
    hoje: date | None = None,
    limite: int = QTD_ULTIMAS_TRANSACOES,
) -> ResumoSaida:
    """RF025: saldo, receitas e despesas do período, transações recentes e contas."""
    hoje = hoje or date.today()
    receitas, despesas = totais_do_periodo(db, usuario_id, inicio, fim)
    transacoes, total_transacoes = transacoes_do_periodo(db, usuario_id, inicio, fim, limite)
    return ResumoSaida(
        inicio=inicio,
        fim=fim,
        saldo=calcular_saldo(db, usuario_id, hoje),
        receitas=receitas,
        despesas=despesas,
        transacoes=transacoes,
        total_transacoes=total_transacoes,
        contas=resumo_de_contas(db, usuario_id, hoje),
    )


def despesas_por_categoria(
    db: Session, usuario_id: int, inicio: date, fim: date
) -> DespesasPorCategoriaSaida:
    """RF026: despesas do período somadas por categoria, da maior para a menor."""
    soma = func.sum(Lancamento.valor)
    linhas = db.execute(
        select(Categoria.id, Categoria.nome, soma)
        .join(Categoria, Categoria.id == Lancamento.categoria_id)
        .where(
            Lancamento.usuario_id == usuario_id,
            Lancamento.tipo == "despesa",
            Lancamento.data >= inicio,
            Lancamento.data <= fim,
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
    return DespesasPorCategoriaSaida(inicio=inicio, fim=fim, total=total, itens=itens)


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


def _agrupamento(inicio: date, fim: date) -> str:
    """Escolhe a barra do gráfico pelo tamanho do período."""
    dias = (fim - inicio).days + 1
    if dias <= MAX_DIAS_POR_DIA:
        return "dia"
    return "mes" if dias <= MAX_DIAS_POR_MES else "ano"


def _chave(agrupamento: str, dia: date) -> date:
    """O primeiro dia do dia, do mês ou do ano em que `dia` cai."""
    if agrupamento == "dia":
        return dia
    return dia.replace(day=1) if agrupamento == "mes" else dia.replace(month=1, day=1)


def _proxima(agrupamento: str, chave: date) -> date:
    if agrupamento == "dia":
        return chave + timedelta(days=1)
    if agrupamento == "mes":
        return date(chave.year + (chave.month == 12), chave.month % 12 + 1, 1)
    return date(chave.year + 1, 1, 1)


def evolucao(db: Session, usuario_id: int, inicio: date, fim: date) -> EvolucaoSaida:
    """Receitas e despesas do período, uma barra por dia, mês ou ano (RF027 flexível).

    Dias, meses ou anos sem lançamentos aparecem com zero, para o gráfico não "pular".
    """
    agrupamento = _agrupamento(inicio, fim)
    campos = [func.extract("year", Lancamento.data)]
    if agrupamento != "ano":
        campos.append(func.extract("month", Lancamento.data))
    if agrupamento == "dia":
        campos.append(func.extract("day", Lancamento.data))

    linhas = db.execute(
        select(*campos, _soma_por_tipo("receita"), _soma_por_tipo("despesa"))
        .where(
            Lancamento.usuario_id == usuario_id,
            Lancamento.data >= inicio,
            Lancamento.data <= fim,
        )
        .group_by(*campos)
    ).all()

    por_chave = {}
    for linha in linhas:
        *partes, receitas, despesas = linha
        ano = int(partes[0])
        mes = int(partes[1]) if len(partes) > 1 else 1  # no agrupamento por ano não há mês
        dia = int(partes[2]) if len(partes) > 2 else 1  # nem dia, fora do agrupamento por dia
        por_chave[date(ano, mes, dia)] = (Decimal(receitas), Decimal(despesas))

    pontos = []
    atual = _chave(agrupamento, inicio)
    while atual <= fim:
        receitas, despesas = por_chave.get(atual, (ZERO, ZERO))
        pontos.append(PontoEvolucao(inicio=atual, receitas=receitas, despesas=despesas))
        atual = _proxima(agrupamento, atual)
    return EvolucaoSaida(agrupamento=agrupamento, pontos=pontos)
