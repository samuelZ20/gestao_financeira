import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import RotaProtegida from './components/RotaProtegida'
import Cadastro from './pages/Cadastro'
import Categorias from './pages/Categorias'
import EmConstrucao from './pages/EmConstrucao'
import Extrato from './pages/Extrato'
import Login from './pages/Login'
import Metas from './pages/Metas'
import Perfil from './pages/Perfil'
import Dashboard from './pages/Dashboard'

export default function App() {
  return (
    <Routes>
      {/* Telas de acesso: ficam fora do menu */}
      <Route path="/login" element={<Login />} />
      <Route path="/cadastro" element={<Cadastro />} />

      {/* Telas internas: a rota-pai protege (RN17) e desenha o menu (Layout);
          a tela de cada rota-filha aparece no lugar do <Outlet /> */}
      <Route
        element={
          <RotaProtegida>
            <Layout />
          </RotaProtegida>
        }
      >
        <Route path="/painel" element={<Dashboard />} />
        <Route path="/extrato" element={<Extrato />} />
        <Route path="/contas" element={<EmConstrucao titulo="Contas a pagar" />} />
        <Route path="/categorias" element={<Categorias />} />
        <Route path="/metas" element={<Metas />} />
        <Route path="/perfil" element={<Perfil />} />
      </Route>

      <Route path="*" element={<Navigate to="/extrato" replace />} />
    </Routes>
  )
}
