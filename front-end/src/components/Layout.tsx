// Moldura das telas internas: menu no topo + a tela da rota atual (<Outlet />).
// Atalho "+ Novo lançamento" (RF010) disponível em qualquer tela; "Sair" (RF003);
// "Perfil" (avatar, RF005).
import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../context/authContext'
import NovoLancamentoModal from '../features/lancamentos/components/NovoLancamentoModal'
// O modal e os avisos usam o visual definido pelo Extrato
import '../features/lancamentos/lancamentos.css'
import './layout.css'

// Itens do menu, na ordem em que aparecem
const LINKS = [
  { para: '/painel', texto: 'Dashboard' },
  { para: '/extrato', texto: 'Extrato' },
  { para: '/contas', texto: 'Contas a pagar' },
  { para: '/categorias', texto: 'Categorias' },
  { para: '/metas', texto: 'Metas' },
]

export default function Layout() {
  const { sair } = useAuth()
  const [abrirModal, setAbrirModal] = useState(false)
  const [aviso, setAviso] = useState<string | null>(null)

  // Truque para a tela atual buscar os dados de novo depois de um lançamento:
  // o número vai no "key" do <Outlet />. Quando o key muda, o React entende que
  // é outro componente, desmonta a tela e monta de novo, e ela refaz a busca.
  // Assim não é preciso mexer no código das telas (ex.: Extrato.tsx).
  const [versao, setVersao] = useState(0)

  function aoSalvar(mensagem: string) {
    setAbrirModal(false)
    setAviso(mensagem)
    setVersao((v) => v + 1)
  }

  return (
    <>
      <header className="menu">
        <span className="menu-marca">Meu Bolso</span>

        <nav className="menu-links">
          {LINKS.map((l) => (
            // NavLink coloca a classe "active" no link da tela atual
            <NavLink key={l.para} to={l.para} onClick={() => setAviso(null)}>
              {l.texto}
            </NavLink>
          ))}
        </nav>

        <div className="menu-acoes">
          <button type="button" className="menu-novo" onClick={() => setAbrirModal(true)}>
            + Novo lançamento
          </button>
          {/* RF003: Sair descarta o token; a RotaProtegida leva para o login */}
          <button type="button" className="menu-sair" onClick={sair}>
            Sair
          </button>
          {/* Avatar que leva ao I_Perfil (RF005); o texto acessível é "Perfil" */}
          <NavLink
            to="/perfil"
            className="menu-perfil"
            aria-label="Perfil"
            title="Perfil"
            onClick={() => setAviso(null)}
          >
            <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
              <circle cx="12" cy="8" r="4" fill="currentColor" />
              <path d="M4 21a8 8 0 0 1 16 0z" fill="currentColor" />
            </svg>
          </NavLink>
        </div>
      </header>

      {aviso && (
        <p className="aviso aviso-ok menu-aviso" role="status">
          {aviso}
        </p>
      )}

      <Outlet key={versao} />

      {abrirModal && (
        <NovoLancamentoModal
          lancamento={null}
          onSalvo={aoSalvar}
          onCancelar={() => setAbrirModal(false)}
        />
      )}
    </>
  )
}
