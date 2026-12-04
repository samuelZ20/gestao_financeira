// I_ContasAPagar (RF014 a RF018): lista das contas com status e destaques.
import { useEffect, useState } from 'react'
import { listarCategorias } from '../features/categorias/services/categoriasService'
import FormularioConta from '../features/contas/components/FormularioConta'
import {
  desfazerPagamento,
  excluirConta,
  listarContas,
  pagarConta,
} from '../features/contas/services/contasService'
import { avisoProximaRecorrente, type Conta } from '../features/contas/types'
import ConfirmacaoExclusao from '../features/lancamentos/components/ConfirmacaoExclusao'
import { lerErroDaApi } from '../features/lancamentos/services/erros'
import { mensagemComAlerta } from '../features/orcamento/alertas'
import { formatCurrency, formatDate } from '../shared/utils/formatters'
// Reaproveita o visual do Extrato (tabela, botões, modal, avisos)
import '../features/lancamentos/lancamentos.css'
import '../features/contas/contas.css'

// Texto e classe do selo de status de cada conta (RF015)
function selo(c: Conta): { texto: string; classe: string } {
  if (c.status === 'paga') return { texto: 'Paga', classe: 'status-paga' }
  if (c.status === 'atrasada') return { texto: 'Atrasada', classe: 'status-atrasada' }
  if (c.vence_em_breve) return { texto: 'Vence em breve', classe: 'status-em-breve' }
  return { texto: 'Pendente', classe: 'status-pendente' }
}

// RF015: destaca a linha das atrasadas e das que vencem em até 7 dias
function classeDaLinha(c: Conta): string {
  if (c.status === 'atrasada') return 'linha-atrasada'
  if (c.vence_em_breve) return 'linha-em-breve'
  return ''
}

export default function ContasAPagar() {
  const [contas, setContas] = useState<Conta[]>([])
  const [nomesCategorias, setNomesCategorias] = useState<Record<number, string>>({})
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)

  const [editando, setEditando] = useState<Conta | null>(null)
  const [abrirFormulario, setAbrirFormulario] = useState(false)
  const [excluindo, setExcluindo] = useState<Conta | null>(null)
  const [aviso, setAviso] = useState<{ texto: string; erro: boolean } | null>(null)

  const [recarga, setRecarga] = useState(0) // aumentar o número = buscar de novo

  // RF015: busca as contas (e os nomes das categorias) ao abrir e a cada recarregar()
  useEffect(() => {
    let cancelado = false // evita mexer no estado depois que a tela fechou
    Promise.all([listarContas(), listarCategorias('despesa')])
      .then(([dados, categorias]) => {
        if (cancelado) return
        setContas(dados)
        setNomesCategorias(Object.fromEntries(categorias.map((c) => [c.id, c.nome])))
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

  const atrasadas = contas.filter((c) => c.status === 'atrasada').length
  const emBreve = contas.filter((c) => c.vence_em_breve).length

  function abrirNova() {
    setEditando(null)
    setAbrirFormulario(true)
  }

  function abrirEdicao(c: Conta) {
    setEditando(c)
    setAbrirFormulario(true)
  }

  function aoSalvar(mensagem: string) {
    setAbrirFormulario(false)
    setEditando(null)
    setAviso({ texto: mensagem, erro: false })
    recarregar()
  }

  // RF018: paga a conta. IS_ContaPaga avisa que a despesa foi para o extrato.
  async function pagar(c: Conta) {
    try {
      await pagarConta(c.id)
      // RF020 (fluxo alternativo 1): avisa se a categoria chegou a 90% do limite
      const texto = await mensagemComAlerta(
        `Conta "${c.descricao}" paga. A despesa foi registrada no extrato.`,
        c.categoria_id,
      )
      // RN30: a recorrente paga já gera a do mês seguinte
      const extra = c.recorrente ? avisoProximaRecorrente(c.vencimento) : ''
      setAviso({ texto: texto + extra, erro: false })
      recarregar()
    } catch (e) {
      setAviso({ texto: lerErroDaApi(e).mensagem, erro: true })
    }
  }

  // RF018: desfaz o pagamento e apaga a despesa gerada
  async function desfazer(c: Conta) {
    try {
      await desfazerPagamento(c.id)
      setAviso({ texto: `Pagamento de "${c.descricao}" desfeito.`, erro: false })
      recarregar()
    } catch (e) {
      setAviso({ texto: lerErroDaApi(e).mensagem, erro: true })
    }
  }

  // RF017: só exclui depois da confirmação
  async function confirmarExclusao() {
    if (!excluindo) return
    try {
      await excluirConta(excluindo.id)
      setAviso({ texto: 'Conta excluída.', erro: false })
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
          <p className="sobretitulo">Compromissos do mês</p>
          <h1>Contas a pagar</h1>
        </div>
        <button type="button" onClick={abrirNova}>
          + Nova conta
        </button>
      </header>

      {aviso && (
        <p className={aviso.erro ? 'aviso aviso-erro' : 'aviso aviso-ok'} role="status">
          {aviso.texto}
        </p>
      )}

      {erro && <p className="aviso aviso-erro">{erro}</p>}
      {carregando && contas.length === 0 && <p>Carregando…</p>}

      {!carregando && !erro && contas.length === 0 && (
        <p className="vazio">Você ainda não tem contas a pagar.</p>
      )}

      {contas.length > 0 && (
        <>
          <p className="resumo-contas">
            <span>
              Atrasadas: <strong className="negativo">{atrasadas}</strong>
            </span>
            <span>
              Vencem em até 7 dias: <strong>{emBreve}</strong>
            </span>
          </p>

          {/* A tabela continua (acessível e usada nos testes); o CSS mostra cada linha como cartão */}
          <table className="tabela tabela-cartoes contas-cartoes">
            <thead>
              <tr>
                <th>Vencimento</th>
                <th>Descrição</th>
                <th>Categoria</th>
                <th className="direita">Valor</th>
                <th>Status</th>
                <th>Ações</th>
              </tr>
            </thead>
            <tbody>
              {contas.map((c) => {
                const { texto, classe } = selo(c)
                return (
                  <tr key={c.id} className={classeDaLinha(c)}>
                    <td>{formatDate(c.vencimento)}</td>
                    <td>{c.descricao}</td>
                    <td>{nomesCategorias[c.categoria_id] ?? '—'}</td>
                    <td className="direita">
                      {formatCurrency(c.valor)}
                      {/* RN30: conta que se repete todo mês */}
                      {c.recorrente && (
                        <small className="recorrente">
                          todo dia {Number(c.vencimento.slice(8, 10))}
                        </small>
                      )}
                    </td>
                    <td>
                      <span className={`status ${classe}`}>{texto}</span>
                    </td>
                    <td className="acoes-linha">
                      {c.status === 'paga' ? (
                        <button type="button" className="secundario" onClick={() => desfazer(c)}>
                          Desfazer pagamento
                        </button>
                      ) : (
                        <button type="button" onClick={() => pagar(c)}>
                          Marcar como paga
                        </button>
                      )}
                      <button type="button" className="secundario" onClick={() => abrirEdicao(c)}>
                        Editar
                      </button>
                      <button type="button" className="perigo" onClick={() => setExcluindo(c)}>
                        Excluir
                      </button>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </>
      )}

      {abrirFormulario && (
        <FormularioConta
          conta={editando}
          onSalvo={aoSalvar}
          onCancelar={() => setAbrirFormulario(false)}
        />
      )}

      {excluindo && (
        <ConfirmacaoExclusao
          aviso={
            excluindo.status === 'paga'
              ? `Excluir a conta ${excluindo.descricao}? A despesa dela no extrato também será excluída.`
              : `Excluir a conta ${excluindo.descricao}?`
          }
          onConfirmar={confirmarExclusao}
          onCancelar={() => setExcluindo(null)}
        />
      )}
    </main>
  )
}
