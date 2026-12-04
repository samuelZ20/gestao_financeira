import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
// Fontes servidas pelo próprio app (sem Google Fonts): Fraunces nos títulos, Figtree nos textos.
// "full" traz o eixo SOFT da Fraunces, usado para as letras arredondadas dos títulos.
import '@fontsource-variable/fraunces/full.css'
import '@fontsource-variable/figtree'
import './index.css'
import App from './App.tsx'
import { AuthProvider } from './context/AuthProvider'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
)