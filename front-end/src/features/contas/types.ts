// Como a tela usa cada conta a pagar (GET /contas). O valor já chega como number:
// o service converte a string que a API manda (ver contasService.ts).
export type StatusConta = 'pendente' | 'paga' | 'atrasada'

export interface Conta {
  id: number
  descricao: string
  valor: number
  vencimento: string // "2026-12-15"
  categoria_id: number
  status: StatusConta
  lancamento_id: number | null // preenchido quando a conta é paga (RF018)
  vence_em_breve: boolean // RF015: pendente e vence nos próximos 7 dias
  recorrente: boolean // RN30: "Repetir todo mês"
}

// O que o formulário envia ao cadastrar (RF014) ou alterar (RF016)
export interface ContaForm {
  descricao: string
  valor: number
  vencimento: string
  categoria_id: number
  ja_foi_paga?: boolean // só no cadastro: já cria a conta paga (RF018)
  recorrente?: boolean // RN30: ao pagar, cria a do mês seguinte
}

// RN30: nome do mês seguinte ao vencimento, ex.: "2026-12-10" -> "janeiro"
export function mesSeguinte(vencimento: string): string {
  const [ano, mes] = vencimento.split('-').map(Number)
  return new Date(ano, mes, 1).toLocaleDateString('pt-BR', { month: 'long' })
}

// RN30: texto acrescentado ao aviso quando uma conta recorrente é paga
export function avisoProximaRecorrente(vencimento: string): string {
  return ` A de ${mesSeguinte(vencimento)} já foi criada.`
}
