// I_ConfirmacaoExclusao do RF005: pede a senha (RN20) antes de excluir a conta e todos os dados.
import { useState } from 'react'
import { lerErroDaApi } from '../../lancamentos/services/erros'
import { excluirConta } from '../services/acessoService'
// Visual do modal (fundo, botões, campo, erro) definido pelo Extrato
import '../../lancamentos/lancamentos.css'

interface Props {
  onExcluida: () => void
  onCancelar: () => void
}

export default function ConfirmacaoExclusaoConta({ onExcluida, onCancelar }: Props) {
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  async function excluir(ev: React.FormEvent) {
    ev.preventDefault()

    // Conferência rápida no navegador, antes de chamar a API
    if (!senha) {
      setErro('Informe a sua senha.')
      return
    }

    setErro('')
    setEnviando(true)
    try {
      await excluirConta(senha)
      onExcluida()
    } catch (e) {
      // 403 {detail: "Senha incorreta.", campo: "senha"} ou falha de conexão
      setErro(lerErroDaApi(e).mensagem)
      setEnviando(false)
    }
  }

  return (
    <div className="modal-fundo" role="dialog" aria-modal="true">
      <form className="modal" onSubmit={excluir} noValidate>
        <h2>Excluir conta</h2>
        <p>
          Todos os seus lançamentos, categorias, contas e metas serão apagados. Isso não pode ser
          desfeito.
        </p>

        <label className="campo">
          <span>Senha</span>
          <input
            type="password"
            value={senha}
            onChange={(e) => setSenha(e.target.value)}
            autoComplete="current-password"
            autoFocus
          />
          {erro && <small className="erro">{erro}</small>}
        </label>

        <div className="acoes">
          <button type="button" className="secundario" onClick={onCancelar}>
            Cancelar
          </button>
          <button type="submit" className="perigo" disabled={enviando}>
            {enviando ? 'Excluindo...' : 'Excluir conta'}
          </button>
        </div>
      </form>
    </div>
  )
}
