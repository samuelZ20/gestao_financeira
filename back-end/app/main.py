from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.modules.acesso.router import router as acesso_router
from app.modules.categorias.router import router as categorias_router
from app.modules.contas.router import router as contas_router
from app.modules.lancamentos.router import router as lancamentos_router
from app.modules.lancamentos.router import tratar_erro_de_regra
from app.modules.lancamentos.service import RegraDeNegocioError
from app.modules.metas.router import router as metas_router
from app.modules.orcamento.router import router as orcamento_router
from app.modules.painel.router import router as painel_router

app = FastAPI(title="Meu Bolso API")
app.add_exception_handler(RegraDeNegocioError, tratar_erro_de_regra)
app.include_router(acesso_router)
app.include_router(categorias_router)
app.include_router(contas_router)
app.include_router(lancamentos_router)
app.include_router(metas_router)
app.include_router(orcamento_router)
app.include_router(painel_router)

# Deixa o front-end (porta 5173) chamar esta API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/hello")
def hello():
    return {"mensagem": "Olá do Meu Bolso!"}
