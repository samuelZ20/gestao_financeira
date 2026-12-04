import { api } from '../../../api/api'
import type { DespesasPorCategoria, Evolucao, Resumo } from '../types'

// As datas vão no formato "AAAA-MM-DD"; o período inclui o primeiro e o último dia.
export async function buscarResumo(inicio: string, fim: string, limite: number): Promise<Resumo> {
  const { data } = await api.get<Resumo>('/painel/resumo', { params: { inicio, fim, limite } })
  return data
}

export async function buscarDespesasPorCategoria(
  inicio: string,
  fim: string,
): Promise<DespesasPorCategoria> {
  const { data } = await api.get<DespesasPorCategoria>('/painel/despesas-por-categoria', {
    params: { inicio, fim },
  })
  return data
}

export async function buscarEvolucao(inicio: string, fim: string): Promise<Evolucao> {
  const { data } = await api.get<Evolucao>('/painel/evolucao', { params: { inicio, fim } })
  return data
}
