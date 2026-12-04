// Chamadas HTTP do módulo Metas/Desejos. O `api` já manda o token em toda requisição.
import { api } from '../../../api/api'
import type { Desejo, DesejoComSituacao, DesejoForm } from '../types'

// Formato que a API devolve: o back usa Decimal, que vira string no JSON ("3500.00")
interface DesejoDaApi {
  id: number
  nome: string
  descricao: string | null
  valor: string
}

// Item da lista: o back manda também a situação (falta também é Decimal -> string)
interface DesejoComSituacaoDaApi extends DesejoDaApi {
  pode_comprar: boolean
  falta: string
  progresso: number
}

// Únicos lugares onde valor e falta viram number. O resto da tela só conhece number.
function converter(d: DesejoDaApi): Desejo {
  return { ...d, valor: Number(d.valor) }
}

function converterComSituacao(d: DesejoComSituacaoDaApi): DesejoComSituacao {
  return { ...d, valor: Number(d.valor), falta: Number(d.falta) }
}

// RF022: os desejos do usuário, em ordem de nome, com a situação de cada um (RN08)
export async function listarDesejos(): Promise<DesejoComSituacao[]> {
  const { data } = await api.get<DesejoComSituacaoDaApi[]>('/desejos')
  return data.map(converterComSituacao)
}

// RF021: a API responde 201 com o desejo criado
export async function cadastrarDesejo(form: DesejoForm): Promise<Desejo> {
  const { data } = await api.post<DesejoDaApi>('/desejos', form)
  return converter(data)
}

// RF023: a API responde 200 com o desejo alterado
export async function alterarDesejo(id: number, form: DesejoForm): Promise<Desejo> {
  const { data } = await api.put<DesejoDaApi>(`/desejos/${id}`, form)
  return converter(data)
}

// RF024: a API responde 204, sem corpo
export async function excluirDesejo(id: number): Promise<void> {
  await api.delete(`/desejos/${id}`)
}
