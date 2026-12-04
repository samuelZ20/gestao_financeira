import { api } from '../../../api/api'

type TokenResposta = {
  access_token: string
  token_type: string
}

// RF002: manda e-mail e senha e recebe o token
export async function entrar(email: string, senha: string): Promise<string> {
  const { data } = await api.post<TokenResposta>('/acesso/login', { email, senha })
  return data.access_token
}

export type CadastroForm = {
  nome: string
  email: string
  senha: string
  aceita_politica: boolean
}

// RF001: cria a conta (a API devolve 201 com id, nome e e-mail)
export async function cadastrar(form: CadastroForm): Promise<void> {
  await api.post('/acesso/cadastro', form)
}

// RF005: exclui a conta e todos os dados (RN20: pede a senha). A API devolve 204.
// No axios, o corpo de um DELETE vai na opção "data".
export async function excluirConta(senha: string): Promise<void> {
  await api.delete('/acesso/conta', { data: { senha } })
}
