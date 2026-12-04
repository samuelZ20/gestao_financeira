// Períodos do filtro do Dashboard. Datas sempre como "AAAA-MM-DD" (sem fuso horário).

export interface Periodo {
  inicio: string
  fim: string
}

export interface Atalho {
  id: 'semana' | 'mes' | 'ano' | 'este-mes'
  texto: string
  dica: string
  periodo: () => Periodo
}

function paraISO(d: Date): string {
  const mes = String(d.getMonth() + 1).padStart(2, '0')
  const dia = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${mes}-${dia}`
}

// Os últimos `dias` dias, contando hoje.
function ultimosDias(dias: number): Periodo {
  const hoje = new Date()
  const inicio = new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate() - (dias - 1))
  return { inicio: paraISO(inicio), fim: paraISO(hoje) }
}

export function mesAtual(): Periodo {
  const hoje = new Date()
  const primeiro = new Date(hoje.getFullYear(), hoje.getMonth(), 1)
  const ultimo = new Date(hoje.getFullYear(), hoje.getMonth() + 1, 0)
  return { inicio: paraISO(primeiro), fim: paraISO(ultimo) }
}

export const ATALHOS: Atalho[] = [
  { id: 'semana', texto: 'Última semana', dica: 'Últimos 7 dias', periodo: () => ultimosDias(7) },
  { id: 'mes', texto: 'Último mês', dica: 'Últimos 30 dias', periodo: () => ultimosDias(30) },
  { id: 'ano', texto: 'Último ano', dica: 'Últimos 365 dias', periodo: () => ultimosDias(365) },
  { id: 'este-mes', texto: 'Este mês', dica: 'Do dia 1 ao último dia do mês', periodo: mesAtual },
]

// Qual atalho corresponde ao período escolhido (para destacar o botão certo).
export function atalhoAtivo(p: Periodo): Atalho['id'] | null {
  const achado = ATALHOS.find((a) => {
    const alvo = a.periodo()
    return alvo.inicio === p.inicio && alvo.fim === p.fim
  })
  return achado ? achado.id : null
}
// Datas faltando ou invertidas: a tela não deve buscar nada (o filtro mostra o aviso).
export function periodoValido({ inicio, fim }: Periodo): boolean {
  return Boolean(inicio && fim) && inicio <= fim
}
