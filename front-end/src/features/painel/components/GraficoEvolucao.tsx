// RF027: barras agrupadas de receitas e despesas do período escolhido.
// Período curto: uma barra por dia; médio: por mês; longo: por ano.
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { formatCurrency } from '../../../shared/utils/formatters'
import type { Evolucao } from '../types'

const NOMES_MES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']

// A data vem como "AAAA-MM-DD"; separamos o texto para não sofrer com fuso horário.
function rotulo(iso: string, agrupamento: Evolucao['agrupamento']): string {
  const [ano, mes, dia] = iso.split('-')
  if (agrupamento === 'dia') return `${dia}/${mes}`
  if (agrupamento === 'mes') return `${NOMES_MES[Number(mes) - 1]}/${ano.slice(2)}`
  return ano
}

// Valores curtos no eixo (ex.: "R$ 160 mil"), para não cortar o texto.
function abreviar(valor: number): string {
  return `R$ ${valor.toLocaleString('pt-BR', { notation: 'compact' })}`
}

export default function GraficoEvolucao({ evolucao }: { evolucao: Evolucao }) {
  const dados = evolucao.pontos.map((p) => ({
    rotulo: rotulo(p.inicio, evolucao.agrupamento),
    Receitas: Number(p.receitas),
    Despesas: Number(p.despesas),
  }))

  return (
    <div role="img" aria-label="Gráfico de receitas e despesas do período">
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={dados}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e6dacb" />
          <XAxis dataKey="rotulo" interval="preserveStartEnd" />
          <YAxis tickFormatter={(v) => abreviar(Number(v))} width={90} />
          <Tooltip formatter={(valor) => formatCurrency(Number(valor))} />
          <Legend />
          <Bar dataKey="Receitas" fill="#8fa06a" radius={[6, 6, 0, 0]} />
          <Bar dataKey="Despesas" fill="#d9824a" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
