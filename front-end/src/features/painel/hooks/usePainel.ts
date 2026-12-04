import { useEffect, useState } from 'react'
import {
  buscarDespesasPorCategoria,
  buscarEvolucao,
  buscarResumo,
} from '../services/painelService'
import type { DespesasPorCategoria, Evolucao, Resumo } from '../types'

interface DadosPainel {
  resumo: Resumo
  porCategoria: DespesasPorCategoria
  evolucao: Evolucao
}

// Busca tudo que o Dashboard mostra sempre que o período (ou o limite da lista) muda (RF025 a RF027).
// Com `ativo` falso (datas incompletas ou invertidas) não busca nada e mantém a tela como está.
export function usePainel(inicio: string, fim: string, limite: number, ativo: boolean) {
  const [dados, setDados] = useState<DadosPainel | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState('')

  useEffect(() => {
    if (!ativo) return
    let cancelado = false // ignora respostas antigas se o período mudou no meio da busca
    Promise.all([
      buscarResumo(inicio, fim, limite),
      buscarDespesasPorCategoria(inicio, fim),
      buscarEvolucao(inicio, fim),
    ])
      .then(([resumo, porCategoria, evolucao]) => {
        if (cancelado) return
        setDados({ resumo, porCategoria, evolucao })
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
  }, [inicio, fim, limite, ativo])

  return { dados, carregando, erro }
}
