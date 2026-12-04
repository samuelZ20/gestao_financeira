// I_Dashboard (RF025, RF026, RF027): resumo do mês, últimas transações,
// contas a pagar e gráficos. RF020: orçamento do mês.
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { formatCurrency, formatDate } from '../shared/utils/formatters'
import GraficoDespesas from '../features/painel/components/GraficoDespesas'
import GraficoEvolucao from '../features/painel/components/GraficoEvolucao'
import FiltroPeriodo from '../features/painel/components/FiltroPeriodo'
import { usePainel } from '../features/painel/hooks/usePainel'
import PainelOrcamento from '../features/orcamento/components/PainelOrcamento'
import { mesAtual, periodoValido } from '../features/painel/periodo'
import type { Periodo } from '../features/painel/periodo'
import type { ContaResumo } from '../features/painel/types'
import '../features/lancamentos/lancamentos.css' // classes .tabela, .vazio, .aviso
import '../features/painel/painel.css'

const QTD_INICIAL = 5
const QTD_A_MAIS = 10

function ListaContas({ titulo, contas, vazio }: { titulo: string; contas: ContaResumo[]; vazio: string }) {
  return (
    <>
      <h3>
        {titulo} ({contas.length})
      </h3>
      {contas.length === 0 ? (
        <p className="vazio">{vazio}</p>
      ) : (
        <ul>
          {contas.map((c) => (
            <li key={c.id}>
              <span>
                {c.descricao} · vence em {formatDate(c.vencimento)}
              </span>
              <strong>{formatCurrency(c.valor)}</strong>
            </li>
          ))}
        </ul>
      )}
    </>
  )
}

export default function Dashboard() {
  const [periodo, setPeriodo] = useState(mesAtual())
  const [limite, setLimite] = useState(QTD_INICIAL) // quantas transações a lista mostra
  const { dados, carregando, erro } = usePainel(
    periodo.inicio,
    periodo.fim,
    limite,
    periodoValido(periodo),
  )

  // Ao mudar o período, a lista de transações volta ao tamanho inicial.
  function escolher(novo: Periodo) {
    setPeriodo(novo)
    setLimite(QTD_INICIAL)
  }

  return (
    <main className="painel">
      <header className="painel-topo">
        <div className="titulo-tela">
          <p className="sobretitulo">Resumo</p>
          <h1>Dashboard</h1>
        </div>
      </header>

      <FiltroPeriodo periodo={periodo} onChange={escolher} />

      {erro && <p className="aviso aviso-erro">{erro}</p>}
      {carregando && !dados && <p>Carregando…</p>}

      {dados && (
        <>
          <section className="cartoes" aria-label="Resumo do período">
            <div className="cartao">
              <span>Saldo atual</span>
              <strong className={Number(dados.resumo.saldo) < 0 ? 'negativo' : 'positivo'}>
                {formatCurrency(dados.resumo.saldo)}
              </strong>
            </div>
            <div className="cartao">
              <span>Receitas do período</span>
              <strong className="positivo">{formatCurrency(dados.resumo.receitas)}</strong>
            </div>
            <div className="cartao">
              <span>Despesas do período</span>
              <strong className="negativo">{formatCurrency(dados.resumo.despesas)}</strong>
            </div>
          </section>

          <div className="painel-grade">
            <section className="painel-bloco">
              <h2>Transações do período</h2>
              {dados.resumo.transacoes.length === 0 ? (
                <p className="vazio">Nenhuma transação neste período.</p>
              ) : (
                <ul>
                  {dados.resumo.transacoes.map((t) => (
                    <li key={t.id}>
                      <span>
                        {formatDate(t.data)} · {t.descricao} ({t.categoria.nome})
                      </span>
                      <strong className={t.tipo === 'receita' ? 'positivo' : 'negativo'}>
                        {t.tipo === 'receita' ? '+ ' : '− '}
                        {formatCurrency(t.valor)}
                      </strong>
                    </li>
                  ))}
                </ul>
              )}
              {dados.resumo.total_transacoes > dados.resumo.transacoes.length && (
                <p>
                  <button
                    type="button"
                    className="secundario"
                    onClick={() => setLimite(limite + QTD_A_MAIS)}
                  >
                    Ver mais ({dados.resumo.total_transacoes - dados.resumo.transacoes.length} restantes)
                  </button>
                </p>
              )}
              <p>
                <Link to="/extrato">Ver extrato completo</Link>
              </p>
            </section>

            <section className="painel-bloco">
              <h2>Contas a pagar</h2>
              <div className="contas-atrasadas">
                <ListaContas
                  titulo="Atrasadas"
                  contas={dados.resumo.contas.atrasadas}
                  vazio="Nenhuma conta atrasada."
                />
              </div>
              <ListaContas
                titulo="Vencem nos próximos 7 dias"
                contas={dados.resumo.contas.proximas}
                vazio="Nenhuma conta vence nos próximos 7 dias."
              />
              <p>
                <Link to="/contas">Ver contas a pagar</Link>
              </p>
            </section>

            <PainelOrcamento />

            <section className="painel-bloco largo">
              <h2>Despesas por categoria</h2>
              <GraficoDespesas itens={dados.porCategoria.itens} />
            </section>

            <section className="painel-bloco largo">
              <h2>Receitas e despesas no período</h2>
              <GraficoEvolucao evolucao={dados.evolucao} />
            </section>
          </div>
        </>
      )}
    </main>
  )
}
