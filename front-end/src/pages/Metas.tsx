// I_Metas (RF021 a RF024): os desejos do usuário em cartões, com a situação (RF022, RN08).
import { useEffect, useState } from 'react'
import ConfirmacaoExclusao from '../features/lancamentos/components/ConfirmacaoExclusao'
import { lerErroDaApi } from '../features/lancamentos/services/erros'
import FormularioDesejo from '../features/metas/components/FormularioDesejo'
import { excluirDesejo, listarDesejos } from '../features/metas/services/metasService'
import type { Desejo, DesejoComSituacao } from '../features/metas/types'
import { formatCurrency } from '../shared/utils/formatters'
// Reaproveita o visual do Extrato (botões, modal, avisos) e acrescenta os cartões
import '../features/lancamentos/lancamentos.css'
import '../features/metas/metas.css'

export default function Metas() {
  const [desejos, setDesejos] = useState<DesejoComSituacao[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)

  const [editando, setEditando] = useState<Desejo | null>(null)
  const [abrirFormulario, setAbrirFormulario] = useState(false)
  const [excluindo, setExcluindo] = useState<Desejo | null>(null)
  const [aviso, setAviso] = useState<{ texto: string; erro: boolean } | null>(null)

  const [recarga, setRecarga] = useState(0) // aumentar o número = buscar de novo

  // RF022: busca ao abrir a tela e a cada recarregar(). A situação (pode comprar,
  // quanto falta, progresso) vem pronta do back; por isso, depois de cadastrar,
  // alterar ou excluir, a lista é buscada de novo.
  // Mesmo padrão de Categorias: o estado só muda quando a resposta chega.
  useEffect(() => {
    let cancelado = false // evita mexer no estado depois que a tela fechou
    listarDesejos()
      .then((dados) => {
        if (cancelado) return
        setDesejos(dados)
        setErro(null)
      })
      .catch((e) => {
        if (!cancelado) setErro(lerErroDaApi(e).mensagem)
      })
      .finally(() => {
        if (!cancelado) setCarregando(false)
      })
    return () => {
      cancelado = true
    }
  }, [recarga])

  const recarregar = () => setRecarga((n) => n + 1)

  function abrirNovo() {
    setEditando(null)
    setAbrirFormulario(true)
  }

  function abrirEdicao(d: Desejo) {
    setEditando(d)
    setAbrirFormulario(true)
  }

  function aoSalvar(mensagem: string) {
    setAbrirFormulario(false)
    setEditando(null)
    setAviso({ texto: mensagem, erro: false })
    recarregar()
  }

  // RF024. Se o desejo não existir mais, a API responde 404 e a mensagem
  // dela aparece no aviso vermelho.
  async function confirmarExclusao() {
    if (!excluindo) return
    try {
      await excluirDesejo(excluindo.id)
      setAviso({ texto: 'Desejo excluído.', erro: false })
      recarregar()
    } catch (e) {
      setAviso({ texto: lerErroDaApi(e).mensagem, erro: true })
    } finally {
      setExcluindo(null)
    }
  }

  return (
    <main className="extrato">
      <header className="extrato-topo">
        <div className="titulo-tela">
          <p className="sobretitulo">Guardar com propósito</p>
          <h1>Metas</h1>
        </div>
        <button type="button" onClick={abrirNovo}>
          + Novo desejo
        </button>
      </header>

      {aviso && (
        <p className={aviso.erro ? 'aviso aviso-erro' : 'aviso aviso-ok'} role="status">
          {aviso.texto}
        </p>
      )}

      {erro && <p className="aviso aviso-erro">{erro}</p>}
      {carregando && desejos.length === 0 && <p>Carregando…</p>}

      {!carregando && !erro && desejos.length === 0 && (
        <p className="vazio">Você ainda não tem desejos cadastrados.</p>
      )}

      {desejos.length > 0 && (
        <section className="grade-desejos">
          {desejos.map((d) => (
            <article key={d.id} className="cartao-desejo">
              <h2>{d.nome}</h2>
              {d.descricao ? (
                <p className="descricao">{d.descricao}</p>
              ) : (
                <p className="descricao sem-descricao">Sem descrição</p>
              )}
              <p className="valor">{formatCurrency(d.valor)}</p>

              {/* RF022 / RN08: situação calculada no back com o saldo atual */}
              {d.pode_comprar ? (
                <span className="selo-pode-comprar">Pode comprar</span>
              ) : (
                <div className="situacao">
                  <p className="falta">Faltam {formatCurrency(d.falta)}</p>
                  <div
                    className="barra-progresso"
                    role="progressbar"
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-valuenow={d.progresso}
                    aria-label={`Progresso de ${d.nome}`}
                  >
                    <div className="barra-preenchida" style={{ width: `${d.progresso}%` }} />
                  </div>
                  <small className="percentual">{d.progresso}%</small>
                </div>
              )}

              <div className="acoes-linha">
                <button type="button" className="secundario" onClick={() => abrirEdicao(d)}>
                  Editar
                </button>
                <button type="button" className="perigo" onClick={() => setExcluindo(d)}>
                  Excluir
                </button>
              </div>
            </article>
          ))}
        </section>
      )}

      {abrirFormulario && (
        <FormularioDesejo
          desejo={editando}
          onSalvo={aoSalvar}
          onCancelar={() => setAbrirFormulario(false)}
        />
      )}

      {excluindo && (
        <ConfirmacaoExclusao
          aviso={`Excluir o desejo ${excluindo.nome}?`}
          onConfirmar={confirmarExclusao}
          onCancelar={() => setExcluindo(null)}
        />
      )}
    </main>
  )
}
