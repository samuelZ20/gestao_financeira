"""Regras de negócio das metas/desejos (RF021 a RF024)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Desejo
from app.modules.lancamentos.service import RegraDeNegocioError
from app.modules.metas.schemas import DesejoEntrada


def listar(db: Session, usuario_id: int) -> list[Desejo]:
    """RF022: lista os desejos do usuário (só os dele), em ordem de nome."""
    consulta = (
        select(Desejo).where(Desejo.usuario_id == usuario_id).order_by(Desejo.nome)
    )
    return list(db.scalars(consulta))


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
