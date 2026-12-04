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
}

// O que o formulário envia ao cadastrar (RF014) ou alterar (RF016)
export interface ContaForm {
  descricao: string
  valor: number
  vencimento: string
  categoria_id: number
  ja_foi_paga?: boolean // só no cadastro: já cria a conta paga (RF018)
}
