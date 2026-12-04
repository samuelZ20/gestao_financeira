// Filtro de período (atalhos + intervalo "De"/"Até"), usado no Dashboard e no Extrato.
import { ATALHOS, atalhoAtivo } from '../periodo'
import type { Periodo } from '../periodo'
import '../painel.css'

interface Props {
  periodo: Periodo
  onChange: (novo: Periodo) => void
}

export default function FiltroPeriodo({ periodo, onChange }: Props) {
  const { inicio, fim } = periodo
  const incompleto = !inicio || !fim
  const invertido = !incompleto && inicio > fim
  const ativo = atalhoAtivo(periodo)

  return (
    <>
      <section className="painel-filtro" aria-label="Período">
        <div className="atalhos">
          {ATALHOS.map((a) => (
            <button
              key={a.id}
              type="button"
              title={a.dica}
              className={ativo === a.id ? 'ativo' : 'secundario'}
              onClick={() => onChange(a.periodo())}
            >
              {a.texto}
            </button>
          ))}
        </div>
        <div className="intervalo">
          <label>
            De
            <input
              type="date"
              value={inicio}
              max={fim || undefined}
              onChange={(e) => onChange({ ...periodo, inicio: e.target.value })}
            />
          </label>
          <label>
            Até
            <input
              type="date"
              value={fim}
              min={inicio || undefined}
              onChange={(e) => onChange({ ...periodo, fim: e.target.value })}
            />
          </label>
        </div>
      </section>
      {invertido && (
        <p className="aviso aviso-erro">A data inicial não pode ser maior que a data final.</p>
      )}
      {incompleto && <p className="aviso aviso-erro">Escolha a data inicial e a data final.</p>}
    </>
  )
}
