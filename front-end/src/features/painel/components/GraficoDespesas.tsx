// RF026: despesas do mês por categoria, com valor e percentual, do maior para o menor.
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { formatCurrency } from '../../../shared/utils/formatters'
import type { DespesaCategoria } from '../types'

// Cores das fatias, nos tons do tema (se houver mais categorias que cores, a lista recomeça)
const CORES = ['#d9824a', '#8fa06a', '#f0a06c', '#b4c58f', '#b0602a', '#c4b8a6', '#6f7d4f', '#e8b48a']

export default function GraficoDespesas({ itens }: { itens: DespesaCategoria[] }) {
  if (itens.length === 0) {
    return <p className="vazio">Sem despesas neste período.</p>
  }

  const dados = itens.map((i) => ({ nome: i.categoria, valor: Number(i.valor) }))

  return (
    <div className="grafico-categorias">
      <div className="grafico-pizza" role="img" aria-label="Gráfico de despesas por categoria">
        <ResponsiveContainer width="100%" height={220}>
          <PieChart>
            <Pie data={dados} dataKey="valor" nameKey="nome" innerRadius={60} outerRadius={95} paddingAngle={2} stroke="none">
              {dados.map((_, i) => (
                <Cell key={i} fill={CORES[i % CORES.length]} />
              ))}
            </Pie>
            <Tooltip formatter={(valor) => formatCurrency(Number(valor))} />
          </PieChart>
        </ResponsiveContainer>
      </div>

      <table className="tabela legenda">
        <thead>
          <tr>
            <th>Categoria</th>
            <th className="direita">Valor</th>
            <th className="direita">%</th>
          </tr>
        </thead>
        <tbody>
          {itens.map((i, idx) => (
            <tr key={i.categoria_id}>
              <td>
                <span className="cor" style={{ background: CORES[idx % CORES.length] }} />
                {i.categoria}
                {/* Só visual: barra com o percentual da categoria (sem texto) */}
                <span className="barra-categoria" aria-hidden="true">
                  <span
                    style={{
                      width: `${Math.min(Number(i.percentual), 100)}%`,
                      background: CORES[idx % CORES.length],
                    }}
                  />
                </span>
              </td>
              <td className="direita">{formatCurrency(i.valor)}</td>
              <td className="direita">{Number(i.percentual).toLocaleString('pt-BR')}%</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}