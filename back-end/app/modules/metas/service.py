"""Regras de negócio das metas/desejos (RF021 a RF024)."""
from datetime import date
from decimal import ROUND_FLOOR, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Desejo
from app.modules.lancamentos.service import RegraDeNegocioError
from app.modules.metas.schemas import DesejoComSituacao, DesejoEntrada
from app.modules.painel.service import calcular_saldo

CENTAVO = Decimal("0.01")


def listar(db: Session, usuario_id: int) -> list[Desejo]:
    """RF022: lista os desejos do usuário (só os dele), em ordem de nome."""
    consulta = (
        select(Desejo).where(Desejo.usuario_id == usuario_id).order_by(Desejo.nome)
    )
    return list(db.scalars(consulta))


def calcular_situacao(saldo: Decimal, valor: Decimal) -> dict:
    """RN08: a situação de um desejo, comparando o saldo atual com o valor dele.

    - pode_comprar: o saldo cobre o valor (saldo >= valor);
    - falta: quanto falta juntar (0 quando pode comprar);
    - progresso: de 0 a 100, a parte do valor que o saldo já cobre,
      arredondada para baixo (99,99% mostra 99, para não parecer 100 sem ser).
    """
    if saldo >= valor:
        return {"pode_comprar": True, "falta": Decimal("0.00"), "progresso": 100}

    falta = (valor - saldo).quantize(CENTAVO)
    if saldo <= 0:
        progresso = 0  # saldo zerado ou negativo: nada juntado ainda
    else:
        progresso = int((saldo * 100 / valor).to_integral_value(rounding=ROUND_FLOOR))
    return {"pode_comprar": False, "falta": falta, "progresso": min(progresso, 100)}


def listar_com_situacao(db: Session, usuario_id: int) -> list[DesejoComSituacao]:
    """RF022: lista os desejos do usuário com a situação de cada um (RN08).

    O saldo (RN03: receitas menos despesas até hoje) é calculado UMA vez só
    e comparado com todos os desejos.
    """
    saldo = calcular_saldo(db, usuario_id, date.today())
    return [
        DesejoComSituacao(
            id=d.id,
            nome=d.nome,
            descricao=d.descricao,
            valor=d.valor,
            **calcular_situacao(saldo, d.valor),
        )
        for d in listar(db, usuario_id)
    ]


def _buscar_do_usuario(db: Session, usuario_id: int, desejo_id: int) -> Desejo:
    """Só enxerga desejo do próprio usuário.

    Desejo de outro usuário responde igual a um que não existe,
    para não revelar que ele existe.
    """
    desejo = db.scalar(
        select(Desejo).where(Desejo.id == desejo_id, Desejo.usuario_id == usuario_id)
    )
    if desejo is None:
        raise RegraDeNegocioError("Desejo não encontrado.", 404)
    return desejo


def cadastrar(db: Session, usuario_id: int, dados: DesejoEntrada) -> Desejo:
    """RF021: cria um desejo do usuário. A RN29 já foi checada no schema."""
    desejo = Desejo(
        usuario_id=usuario_id,
        nome=dados.nome,
        descricao=dados.descricao,
        valor=dados.valor,
    )
    db.add(desejo)
    db.commit()
    db.refresh(desejo)
    return desejo


def alterar(
    db: Session, usuario_id: int, desejo_id: int, dados: DesejoEntrada
) -> Desejo:
    """RF023: muda o nome, a descrição e/ou o valor de um desejo do usuário."""
    desejo = _buscar_do_usuario(db, usuario_id, desejo_id)
    desejo.nome = dados.nome
    desejo.descricao = dados.descricao
    desejo.valor = dados.valor
    db.commit()
    db.refresh(desejo)
    return desejo


def excluir(db: Session, usuario_id: int, desejo_id: int) -> None:
    """RF024: exclui um desejo do usuário."""
    desejo = _buscar_do_usuario(db, usuario_id, desejo_id)
    db.delete(desejo)
    db.commit()
