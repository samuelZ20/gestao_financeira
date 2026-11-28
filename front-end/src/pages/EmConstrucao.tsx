// Tela provisória para Dashboard, Contas a pagar e Metas,
// até cada pessoa do grupo ligar a sua tela de verdade no App.tsx.
import '../components/layout.css'

export default function EmConstrucao({ titulo }: { titulo: string }) {
  return (
    <main className="em-construcao">
      <h1>{titulo}</h1>
      <p>Esta tela será entregue na Sprint 3.</p>
    </main>
  )
}
