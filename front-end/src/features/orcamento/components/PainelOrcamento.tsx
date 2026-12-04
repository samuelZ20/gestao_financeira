// RF020: bloco "Orçamento do mês" do Dashboard, com uma barra por categoria.
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { lerErroDaApi } from '../../lancamentos/services/erros'
import { listarOrcamentos } from '../services/orcamentoService'
import type { UsoOrcamento } from '../types'
import BarraOrcamento from './BarraOrcamento'
import '../orcamento.css'

export default function PainelOrcamento() {
  const [usos, setUsos] = useState<UsoOrcamento[]>([])
  const [erro, setErro] = useState<string | null>(null)

  // Sempre o mês atual: o limite é mensal (RF019)
  useEffect(() => {
    let cancelado = false // evita mexer no estado depois que a tela fechou
    listarOrcamentos()
      .then((dados) => {
        if (!cancelado) setUsos(dados)
      })
      .catch((e) => {
        if (!cancelado) setErro(lerErroDaApi(e).mensagem)
      })
    return () => {
      cancelado = true
    }
  }, [])

  return (
    <section className="painel-bloco largo">
      <h2>Orçamento do mês</h2>
      {erro && <p className="aviso aviso-erro">{erro}</p>}
      {!erro && usos.length === 0 && (
        <p className="vazio">Nenhuma categoria com limite neste mês.</p>
      )}
      {usos.length > 0 && (
        <div className="orcamento-lista">
          {usos.map((u) => (
            <div key={u.id} className="orcamento-item">
              <strong>{u.categoria_nome}</strong>
              <BarraOrcamento uso={u} />
            </div>
          ))}
        </div>
      )}
      <p>
        <Link to="/categorias">Definir limites</Link>
      </p>
    </section>
  )
}
