// RN28: textos dos alertas de orçamento, mostrados na própria tela (sem e-mail).
import { usoDaCategoria } from './services/orcamentoService'
import type { UsoOrcamento } from './types'

function formatarPercentual(p: number): string {
  return `${p.toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%`
}

// Texto do alerta de uma categoria, ou null quando ainda está abaixo de 90%
export function textoDoAlerta(uso: UsoOrcamento): string | null {
  const usado = formatarPercentual(uso.percentual)
  if (uso.alerta === 'ultrapassado') {
    return `Limite ultrapassado: ${usado} do orçamento de ${uso.categoria_nome} usado.`
  }
  if (uso.alerta === 'atencao') {
    return `Atenção: ${usado} do orçamento de ${uso.categoria_nome} já foi usado.`
  }
  return null
}

// RF020 (fluxo alternativo 1): depois de salvar uma despesa, junta o alerta
// à mensagem de sucesso. Se a consulta falhar, a mensagem original fica.
export async function mensagemComAlerta(
  mensagem: string,
  categoriaId: number,
  data?: string,
): Promise<string> {
  try {
    const uso = await usoDaCategoria(categoriaId, data)
    const alerta = uso && textoDoAlerta(uso)
    return alerta ? `${mensagem} ⚠️ ${alerta}` : mensagem
  } catch {
    return mensagem
  }
}
