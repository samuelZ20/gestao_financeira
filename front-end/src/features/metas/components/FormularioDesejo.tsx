// I_FormularioDesejo (RF021 e RF023) e IE_DesejoCampoInvalido (RN29).
import { useState } from 'react'
import { lerErroDaApi } from '../../lancamentos/services/erros'
import { alterarDesejo, cadastrarDesejo } from '../services/metasService'
import type { Desejo } from '../types'

interface Props {
  desejo: Desejo | null // null = novo; preenchido = edição
  onSalvo: (mensagem: string) => void
  onCancelar: () => void
}

const MAX_DESCRICAO = 200
const MAX_VALOR = 9999999999.99 // cabe no Numeric(12, 2) do banco

// No formulário o valor é texto (o que a pessoa digita, ex.: "3500,50")
interface Campos {
  nome: string
  descricao: string
  valor: string
}

function camposIniciais(d: Desejo | null): Campos {
  if (!d) return { nome: '', descricao: '', valor: '' }
  return {
    nome: d.nome,
    descricao: d.descricao ?? '',
    valor: d.valor.toFixed(2).replace('.', ','),
  }
}

export default function FormularioDesejo({ desejo, onSalvo, onCancelar }: Props) {
  const [form, setForm] = useState<Campos>(() => camposIniciais(desejo))
  // Erros por campo: { nome: '...', descricao: '...', valor: '...', geral: '...' }
  const [erros, setErros] = useState<Record<string, string>>({})
  const [salvando, setSalvando] = useState(false)

  const valorNumero = Number(form.valor.trim().replace(',', '.'))

  // Conferência rápida no navegador, antes de chamar a API (RN29)
  function validar(): Record<string, string> {
    const e: Record<string, string> = {}
    if (!form.nome.trim()) e.nome = 'Informe o nome do desejo.'
    if (form.descricao.trim().length > MAX_DESCRICAO) {
      e.descricao = `A descrição pode ter no máximo ${MAX_DESCRICAO} caracteres.`
    }
    if (!form.valor.trim() || !(valorNumero > 0)) {
      e.valor = 'O valor deve ser maior que zero.'
    } else if (!/^\d+([.,]\d{1,2})?$/.test(form.valor.trim())) {
      e.valor = 'Use no máximo 2 casas decimais (ex.: 1500,90).'
    } else if (valorNumero > MAX_VALOR) {
      e.valor = 'O valor é grande demais.'
    }
    return e
  }

  async function salvar(ev: React.FormEvent) {
    ev.preventDefault()
    const e = validar()
    setErros(e)
    if (Object.keys(e).length > 0) return

    const dados = {
      nome: form.nome.trim(),
      descricao: form.descricao.trim() || null, // em branco vai como null
      valor: valorNumero,
    }
    setSalvando(true)
    try {
      if (desejo) {
        await alterarDesejo(desejo.id, dados)
        onSalvo('Desejo alterado.')
      } else {
        await cadastrarDesejo(dados)
        onSalvo('Desejo cadastrado.')
      }
    } catch (erro) {
      // 422 da API aponta o campo (nome, descricao, valor); 404 não tem campo -> "geral"
      const { campo, mensagem } = lerErroDaApi(erro)
      setErros({ [campo ?? 'geral']: mensagem })
    } finally {
      setSalvando(false)
    }
  }

  return (
    <div className="modal-fundo" role="dialog" aria-modal="true">
      <form className="modal" onSubmit={salvar} noValidate>
        <h2>{desejo ? 'Alterar desejo' : 'Novo desejo'}</h2>

        <label className="campo">
          <span>Nome</span>
          <input
            maxLength={100}
            value={form.nome}
            onChange={(e) => setForm({ ...form, nome: e.target.value })}
            autoFocus
          />
          {erros.nome && <small className="erro">{erros.nome}</small>}
        </label>

        <label className="campo">
          <span>Descrição (opcional)</span>
          <textarea
            rows={3}
            value={form.descricao}
            onChange={(e) => setForm({ ...form, descricao: e.target.value })}
          />
          <small className="contador">
            {form.descricao.trim().length}/{MAX_DESCRICAO}
          </small>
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

        {erros.geral && <p className="erro">{erros.geral}</p>}

        <div className="acoes">
          <button type="button" className="secundario" onClick={onCancelar}>
            Cancelar
          </button>
          <button type="submit" disabled={salvando}>
            {salvando ? 'Salvando…' : 'Salvar desejo'}
          </button>
        </div>
      </form>
    </div>
  )
}
