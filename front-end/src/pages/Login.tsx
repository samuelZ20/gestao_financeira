// I_Login (RF002): formulário de entrada com e-mail e senha.
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import axios from 'axios'
import { useAuth } from '../context/authContext'
import PainelAcesso from '../features/acesso/components/PainelAcesso'
import '../features/acesso/acesso.css'

export default function Login() {
  const { estaLogado, entrar } = useAuth()
  const navigate = useNavigate()
  // Aviso vindo de outra tela, ex.: "Sua conta foi excluída." (RF005)
  const aviso = (useLocation().state as { aviso?: string } | null)?.aviso

  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  // Quem já está logado não precisa ver o login
  if (estaLogado) {
    return <Navigate to="/extrato" replace />
  }

  async function aoEnviar(evento: FormEvent) {
    evento.preventDefault() // impede o navegador de recarregar a página
    setErro('')
    setEnviando(true)
    try {
      await entrar(email, senha)
      navigate('/extrato')
    } catch (e) {
      // IE_LoginCredenciaisInvalidas: mesma mensagem para e-mail ou senha errados
      if (axios.isAxiosError(e) && e.response?.status === 401) {
        setErro('E-mail ou senha inválidos.')
      } else {
        setErro('Não foi possível falar com o servidor.')
      }
    } finally {
      setEnviando(false)
    }
  }

  return (
    <main className="acesso">
      <PainelAcesso />
      <section className="acesso-cartao">
        <h1>Meu Bolso</h1>
        <p className="acesso-subtitulo">Seu controle financeiro pessoal</p>

        {aviso && (
          <p role="status" className="acesso-aviso">
            {aviso}
          </p>
        )}

        <form className="acesso-form" onSubmit={aoEnviar}>
          <div className="acesso-campo">
            <label>
              E-mail
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </label>
          </div>
          <div className="acesso-campo">
            <label>
              Senha
              <input type="password" value={senha} onChange={(e) => setSenha(e.target.value)} required />
            </label>
          </div>
          {erro && <p role="alert" className="acesso-erro">{erro}</p>}
          <button type="submit" className="acesso-botao" disabled={enviando}>
            {enviando ? 'Entrando...' : 'Entrar no Meu Bolso'}
          </button>
        </form>

        <p className="acesso-rodape">
          Não tem conta? <Link to="/cadastro">Criar conta</Link>
        </p>
      </section>
    </main>
  )
}