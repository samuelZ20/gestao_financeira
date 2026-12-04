// RF020: barra de progresso do uso do orçamento de uma categoria.
import { formatCurrency } from '../../../shared/utils/formatters'
import { textoDoAlerta } from '../alertas'
import type { UsoOrcamento } from '../types'

export default function BarraOrcamento({ uso }: { uso: UsoOrcamento }) {
  const largura = Math.min(uso.percentual, 100) // a barra não passa do fim
  const classe = uso.alerta ? `barra-${uso.alerta}` : 'barra-ok'
  const alerta = textoDoAlerta(uso)

  return (
    <div className="orcamento-uso">
      <div
        className="orcamento-barra"
        role="progressbar"
        aria-valuenow={uso.percentual}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`Orçamento de ${uso.categoria_nome}`}
      >
        <span className={classe} style={{ width: `${largura}%` }} />
      </div>
      <small>
        {formatCurrency(uso.gasto)} de {formatCurrency(uso.valor_limite)} (
        {uso.percentual.toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%)
      </small>
      {alerta && <small className={`orcamento-alerta alerta-${uso.alerta}`}>{alerta}</small>}
    </div>
  )
}
