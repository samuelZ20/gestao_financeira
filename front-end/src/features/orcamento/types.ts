// Como a tela usa o orçamento de cada categoria (GET /orcamentos).
// Os valores já chegam como number: o service converte as strings da API.
export type AlertaOrcamento = 'atencao' | 'ultrapassado'

export interface UsoOrcamento {
  id: number
  categoria_id: number
  categoria_nome: string
  mes: number
  ano: number
  valor_limite: number
  gasto: number // RN07: soma das despesas da categoria no mês
  percentual: number // RN07: gasto ÷ limite, em %
  alerta: AlertaOrcamento | null // RN28: a partir de 90% e acima de 100%
}

// O que o formulário I_FormularioLimite envia (RF019)
export interface LimiteForm {
  categoria_id: number
  mes: number
  ano: number
  valor_limite: number
}
