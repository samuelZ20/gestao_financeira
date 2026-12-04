// I_FormularioConta (RF014 e RF016) e IE_ContaCampoInvalido.
import { useEffect, useState } from 'react'
import { listarCategorias } from '../../categorias/services/categoriasService'
import type { Categoria } from '../../categorias/types'
import { lerErroDaApi } from '../../lancamentos/services/erros'
import { mensagemComAlerta } from '../../orcamento/alertas'
import { alterarConta, cadastrarConta } from '../services/contasService'
import { avisoProximaRecorrente, type Conta } from '../types'

interface Props {
  conta: Conta | null // null = nova; preenchida = edição
  onSalvo: (mensagem: string) => void
  onCancelar: () => void
}

const MAX_DESCRICAO = 150
const MAX_VALOR = 9999999999.99 // cabe no Numeric(12, 2) do banco

// No formulário o valor é texto (o que a pessoa digita, ex.: "150,75")
interface Campos {
  descricao: string
  valor: string
  vencimento: string
  categoria_id: string
  ja_foi_paga: boolean
  recorrente: boolean
}

function camposIniciais(c: Conta | null): Campos {
  if (!c) {
    return {
      descricao: '',
      valor: '',
      vencimento: '',
      categoria_id: '',
      ja_foi_paga: false,
      recorrente: false,
    }
  }
  return {
    descricao: c.descricao,
    valor: c.valor.toFixed(2).replace('.', ','),
    vencimento: c.vencimento,
    categoria_id: String(c.categoria_id),
    ja_foi_paga: false,
    recorrente: c.recorrente,
  }
}

export default function FormularioConta({ conta, onSalvo, onCancelar }: Props) {
  const [form, setForm] = useState<Campos>(() => camposIniciais(conta))
  // Erros por campo: { descricao: '...', valor: '...', geral: '...' }
  const [erros, setErros] = useState<Record<string, string>>({})
  const [salvando, setSalvando] = useState(false)
  const [categorias, setCategorias] = useState<Categoria[]>([])

  // RN25: a conta só aceita categoria de despesa
  useEffect(() => {
    listarCategorias('despesa')
      .then(setCategorias)
      .catch((e) => setErros({ geral: lerErroDaApi(e).mensagem }))
  }, [])

  const valorNumero = Number(form.valor.trim().replace(',', '.'))

  // Conferência rápida no navegador, antes de chamar a API
  function validar(): Record<string, string> {
    const e: Record<string, string> = {}
    if (!form.descricao.trim()) e.descricao = 'Informe a descrição da conta.'
    if (!form.valor.trim() || !(valorNumero > 0)) {
      e.valor = 'O valor deve ser maior que zero.'
    } else if (!/^\d+([.,]\d{1,2})?$/.test(form.valor.trim())) {
      e.valor = 'Use no máximo 2 casas decimais (ex.: 150,75).'
    } else if (valorNumero > MAX_VALOR) {
      e.valor = 'O valor é grande demais.'
    }
    if (!form.vencimento) e.vencimento = 'Informe a data de vencimento.'
    if (!form.categoria_id) e.categoria_id = 'Escolha uma categoria.'
    return e
  }

  async function salvar(ev: React.FormEvent) {
    ev.preventDefault()
    const e = validar()
    setErros(e)
    if (Object.keys(e).length > 0) return

    const dados = {
      descricao: form.descricao.trim(),
      valor: valorNumero,
      vencimento: form.vencimento,
      categoria_id: Number(form.categoria_id),
      recorrente: form.recorrente,
    }
    setSalvando(true)
    try {
      if (conta) {
        await alterarConta(conta.id, dados)
        onSalvo('Conta alterada.')
      } else {
        await cadastrarConta({ ...dados, ja_foi_paga: form.ja_foi_paga })
        if (form.ja_foi_paga) {
          // IS_ContaPaga + alerta do orçamento, se a categoria chegou a 90% (RF020)
          const texto = await mensagemComAlerta(
            'Conta cadastrada como paga. A despesa foi registrada no extrato.',
            dados.categoria_id,
          )
          // RN30: a recorrente paga já gera a do mês seguinte
          onSalvo(form.recorrente ? texto + avisoProximaRecorrente(dados.vencimento) : texto)
        } else {
          onSalvo('Conta cadastrada.')
        }
      }
    } catch (erro) {
      // 422 da API aponta o campo (descricao, valor, categoria_id); sem campo -> "geral"
      const { campo, mensagem } = lerErroDaApi(erro)
      setErros({ [campo ?? 'geral']: mensagem })
    } finally {
      setSalvando(false)
    }
  }

  return (
    <div className="modal-fundo" role="dialog" aria-modal="true">
      <form className="modal" onSubmit={salvar} noValidate>
        <h2>{conta ? 'Alterar conta' : 'Nova conta a pagar'}</h2>

        {conta?.status === 'paga' && (
          <p className="aviso aviso-ok">
            Esta conta já foi paga: a despesa no extrato será atualizada junto.
          </p>
        )}

        <label className="campo">
          <span>Descrição</span>
          <input
            maxLength={MAX_DESCRICAO}
            value={form.descricao}
            onChange={(e) => setForm({ ...form, descricao: e.target.value })}
            autoFocus
          />
          {erros.descricao && <small className="erro">{erros.descricao}</small>}
        </label>

        <label className="campo">
          <span>Valor (R$)</span>
          <input
            inputMode="decimal"
            placeholder="0,00"
            value={form.valor}
            onChange={(e) => setForm({ ...form, valor: e.target.value })}
          />
          {erros.valor && <small className="erro">{erros.valor}</small>}
        </label>

        <label className="campo">
          <span>Vencimento</span>
          <input
            type="date"
            value={form.vencimento}
            onChange={(e) => setForm({ ...form, vencimento: e.target.value })}
          />
          {erros.vencimento && <small className="erro">{erros.vencimento}</small>}
        </label>

        <label className="campo">
          <span>Categoria de despesa</span>
          <select
            value={form.categoria_id}
            onChange={(e) => setForm({ ...form, categoria_id: e.target.value })}
          >
            <option value="">Selecione…</option>
            {categorias.map((c) => (
              <option key={c.id} value={c.id}>
                {c.nome}
              </option>
            ))}
          </select>
          {erros.categoria_id && <small className="erro">{erros.categoria_id}</small>}
        </label>

        {/* RF014: a opção "já foi paga" só existe no cadastro */}
        {!conta && (
          <label className="campo-marcar">
            <input
              type="checkbox"
              checked={form.ja_foi_paga}
              onChange={(e) => setForm({ ...form, ja_foi_paga: e.target.checked })}
            />
            <span>Esta conta já foi paga</span>
          </label>
        )}

        {/* RN30: a conta "reinicia" todo mês depois de paga */}
        <label className="campo-marcar">
          <input
            type="checkbox"
            checked={form.recorrente}
            onChange={(e) => setForm({ ...form, recorrente: e.target.checked })}
          />
          <span>Repetir todo mês</span>
        </label>

        {erros.geral && <p className="erro">{erros.geral}</p>}

        <div className="acoes">
          <button type="button" className="secundario" onClick={onCancelar}>
            Cancelar
          </button>
          <button type="submit" disabled={salvando}>
            {salvando ? 'Salvando…' : 'Salvar conta'}
          </button>
        </div>
      </form>
    </div>
  )
}
