import { useEffect, useState } from 'react'
import {
  buscarDespesasPorCategoria,
  buscarResumo,
  buscarUltimosMeses,
} from '../services/painelService'
import type { DespesasPorCategoria, MesResumo, Resumo } from '../types'

interface DadosPainel {
  resumo: Resumo
  porCategoria: DespesasPorCategoria
  meses: MesResumo[]
}

// Busca tudo que o Dashboard mostra sempre que o mês escolhido muda (RF025 a RF027).
export function usePainel(ano: number, mes: number) {
  const [dados, setDados] = useState<DadosPainel | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState('')

  useEffect(() => {
    let cancelado = false // ignora respostas antigas se o mês mudou no meio da busca
    Promise.all([buscarResumo(ano, mes), buscarDespesasPorCategoria(ano, mes), buscarUltimosMeses()])
      .then(([resumo, porCategoria, meses]) => {
        if (cancelado) return
        setDados({ resumo, porCategoria, meses })
        setErro('')
      })
      .catch(() => {
        if (!cancelado) setErro('Não foi possível carregar o dashboard.')
      })
      .finally(() => {
        if (!cancelado) setCarregando(false)
      })
    return () => {
      cancelado = true
    }
  }, [ano, mes])

  return { dados, carregando, erro }
}