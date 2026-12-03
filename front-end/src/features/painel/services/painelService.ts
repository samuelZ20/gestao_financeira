import { api } from '../../../api/api'
import type { DespesasPorCategoria, MesResumo, Resumo } from '../types'

export async function buscarResumo(ano: number, mes: number): Promise<Resumo> {
  const { data } = await api.get<Resumo>('/painel/resumo', { params: { ano, mes } })
  return data
}

export async function buscarDespesasPorCategoria(
  ano: number,
  mes: number,
): Promise<DespesasPorCategoria> {
  const { data } = await api.get<DespesasPorCategoria>('/painel/despesas-por-categoria', {
    params: { ano, mes },
  })
  return data
}

export async function buscarUltimosMeses(): Promise<MesResumo[]> {
  const { data } = await api.get<{ meses: MesResumo[] }>('/painel/ultimos-meses')
  return data.meses
}