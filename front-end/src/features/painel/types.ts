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
  ano: number
  mes: number
  saldo: string // acumulado até hoje (RN03)
  receitas_mes: string
  despesas_mes: string
  ultimas_transacoes: Transacao[]
  contas: { atrasadas: ContaResumo[]; proximas: ContaResumo[] }
}

export interface DespesaCategoria {
  categoria_id: number
  categoria: string
  valor: string
  percentual: string
}

export interface DespesasPorCategoria {
  ano: number
  mes: number
  total: string
  itens: DespesaCategoria[]
}

export interface MesResumo {
  ano: number
  mes: number
  receitas: string
  despesas: string
}