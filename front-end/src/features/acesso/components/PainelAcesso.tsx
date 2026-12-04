// Só visual: painel marrom à esquerda do Login e do Cadastro (docs/prototipo/login.jpg).
// Os círculos decorativos são desenhados no CSS (acesso.css).
export default function PainelAcesso() {
  return (
    <aside className="acesso-painel">
      <span className="acesso-marca">Meu Bolso</span>
      <p className="acesso-frase">O mês inteiro em um número só.</p>
    </aside>
  )
}
