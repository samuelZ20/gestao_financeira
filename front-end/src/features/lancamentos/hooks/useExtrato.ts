import { useEffect, useState } from 'react'
import { listarLancamentos } from '../services/lancamentosService'
import type { Extrato, FiltrosExtrato } from '../types'

// Busca o extrato sempre que o período ou os filtros mudam.
// Chame recarregar() depois de registrar, alterar ou excluir um lançamento.
// Com `ativo` falso (datas incompletas ou invertidas) não busca nada e mantém a tela como está.
export function useExtrato(filtros: FiltrosExtrato, ativo = true) {
  const [extrato, setExtrato] = useState<Extrato | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState('')
  const [recarga, setRecarga] = useState(0)

  const { inicio, fim, tipo, categoria_id } = filtros

  useEffect(() => {
    if (!ativo) return
    let cancelado = false // evita atualizar a tela com uma resposta antiga
    listarLancamentos({ inicio, fim, tipo, categoria_id })
      .then((dados) => {
        if (cancelado) return
        setExtrato(dados)
        setErro('')
      })
      .catch(() => {
        if (!cancelado) setErro('Não foi possível carregar o extrato.')
      })
      .finally(() => {
        if (!cancelado) setCarregando(false)
      })
    return () => {
      cancelado = true
    }
  }, [inicio, fim, tipo, categoria_id, recarga, ativo])

  const recarregar = () => setRecarga((n) => n + 1)

  return { extrato, carregando, erro, recarregar }
}
