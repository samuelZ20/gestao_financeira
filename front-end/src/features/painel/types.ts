// Formatos das respostas de /painel (a API manda valores em dinheiro como texto)

export interface Transacao {
  id: number
  tipo: 'receita' | 'despesa'
  descricao: string
  valor: string
  data: string
  categoria: { id: number; nome: string }
}

export interface ContaResumo {
  id: number
  descricao: string
  valor: string
  vencimento: string
}

export interface Resumo {
  inicio: string // período escolhido, "AAAA-MM-DD"
  fim: string
  saldo: string // acumulado até hoje (RN03), não depende do período
  receitas: string // do período
  despesas: string // do período
  transacoes: Transacao[] // as mais recentes do período (até o limite pedido)
  total_transacoes: number // quantas existem no período
  contas: { atrasadas: ContaResumo[]; proximas: ContaResumo[] }
}

export interface DespesaCategoria {
  categoria_id: number
  categoria: string
  valor: string
  percentual: string
}

export interface DespesasPorCategoria {
  inicio: string
  fim: string
  total: string
  itens: DespesaCategoria[]
}

export interface PontoEvolucao {
  inicio: string // o dia, o dia 1 do mês ou o dia 1 de janeiro
  receitas: string
  despesas: string
}

export interface Evolucao {
  agrupamento: 'dia' | 'mes' | 'ano'
  pontos: PontoEvolucao[]
}
