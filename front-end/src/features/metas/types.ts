// Como a tela usa cada desejo (GET /desejos). O valor já chega como number:
// o service converte a string que a API manda (ver metasService.ts).
export interface Desejo {
  id: number
  nome: string
  descricao: string | null // opcional
  valor: number
}

// O que o formulário envia ao cadastrar (RF021) ou alterar (RF023)
export interface DesejoForm {
  nome: string
  descricao: string | null
  valor: number
}
