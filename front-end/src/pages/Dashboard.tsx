// I_Dashboard (RF025, RF026, RF027): resumo do mês, últimas transações,
// contas a pagar e gráficos.
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { formatCurrency, formatDate } from '../shared/utils/formatters'
import GraficoDespesas from '../features/painel/components/GraficoDespesas'
import GraficoMeses from '../features/painel/components/GraficoMeses'
import { usePainel } from '../features/painel/hooks/usePainel'
import type { ContaResumo } from '../features/painel/types'
import '../features/lancamentos/lancamentos.css' // classes .tabela, .vazio, .aviso
import '../features/painel/painel.css'

function mesAtual(): string {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
}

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
  const [mes, setMes] = useState(mesAtual()) // formato "AAAA-MM"
  const [ano, numeroMes] = mes.split('-').map(Number)
  const { dados, carregando, erro } = usePainel(ano, numeroMes)

  return (
    <main className="painel">
      <header className="painel-topo">
        <h1>Dashboard</h1>
        <label>
          Mês
          <input type="month" value={mes} onChange={(e) => e.target.value && setMes(e.target.value)} />
        </label>
      </header>

      {erro && <p className="aviso aviso-erro">{erro}</p>}
      {carregando && !dados && <p>Carregando…</p>}

      {dados && (
        <>
          <section className="cartoes" aria-label="Resumo do mês">
            <div className="cartao">
              <span>Saldo atual</span>
              <strong className={Number(dados.resumo.saldo) < 0 ? 'negativo' : 'positivo'}>
                {formatCurrency(dados.resumo.saldo)}
              </strong>
            </div>
            <div className="cartao">
              <span>Receitas do mês</span>
              <strong className="positivo">{formatCurrency(dados.resumo.receitas_mes)}</strong>
            </div>
            <div className="cartao">
              <span>Despesas do mês</span>
              <strong className="negativo">{formatCurrency(dados.resumo.despesas_mes)}</strong>
            </div>
          </section>

          <div className="painel-grade">
            <section className="painel-bloco">
              <h2>Últimas transações</h2>
              {dados.resumo.ultimas_transacoes.length === 0 ? (
                <p className="vazio">Nenhuma transação registrada ainda.</p>
              ) : (
                <ul>
                  {dados.resumo.ultimas_transacoes.map((t) => (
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

            <section className="painel-bloco largo">
              <h2>Despesas por categoria</h2>
              <GraficoDespesas itens={dados.porCategoria.itens} />
            </section>

            <section className="painel-bloco largo">
              <h2>Receitas e despesas dos últimos 6 meses</h2>
              <GraficoMeses meses={dados.meses} />
            </section>
          </div>
        </>
      )}
    </main>
  )
}