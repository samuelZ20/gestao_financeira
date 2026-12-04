// Chamadas HTTP do módulo Orçamento. O `api` já manda o token em toda requisição.
import { api } from '../../../api/api'
import type { LimiteForm, UsoOrcamento } from '../types'

// Formato que a API devolve: o back usa Decimal, que vira string no JSON ("1000.00")
type UsoDaApi = Omit<UsoOrcamento, 'valor_limite' | 'gasto'> & {
  valor_limite: string
  gasto: string
}

// Único lugar onde os valores viram number. O resto da tela só conhece number.
function converter(u: UsoDaApi): UsoOrcamento {
  return { ...u, valor_limite: Number(u.valor_limite), gasto: Number(u.gasto) }
}

// RF020: uso de cada categoria com limite no mês (sem mês e ano, o mês atual)
export async function listarOrcamentos(mes?: number, ano?: number): Promise<UsoOrcamento[]> {
  const { data } = await api.get<UsoDaApi[]>('/orcamentos', { params: { mes, ano } })
  return data.map(converter)
}

// RF019: define ou altera o limite (RN12: um por categoria, mês e ano)
export async function definirLimite(form: LimiteForm): Promise<UsoOrcamento> {
  const { data } = await api.put<UsoDaApi>('/orcamentos', form)
  return converter(data)
}

// RF019 (fluxo alternativo 2): a API responde 204, sem corpo
export async function removerLimite(id: number): Promise<void> {
  await api.delete(`/orcamentos/${id}`)
}

// RF020 (fluxo alternativo 1): uso da categoria no mês da data. null = sem limite.
export async function usoDaCategoria(categoriaId: number, data?: string): Promise<UsoOrcamento | null> {
  const resposta = await api.get<UsoDaApi | null>('/orcamentos/alerta', {
    params: { categoria_id: categoriaId, data },
  })
  return resposta.data ? converter(resposta.data) : null
}
