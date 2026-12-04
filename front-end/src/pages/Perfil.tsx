// I_Perfil (RF005): por enquanto, só a exclusão da conta e dos dados.
import { startTransition, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/authContext'
import ConfirmacaoExclusaoConta from '../features/acesso/components/ConfirmacaoExclusaoConta'
// Reaproveita o visual do Extrato (página, botões, modal)
import '../features/lancamentos/lancamentos.css'
import '../components/layout.css'

export default function Perfil() {
  const { sair } = useAuth()
  const navigate = useNavigate()
  const [abrirModal, setAbrirModal] = useState(false)

  function aoExcluir() {
    // A conta já não existe: o token guardado não vale mais nada.
    // navigate e sair() vão juntos, na mesma "transição" do React, para a tela
    // mudar uma vez só, direto para o login com o aviso. Se o sair() fosse
    // aplicado antes, a RotaProtegida veria "deslogado" ainda no /perfil e
    // faria o seu próprio redirecionamento para /login, sem o aviso.
    startTransition(() => {
      navigate('/login', { replace: true, state: { aviso: 'Sua conta foi excluída.' } })
      sair()
    })
  }

  return (
    <main className="extrato">
      <header className="extrato-topo">
        <div className="titulo-tela">
          <p className="sobretitulo">Sua conta</p>
          <h1>Perfil</h1>
        </div>
      </header>

      <section className="perfil-cartao">
        <h2>Excluir conta</h2>
        <p>Apaga a sua conta e todos os seus dados do Meu Bolso, de forma definitiva.</p>
        <button type="button" className="perigo" onClick={() => setAbrirModal(true)}>
          Excluir minha conta
        </button>
      </section>

      {abrirModal && (
        <ConfirmacaoExclusaoConta onExcluida={aoExcluir} onCancelar={() => setAbrirModal(false)} />
      )}
    </main>
  )
}
