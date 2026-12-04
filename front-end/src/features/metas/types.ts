// Como a tela usa cada desejo (GET /desejos). O valor já chega como number:
// o service converte a string que a API manda (ver metasService.ts).
export interface Desejo {
  id: number
  nome: string
  descricao: string | null // opcional
  valor: number
}

// Desejo da lista (GET /desejos) com a situação calculada no back (RF022, RN08)
export interface DesejoComSituacao extends Desejo {
  pode_comprar: boolean // o saldo atual cobre o valor
  falta: number // quanto falta juntar (0 quando pode comprar)
  progresso: number // de 0 a 100
}

// O que o formulário envia ao cadastrar (RF021) ou alterar (RF023)
export interface DesejoForm {
  nome: string
  descricao: string | null
  valor: number
}
