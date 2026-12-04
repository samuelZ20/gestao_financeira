// I_FormularioLimite (RF019) e IE_LimiteInvalido.
import { useState } from 'react'
import type { Categoria } from '../../categorias/types'
import { lerErroDaApi } from '../../lancamentos/services/erros'
import { definirLimite, removerLimite } from '../services/orcamentoService'
import type { UsoOrcamento } from '../types'

interface Props {
  categoria: Categoria
  uso: UsoOrcamento | null // limite do mês atual, se já existir
  onSalvo: (mensagem: string) => void
  onCancelar: () => void
}

const MAX_VALOR = 9999999999.99 // cabe no Numeric(12, 2) do banco
const MESES = [
  'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
  'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro',
]

export default function FormularioLimite({ categoria, uso, onSalvo, onCancelar }: Props) {
  // Mês corrente por padrão; preenchido se já houver limite (fluxo principal, passo 2)
  const [mes, setMes] = useState(() => uso?.mes ?? new Date().getMonth() + 1)
  const [ano, setAno] = useState(() => String(uso?.ano ?? new Date().getFullYear()))
  const [valor, setValor] = useState(uso ? uso.valor_limite.toFixed(2).replace('.', ',') : '')
  const [erros, setErros] = useState<Record<string, string>>({})
  const [salvando, setSalvando] = useState(false)

  const valorNumero = Number(valor.trim().replace(',', '.'))

  // IE_LimiteInvalido: valor vazio, zero ou negativo não é salvo (RN27)
  function validar(): Record<string, string> {
    const e: Record<string, string> = {}
    if (!valor.trim() || !(valorNumero > 0)) {
      e.valor_limite = 'Informe um limite maior que zero.'
    } else if (!/^\d+([.,]\d{1,2})?$/.test(valor.trim())) {
      e.valor_limite = 'Use no máximo 2 casas decimais (ex.: 800,00).'
    } else if (valorNumero > MAX_VALOR) {
      e.valor_limite = 'O valor é grande demais.'
    }
    if (!/^\d{4}$/.test(ano)) e.ano = 'Informe o ano com 4 dígitos.'
    return e
  }

  async function salvar(ev: React.FormEvent) {
    ev.preventDefault()
    const e = validar()
    setErros(e)
    if (Object.keys(e).length > 0) return

    setSalvando(true)
    try {
      await definirLimite({
        categoria_id: categoria.id,
        mes,
        ano: Number(ano),
        valor_limite: valorNumero,
      })
      onSalvo('Limite definido com sucesso!')
    } catch (erro) {
      const { campo, mensagem } = lerErroDaApi(erro)
      setErros({ [campo ?? 'geral']: mensagem })
    } finally {
      setSalvando(false)
    }
  }

  // Fluxo alternativo 2: remove o limite do mês
  async function remover() {
    if (!uso) return
    setSalvando(true)
    try {
      await removerLimite(uso.id)
      onSalvo('Limite removido.')
    } catch (erro) {
      setErros({ geral: lerErroDaApi(erro).mensagem })
      setSalvando(false)
    }
  }

  return (
    <div className="modal-fundo" role="dialog" aria-modal="true">
      <form className="modal" onSubmit={salvar} noValidate>
        <h2>Limite de {categoria.nome}</h2>

        <div className="orcamento-periodo">
          <label className="campo">
            <span>Mês</span>
            <select value={mes} onChange={(e) => setMes(Number(e.target.value))}>
              {MESES.map((nome, i) => (
                <option key={nome} value={i + 1}>
                  {nome}
                </option>
              ))}
            </select>
          </label>
          <label className="campo">
            <span>Ano</span>
            <input
              inputMode="numeric"
              maxLength={4}
              value={ano}
              onChange={(e) => setAno(e.target.value)}
            />
            {erros.ano && <small className="erro">{erros.ano}</small>}
          </label>
        </div>

        <label className="campo">
          <span>Valor limite (R$)</span>
          <input
            inputMode="decimal"
            placeholder="0,00"
            value={valor}
            onChange={(e) => setValor(e.target.value)}
            autoFocus
          />
          {erros.valor_limite && <small className="erro">{erros.valor_limite}</small>}
        </label>

        {erros.categoria_id && <p className="erro">{erros.categoria_id}</p>}
        {erros.geral && <p className="erro">{erros.geral}</p>}

        <div className="acoes">
          {uso && (
            <button type="button" className="perigo" onClick={remover} disabled={salvando}>
              Remover limite
            </button>
          )}
          <button type="button" className="secundario" onClick={onCancelar}>
            Cancelar
          </button>
          <button type="submit" disabled={salvando}>
            {salvando ? 'Salvando…' : 'Salvar'}
          </button>
        </div>
      </form>
    </div>
  )
}
