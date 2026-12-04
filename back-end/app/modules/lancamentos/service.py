"""Regras de negócio dos lançamentos (RF010 a RF013)."""
from calendar import monthrange
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Categoria, ContaPagar, Lancamento
from app.modules.lancamentos.schemas import LancamentoEntrada

MSG_GERADO_POR_CONTA = (
    "Este lançamento foi gerado por uma conta a pagar. "
    "Altere pela tela de Contas a pagar."
)


class RegraDeNegocioError(Exception):
    """Erro de regra de negócio. O router converte em resposta HTTP."""

    def __init__(self, mensagem: str, status: int = 422, campo: str | None = None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status = status
        self.campo = campo


def _buscar_categoria(db: Session, usuario_id: int, categoria_id: int) -> Categoria:
    categoria = db.scalar(
        select(Categoria).where(
            Categoria.id == categoria_id, Categoria.usuario_id == usuario_id
        )
    )
    if categoria is None:
        raise RegraDeNegocioError("Categoria não encontrada.", 422, "categoria_id")
    return categoria


def _validar_categoria_do_tipo(categoria: Categoria, tipo: str) -> None:
    """RN02: despesa usa categoria de despesa, receita usa categoria de receita."""
    if categoria.tipo != tipo:
        raise RegraDeNegocioError(
            f"A categoria escolhida não é do tipo {tipo}.", 422, "categoria_id"
        )


def gerado_por_conta(db: Session, lancamento_id: int) -> bool:
    """RN10: o lançamento foi criado ao pagar uma conta a pagar?"""
    achou = db.scalar(
        select(ContaPagar.id).where(ContaPagar.lancamento_id == lancamento_id)
    )
    return achou is not None


def _buscar_do_usuario(db: Session, usuario_id: int, lancamento_id: int) -> Lancamento:
    """RN18: só enxerga lançamento do próprio usuário."""
    lancamento = db.scalar(
        select(Lancamento).where(
            Lancamento.id == lancamento_id, Lancamento.usuario_id == usuario_id
        )
    )
    if lancamento is None:
        raise RegraDeNegocioError("Lançamento não encontrado.", 404)
    return lancamento


def _adicionar(db: Session, usuario_id: int, dados: LancamentoEntrada) -> Lancamento:
    """Valida (RN02) e adiciona o lançamento à sessão, sem confirmar a transação."""
    categoria = _buscar_categoria(db, usuario_id, dados.categoria_id)
    _validar_categoria_do_tipo(categoria, dados.tipo)

    lancamento = Lancamento(usuario_id=usuario_id, **dados.model_dump())
    db.add(lancamento)
    db.flush()  # gera o id do lançamento, mas ainda dá para desfazer
    return lancamento


def _atualizar(
    db: Session, usuario_id: int, lancamento: Lancamento, dados: LancamentoEntrada
) -> Lancamento:
    """Valida (RN02) e copia os novos dados para o lançamento, sem confirmar."""
    categoria = _buscar_categoria(db, usuario_id, dados.categoria_id)
    _validar_categoria_do_tipo(categoria, dados.tipo)

    for campo, valor in dados.model_dump().items():
        setattr(lancamento, campo, valor)
    db.flush()
    return lancamento


def registrar(db: Session, usuario_id: int, dados: LancamentoEntrada) -> Lancamento:
    """RF010: registra uma receita ou despesa."""
    lancamento = _adicionar(db, usuario_id, dados)
    db.commit()
    db.refresh(lancamento)
    return lancamento


def consultar_mes(
    db: Session,
    usuario_id: int,
    ano: int,
    mes: int,
    tipo: str | None = None,
    categoria_id: int | None = None,
) -> tuple[list[Lancamento], Decimal]:
    """RF011: lista os lançamentos do mês (mais recente primeiro) e o saldo."""
    inicio = date(ano, mes, 1)
    fim = date(ano, mes, monthrange(ano, mes)[1])
    return consultar_periodo(db, usuario_id, inicio, fim, tipo, categoria_id)


def consultar_periodo(
    db: Session,
    usuario_id: int,
    inicio: date,
    fim: date,
    tipo: str | None = None,
    categoria_id: int | None = None,
) -> tuple[list[Lancamento], Decimal]:
    """RF011: lançamentos do período (as duas datas entram), mais recente primeiro, e o saldo."""
    consulta = select(Lancamento).where(
        Lancamento.usuario_id == usuario_id,
        Lancamento.data >= inicio,
        Lancamento.data <= fim,
    )
    if tipo:
        consulta = consulta.where(Lancamento.tipo == tipo)
    if categoria_id:
        consulta = consulta.where(Lancamento.categoria_id == categoria_id)
    consulta = consulta.order_by(Lancamento.data.desc(), Lancamento.id.desc())

    itens = list(db.scalars(consulta))
    saldo = sum(
        (i.valor if i.tipo == "receita" else -i.valor for i in itens), Decimal("0")
    )
    return itens, saldo


def alterar(
    db: Session, usuario_id: int, lancamento_id: int, dados: LancamentoEntrada
) -> Lancamento:
    """RF012: corrige um lançamento."""
    lancamento = _buscar_do_usuario(db, usuario_id, lancamento_id)
    if gerado_por_conta(db, lancamento.id):
        raise RegraDeNegocioError(MSG_GERADO_POR_CONTA, 409)  # RN10

    _atualizar(db, usuario_id, lancamento, dados)
    db.commit()
    db.refresh(lancamento)
    return lancamento


def excluir(db: Session, usuario_id: int, lancamento_id: int) -> None:
    """RF013: exclui um lançamento registrado por engano."""
    lancamento = _buscar_do_usuario(db, usuario_id, lancamento_id)
    if gerado_por_conta(db, lancamento.id):
        raise RegraDeNegocioError(MSG_GERADO_POR_CONTA, 409)  # RN10

    db.delete(lancamento)
    db.commit()


# ---------------------------------------------------------------------------
# Funções para o módulo de Contas a pagar (RF014 a RF018, tarefa #29).
#
# A conta paga e o lançamento dela precisam mudar na MESMA transação (RN10):
# ou os dois ficam salvos, ou nenhum. Por isso estas funções NÃO fazem commit.
# Quem chama (o service de contas) altera a conta e chama db.commit() uma vez.
# Também NÃO bloqueiam o lançamento gerado por conta: é justamente a conta
# a pagar quem tem o direito de mexer nele.
# ---------------------------------------------------------------------------


def criar_por_conta(db: Session, usuario_id: int, dados: LancamentoEntrada) -> Lancamento:
    """RF018 / RN06: cria a despesa da conta que acabou de ser paga.

    Depois de chamar, a conta guarda `lancamento_id` e vira "paga" no mesmo
    UPDATE (o banco exige os dois juntos) e só então o service de contas
    faz o commit.
    """
    return _adicionar(db, usuario_id, dados)


def alterar_por_conta(
    db: Session, usuario_id: int, lancamento_id: int, dados: LancamentoEntrada
) -> Lancamento:
    """RF016 / RN10: atualiza o lançamento de uma conta paga que foi editada."""
    lancamento = _buscar_do_usuario(db, usuario_id, lancamento_id)
    return _atualizar(db, usuario_id, lancamento, dados)


def excluir_por_conta(db: Session, usuario_id: int, lancamento_id: int) -> None:
    """RF017 e RF018 ("marcar como aberta"): apaga o lançamento de uma conta.

    Ordem importante: antes de chamar, a conta precisa ter deixado de apontar
    para o lançamento (apagada, ou com status "pendente" e `lancamento_id`
    nulo no mesmo UPDATE). Senão o banco recusa por causa da chave estrangeira.
    """
    lancamento = _buscar_do_usuario(db, usuario_id, lancamento_id)
    db.delete(lancamento)
    db.flush()