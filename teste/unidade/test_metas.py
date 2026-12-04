"""Testes de unidade do módulo Metas/Desejos (RF021 a RF024).

Regras cobertas: RN29 (nome obrigatório e valor maior que zero),
RN08 (situação do desejo: pode comprar, quanto falta e progresso),
RN03 (saldo = receitas menos despesas até hoje) e
"só do próprio usuário" (desejo de outro usuário responde 404).

Lembrete das fixtures: o client roda como o usuário 1 (Ana);
o usuário 2 é o Beto. A Ana tem a categoria 1 (receita) e a 2 (despesa).
"""
from datetime import date, timedelta
from decimal import Decimal

from app.models import Categoria, Desejo, Lancamento
from app.modules.metas import service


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


# ---------- RF022 / RN08: situação do desejo ----------
def lancar(db, tipo: str, valor: str, usuario_id: int = 1, data: date | None = None) -> None:
    """Cria um lançamento direto no banco (por padrão da Ana, com data de hoje).

    Ana: receita na categoria 1 e despesa na categoria 2.
    """
    categoria_id = 1 if tipo == "receita" else 2
    if usuario_id == 2:
        # O Beto só tem a categoria 4 (despesa); cria uma de receita para ele
        categoria = Categoria(usuario_id=2, nome="Salário", tipo="receita")
        db.add(categoria)
        db.flush()
        categoria_id = categoria.id if tipo == "receita" else 4
    db.add(
        Lancamento(
            usuario_id=usuario_id, categoria_id=categoria_id, tipo=tipo,
            valor=Decimal(valor), data=data or date.today(), descricao="Teste",
        )
    )
    db.commit()


def com_saldo_1000(db) -> None:
    """Saldo da Ana = 1000: receita de 1500 menos despesa de 500."""
    lancar(db, "receita", "1500.00")
    lancar(db, "despesa", "500.00")


def situacao_de(client, nome: str = "Notebook") -> dict:
    """Busca a lista (GET /desejos) e devolve o desejo com esse nome."""
    return next(d for d in client.get("/desejos").json() if d["nome"] == nome)


def test_rn08_saldo_maior_que_o_valor_pode_comprar(client, db):
    # Arrange
    com_saldo_1000(db)
    novo(client, valor="500.00")

    # Act
    d = situacao_de(client)

    # Assert
    assert d["pode_comprar"] is True
    assert Decimal(str(d["falta"])) == Decimal("0")
    assert d["progresso"] == 100


def test_rn08_saldo_igual_ao_valor_pode_comprar(client, db):
    # Arrange: limite exato (saldo >= valor)
    com_saldo_1000(db)
    novo(client, valor="1000.00")

    # Act
    d = situacao_de(client)

    # Assert
    assert d["pode_comprar"] is True
    assert Decimal(str(d["falta"])) == Decimal("0")
    assert d["progresso"] == 100


def test_rn08_um_centavo_acima_do_saldo_nao_pode_comprar(client, db):
    # Arrange: logo acima do limite
    com_saldo_1000(db)
    novo(client, valor="1000.01")

    # Act
    d = situacao_de(client)

    # Assert
    assert d["pode_comprar"] is False
    assert Decimal(str(d["falta"])) == Decimal("0.01")
    assert d["progresso"] == 99  # 99,999% arredonda para baixo


def test_rn08_falta_e_progresso_proporcional(client, db):
    # Arrange
    com_saldo_1000(db)
    novo(client, valor="4000.00")

    # Act
    d = situacao_de(client)

    # Assert
    assert d["pode_comprar"] is False
    assert Decimal(str(d["falta"])) == Decimal("3000.00")
    assert d["progresso"] == 25


def test_rn08_saldo_negativo_falta_cobrir_o_negativo_e_o_valor(client, db):
    # Arrange: só despesa -> saldo -200
    lancar(db, "despesa", "200.00")
    novo(client, valor="500.00")

    # Act
    d = situacao_de(client)

    # Assert
    assert d["pode_comprar"] is False
    # falta = valor - saldo = 500 - (-200): precisa cobrir os 200 negativos e os 500
    assert Decimal(str(d["falta"])) == Decimal("700.00")
    assert d["progresso"] == 0  # nunca negativo


def test_rn08_sem_lancamentos_progresso_zero(client):
    # Arrange: a Ana não tem lançamentos (saldo 0)
    novo(client, valor="300.00")

    # Act
    d = situacao_de(client)

    # Assert
    assert d["pode_comprar"] is False
    assert Decimal(str(d["falta"])) == Decimal("300.00")
    assert d["progresso"] == 0


def test_rn03_lancamento_futuro_nao_entra_no_saldo(client, db):
    # Arrange: receita só amanhã
    lancar(db, "receita", "5000.00", data=date.today() + timedelta(days=1))
    novo(client, valor="100.00")

    # Act
    d = situacao_de(client)

    # Assert
    assert d["pode_comprar"] is False
    assert d["progresso"] == 0


def test_rn03_lancamento_de_hoje_entra_no_saldo(client, db):
    # Arrange: limite da data (hoje entra)
    lancar(db, "receita", "100.00", data=date.today())
    novo(client, valor="100.00")

    # Act
    d = situacao_de(client)

    # Assert
    assert d["pode_comprar"] is True


def test_rn03_lancamentos_do_beto_nao_entram_no_saldo_da_ana(client, db):
    # Arrange
    lancar(db, "receita", "5000.00", usuario_id=2)
    novo(client, valor="100.00")

    # Act
    d = situacao_de(client)

    # Assert
    assert d["pode_comprar"] is False
    assert d["progresso"] == 0


def test_rf022_saldo_calculado_uma_vez_so_por_lista(client, db, monkeypatch):
    # Arrange: três desejos e um contador de chamadas do cálculo de saldo
    novo(client, nome="A")
    novo(client, nome="B")
    novo(client, nome="C")
    chamadas = []

    def saldo_falso(db, usuario_id, hoje):
        chamadas.append(usuario_id)
        return Decimal("0")

    monkeypatch.setattr(service, "calcular_saldo", saldo_falso)

    # Act
    r = client.get("/desejos")

    # Assert
    assert len(r.json()) == 3
    assert chamadas == [1]


def test_rf022_situacao_atualiza_depois_de_nova_receita(client, db):
    # Arrange
    novo(client, valor="200.00")
    assert situacao_de(client)["pode_comprar"] is False
    lancar(db, "receita", "200.00")

    # Act
    d = situacao_de(client)

    # Assert
    assert d["pode_comprar"] is True


def test_rn08_calcular_situacao_progresso_nunca_passa_de_100_nem_fica_negativo():
    # Arrange
    casos = [
        (Decimal("999999"), Decimal("1.00"), 100),
        (Decimal("-50"), Decimal("10.00"), 0),
        (Decimal("0"), Decimal("10.00"), 0),
        (Decimal("0.01"), Decimal("10.00"), 0),  # 0,1% vira 0
        (Decimal("9.99"), Decimal("10.00"), 99),
    ]

    # Act
    resultados = [service.calcular_situacao(s, v)["progresso"] for s, v, _ in casos]

    # Assert
    assert resultados == [esperado for _, _, esperado in casos]
