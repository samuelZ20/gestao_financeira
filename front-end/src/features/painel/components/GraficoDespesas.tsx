// RF026: despesas do mês por categoria, com valor e percentual, do maior para o menor.
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { formatCurrency } from '../../../shared/utils/formatters'
import type { DespesaCategoria } from '../types'

// Cores das fatias (se houver mais categorias que cores, a lista recomeça)
const CORES = ['#2e7d6b', '#e0a030', '#4f7cac', '#c0563f', '#8a6bb1', '#5a9e4b', '#b5651d', '#6c7a89']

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
            <Pie data={dados} dataKey="valor" nameKey="nome" innerRadius={55} outerRadius={95}>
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