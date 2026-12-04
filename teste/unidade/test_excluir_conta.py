"""Testes de unidade do RF005 - Excluir conta e dados (RN20, NF012)."""
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select

from app.core.security import gerar_hash_senha
from app.models import Categoria, Desejo, Lancamento, Usuario

SENHA = "12345678"


def preparar_ana(db):
    """A Ana (usuário 1, o logado nos testes) ganha senha de verdade, um lançamento e um desejo."""
    ana = db.get(Usuario, 1)
    ana.senha_hash = gerar_hash_senha(SENHA)
    db.add_all(
        [
            Lancamento(
                usuario_id=1, categoria_id=2, tipo="despesa", descricao="Mercado",
                valor=Decimal("50.00"), data=date.today(),
            ),
            Desejo(usuario_id=1, nome="Notebook", valor=Decimal("3000.00")),
        ]
    )
    db.commit()


def contar(db, modelo, usuario_id):
    coluna = modelo.id if modelo is Usuario else modelo.usuario_id
    return db.scalar(select(func.count()).select_from(modelo).where(coluna == usuario_id))


def test_rf005_senha_correta_exclui_o_usuario_e_todos_os_dados(client, db):
    # Arrange
    preparar_ana(db)

    # Act
    resposta = client.request("DELETE", "/acesso/conta", json={"senha": SENHA})

    # Assert
    assert resposta.status_code == 204
    for modelo in (Usuario, Categoria, Lancamento, Desejo):
        assert contar(db, modelo, 1) == 0, f"sobrou {modelo.__name__} da Ana"


def test_rf005_dados_dos_outros_usuarios_continuam(client, db):
    # Arrange: o Beto (usuário 2) tem 1 categoria
    preparar_ana(db)

    # Act
    client.request("DELETE", "/acesso/conta", json={"senha": SENHA})

    # Assert
    assert contar(db, Usuario, 2) == 1
    assert contar(db, Categoria, 2) == 1


def test_rn20_senha_incorreta_nao_exclui_nada(client, db):
    # Arrange
    preparar_ana(db)

    # Act
    resposta = client.request("DELETE", "/acesso/conta", json={"senha": "senhaerrada"})

    # Assert: 403 (e não 401, que o front trataria como "login vencido")
    assert resposta.status_code == 403
    assert resposta.json() == {"detail": "Senha incorreta.", "campo": "senha"}
    assert contar(db, Usuario, 1) == 1
    assert contar(db, Lancamento, 1) == 1
    assert contar(db, Desejo, 1) == 1


def test_rf005_sem_senha_e_recusado(client):
    # Act
    resposta = client.request("DELETE", "/acesso/conta", json={})

    # Assert
    assert resposta.status_code == 422
