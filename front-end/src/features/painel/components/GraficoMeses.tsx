// RF027: barras agrupadas de receitas e despesas dos últimos 6 meses.
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { formatCurrency } from '../../../shared/utils/formatters'
import type { MesResumo } from '../types'

const NOMES_MES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']

export default function GraficoMeses({ meses }: { meses: MesResumo[] }) {
  const dados = meses.map((m) => ({
    mes: `${NOMES_MES[m.mes - 1]}/${String(m.ano).slice(2)}`,
    Receitas: Number(m.receitas),
    Despesas: Number(m.despesas),
  }))

  return (
    <div role="img" aria-label="Gráfico de receitas e despesas dos últimos 6 meses">
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={dados}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="mes" />
          <YAxis tickFormatter={(v) => formatCurrency(Number(v)).replace(',00', '')} width={80} />
          <Tooltip formatter={(valor) => formatCurrency(Number(valor))} />
          <Legend />
          <Bar dataKey="Receitas" fill="#2e7d6b" />
          <Bar dataKey="Despesas" fill="#c0563f" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}