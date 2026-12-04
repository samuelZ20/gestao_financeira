"""Testes de unidade do módulo Metas/Desejos (RF021 a RF024).

Regras cobertas: RN29 (nome obrigatório e valor maior que zero) e
"só do próprio usuário" (desejo de outro usuário responde 404).

Lembrete das fixtures: o client roda como o usuário 1 (Ana);
o usuário 2 é o Beto.
"""
from decimal import Decimal

from app.models import Desejo


def novo(client, **extra):
    """Cadastra um desejo da Ana pela API. Os campos podem ser trocados em extra."""
    corpo = {"nome": "Notebook", "descricao": "Para estudar", "valor": "3500.00"}
    corpo.update(extra)
    return client.post("/desejos", json=corpo)


def desejo_do_beto(db) -> int:
    """Cria um desejo do usuário 2 (Beto) direto no banco e devolve o id."""
    desejo = Desejo(usuario_id=2, nome="Bicicleta", descricao=None, valor=Decimal("900.00"))
    db.add(desejo)
    db.commit()
    return desejo.id


# ---------- RF021: cadastrar ----------
def test_rf021_cadastrar_valido_devolve_201_e_os_dados(client):
    # Arrange
    corpo = {"nome": "Notebook", "descricao": "Para estudar", "valor": "3500.00"}

    # Act
    r = client.post("/desejos", json=corpo)

    # Assert
    assert r.status_code == 201
    dados = r.json()
    assert isinstance(dados["id"], int)
    assert dados["nome"] == "Notebook"
    assert dados["descricao"] == "Para estudar"
    assert Decimal(str(dados["valor"])) == Decimal("3500.00")


def test_rf021_descricao_em_branco_vira_none(client):
    # Arrange
    descricao_em_branco = "   "

    # Act
    r = novo(client, descricao=descricao_em_branco)

    # Assert
    assert r.status_code == 201
    assert r.json()["descricao"] is None


def test_rf021_sem_descricao_e_aceito(client):
    # Arrange
    corpo = {"nome": "Fone", "valor": "200"}

    # Act
    r = client.post("/desejos", json=corpo)

    # Assert
    assert r.status_code == 201
    assert r.json()["descricao"] is None


def test_rf021_nome_tem_espacos_retirados(client):
    # Arrange
    nome_com_espacos = "  Viagem  "

    # Act
    r = novo(client, nome=nome_com_espacos)

    # Assert
    assert r.status_code == 201
    assert r.json()["nome"] == "Viagem"


# ---------- RN29: valores-limite ----------
def test_rn29_valor_zero_e_recusado(client):
    # Arrange
    valor = "0"

    # Act
    r = novo(client, valor=valor)

    # Assert
    assert r.status_code == 422


def test_rn29_valor_negativo_e_recusado(client):
    # Arrange
    valor = "-10"

    # Act
    r = novo(client, valor=valor)

    # Assert
    assert r.status_code == 422


def test_rn29_valor_minimo_um_centavo_e_aceito(client):
    # Arrange
    valor = "0.01"

    # Act
    r = novo(client, valor=valor)

    # Assert
    assert r.status_code == 201
    assert Decimal(str(r.json()["valor"])) == Decimal("0.01")


def test_rn29_valor_com_tres_casas_decimais_e_recusado(client):
    # Arrange
    valor = "10.001"

    # Act
    r = novo(client, valor=valor)

    # Assert
    assert r.status_code == 422


def test_rn29_nome_vazio_e_recusado(client):
    # Arrange
    nome = ""

    # Act
    r = novo(client, nome=nome)

    # Assert
    assert r.status_code == 422


def test_rn29_nome_so_com_espacos_e_recusado(client):
    # Arrange
    nome = "    "

    # Act
    r = novo(client, nome=nome)

    # Assert
    assert r.status_code == 422


def test_rn29_nome_com_100_caracteres_e_aceito(client):
    # Arrange
    nome = "a" * 100

    # Act
    r = novo(client, nome=nome)

    # Assert
    assert r.status_code == 201


def test_rn29_nome_com_101_caracteres_e_recusado(client):
    # Arrange
    nome = "a" * 101

    # Act
    r = novo(client, nome=nome)

    # Assert
    assert r.status_code == 422


def test_rf021_descricao_com_201_caracteres_e_recusada(client):
    # Arrange
    descricao = "d" * 201

    # Act
    r = novo(client, descricao=descricao)

    # Assert
    assert r.status_code == 422


# ---------- RF022: listar ----------
def test_rf022_lista_so_os_desejos_da_ana_em_ordem_de_nome(client, db):
    # Arrange
    desejo_do_beto(db)
    novo(client, nome="Viagem")
    novo(client, nome="Celular")
    novo(client, nome="Notebook")

    # Act
    r = client.get("/desejos")

    # Assert
    assert r.status_code == 200
    nomes = [d["nome"] for d in r.json()]
    assert nomes == ["Celular", "Notebook", "Viagem"]  # a Bicicleta é do Beto


def test_rf022_lista_vazia_quando_nao_ha_desejos(client):
    # Arrange: a Ana ainda não cadastrou nenhum desejo

    # Act
    r = client.get("/desejos")

    # Assert
    assert r.status_code == 200
    assert r.json() == []


# ---------- RF023: alterar ----------
def test_rf023_alterar_o_proprio_devolve_200_com_os_dados_novos(client):
    # Arrange
    desejo_id = novo(client).json()["id"]
    dados_novos = {"nome": "Notebook gamer", "descricao": "", "valor": "5000.50"}

    # Act
    r = client.put(f"/desejos/{desejo_id}", json=dados_novos)

    # Assert
    assert r.status_code == 200
    dados = r.json()
    assert dados["id"] == desejo_id
    assert dados["nome"] == "Notebook gamer"
    assert dados["descricao"] is None
    assert Decimal(str(dados["valor"])) == Decimal("5000.50")


def test_rf023_alterar_desejo_do_beto_devolve_404(client, db):
    # Arrange
    id_do_beto = desejo_do_beto(db)

    # Act
    r = client.put(
        f"/desejos/{id_do_beto}", json={"nome": "Roubado", "valor": "1.00"}
    )

    # Assert
    assert r.status_code == 404
    assert db.get(Desejo, id_do_beto).nome == "Bicicleta"  # não mudou


def test_rf023_alterar_desejo_inexistente_devolve_404(client):
    # Arrange
    id_inexistente = 9999

    # Act
    r = client.put(f"/desejos/{id_inexistente}", json={"nome": "X", "valor": "1"})

    # Assert
    assert r.status_code == 404


def test_rn29_alterar_com_valor_zero_e_recusado(client):
    # Arrange
    desejo_id = novo(client).json()["id"]

    # Act
    r = client.put(f"/desejos/{desejo_id}", json={"nome": "Notebook", "valor": "0"})

    # Assert
    assert r.status_code == 422


# ---------- RF024: excluir ----------
def test_rf024_excluir_o_proprio_devolve_204_e_some_da_lista(client):
    # Arrange
    desejo_id = novo(client).json()["id"]

    # Act
    r = client.delete(f"/desejos/{desejo_id}")

    # Assert
    assert r.status_code == 204
    ids = [d["id"] for d in client.get("/desejos").json()]
    assert desejo_id not in ids


def test_rf024_excluir_desejo_do_beto_devolve_404(client, db):
    # Arrange
    id_do_beto = desejo_do_beto(db)

    # Act
    r = client.delete(f"/desejos/{id_do_beto}")

    # Assert
    assert r.status_code == 404
    assert db.get(Desejo, id_do_beto) is not None  # continua no banco
