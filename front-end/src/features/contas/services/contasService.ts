// Chamadas HTTP do módulo Contas a pagar. O `api` já manda o token em toda requisição.
import { api } from '../../../api/api'
import type { Conta, ContaForm } from '../types'

// Formato que a API devolve: o back usa Decimal, que vira string no JSON ("150.75")
type ContaDaApi = Omit<Conta, 'valor'> & { valor: string }

// Único lugar onde o valor vira number. O resto da tela só conhece number.
function converter(c: ContaDaApi): Conta {
  return { ...c, valor: Number(c.valor) }
}

// RF015: as contas do usuário, em ordem de vencimento (as atrasadas já vêm marcadas)
export async function listarContas(): Promise<Conta[]> {
  const { data } = await api.get<ContaDaApi[]>('/contas')
  return data.map(converter)
}

// RF014: a API responde 201 com a conta criada
export async function cadastrarConta(form: ContaForm): Promise<Conta> {
  const { data } = await api.post<ContaDaApi>('/contas', form)
  return converter(data)
}

// RF016: a API responde 200 com a conta alterada
export async function alterarConta(id: number, form: ContaForm): Promise<Conta> {
  const { data } = await api.put<ContaDaApi>(`/contas/${id}`, form)
  return converter(data)
}

// RF017: a API responde 204, sem corpo
export async function excluirConta(id: number): Promise<void> {
  await api.delete(`/contas/${id}`)
}

// RF018: cria a despesa no extrato e marca a conta como paga
export async function pagarConta(id: number): Promise<Conta> {
  const { data } = await api.post<ContaDaApi>(`/contas/${id}/pagar`)
  return converter(data)
}

// RF018: volta a conta para em aberto e apaga a despesa gerada
export async function desfazerPagamento(id: number): Promise<Conta> {
  const { data } = await api.post<ContaDaApi>(`/contas/${id}/desfazer-pagamento`)
  return converter(data)
}
