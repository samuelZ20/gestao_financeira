# Casos de teste de validação: Metas e Perfil

Responsável: Samuel (pessoa A) · Versão testada: `dev` · Data da execução: 04/12/2026

Ambiente: back-end com `uvicorn` (porta 8000), front-end com `npm run dev` (porta 5173), PostgreSQL no Docker. Navegador em janela anônima.

Os casos rodam em ordem: o CV-19 cria a conta `validacao2@teste.com` (senha `12345678`) usada nos seguintes, e o CV-24 apaga essa conta no final.

---

## CV-19: Cadastrar desejo válido

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF021 Cadastrar desejo (I_Metas, I_FormularioDesejo) |
| Pré-condição | Criar a conta pela tela: no login, clicar em **Criar conta**, preencher Nome `Teste`, E-mail `validacao2@teste.com` e Senha `12345678`, marcar **Li e aceito a política de privacidade** e clicar em **Criar minha conta** |
| Passos | 1. Clicar em **Metas** no menu. 2. Clicar em **+ Novo desejo**. 3. Preencher os campos. 4. Clicar em **Salvar desejo**. |
| Entrada | Nome: `Notebook` · Descrição: `Para estudar` · Valor (R$): `4000` |
| Saída esperada | A janela fecha; aparece o aviso verde **"Desejo cadastrado."** e o cartão **Notebook** com "Para estudar" e **R$ 4.000,00** |
| Saída obtida | ![CV-19](prints/CV-19.png) |
| Resultado | Aprovado |

## CV-20: Cadastrar desejo com valor zero

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF021 / RN29 Valor maior que zero (IE_DesejoCampoInvalido) |
| Pré-condição | Logado como `validacao2@teste.com`, na tela **Metas** |
| Passos | 1. Clicar em **+ Novo desejo**. 2. Preencher os campos. 3. Clicar em **Salvar desejo**. |
| Entrada | Nome: `Fone` · Descrição: (vazia) · Valor (R$): `0` |
| Saída esperada | O desejo não é criado; aparece **"O valor deve ser maior que zero."** embaixo do campo Valor e a janela **Novo desejo** continua aberta |
| Saída obtida | ![CV-20](prints/CV-20.png) |
| Resultado | Aprovado |

## CV-21: Situação do desejo (pode comprar / quanto falta)

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF022 Consultar desejos e situação / RN08 (saldo atual comparado com o valor) |
| Pré-condição | Logado como `validacao2@teste.com`, com o **Notebook** de R$ 4.000,00 do CV-19 e sem outros lançamentos. Clicar em **+ Novo lançamento**, escolher **Receita**, Descrição `Salário`, Valor `1000`, Data de hoje, Categoria **Salário**, e clicar em **Salvar transação** (saldo passa a ser R$ 1.000,00) |
| Passos | 1. Clicar em **Metas** no menu. 2. Clicar em **+ Novo desejo**. 3. Preencher os campos. 4. Clicar em **Salvar desejo**. 5. Olhar os dois cartões. |
| Entrada | Nome: `Fone` · Descrição: (vazia) · Valor (R$): `500` |
| Saída esperada | O cartão **Fone** mostra o selo verde **"Pode comprar"**; o cartão **Notebook** mostra **"Faltam R$ 3.000,00"** e a barra de progresso com **25%** |
| Saída obtida | ![CV-21](prints/CV-21.png) |
| Resultado | Aprovado |

## CV-22: Excluir desejo

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF024 Excluir desejo (I_ConfirmacaoExclusao) |
| Pré-condição | CV-21 executado (desejos **Fone** e **Notebook** na tela **Metas**) |
| Passos | 1. No cartão **Fone**, clicar em **Excluir**. 2. Na janela **Confirmar exclusão** ("Excluir o desejo Fone?"), clicar em **Excluir**. |
| Entrada | Desejo: Fone |
| Saída esperada | Aparece o aviso verde **"Desejo excluído."**; o cartão **Fone** some e o **Notebook** continua na tela |
| Saída obtida | ![CV-22](prints/CV-22.png) |
| Resultado | Aprovado |

## CV-23: Excluir conta com senha errada

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF005 / RN20 Excluir a conta exige a senha |
| Pré-condição | Logado como `validacao2@teste.com` |
| Passos | 1. Clicar no avatar (**Perfil**) no canto do menu. 2. Clicar em **Excluir minha conta**. 3. Digitar a senha. 4. Clicar em **Excluir conta**. |
| Entrada | Senha: `senhaerrada` |
| Saída esperada | A conta não é excluída; aparece **"Senha incorreta."** embaixo do campo Senha, a janela **Excluir conta** continua aberta e o usuário continua logado (menu com **Sair** visível) |
| Saída obtida | ![CV-23](prints/CV-23.png) |
| Resultado | Aprovado |

## CV-24: Excluir conta com a senha certa

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF005 Excluir conta e dados (I_Perfil) |
| Pré-condição | Logado como `validacao2@teste.com`, na tela **Perfil** |
| Passos | 1. Clicar em **Excluir minha conta**. 2. Digitar a senha. 3. Clicar em **Excluir conta**. 4. No login, preencher o mesmo e-mail e senha. 5. Clicar em **Entrar no Meu Bolso**. |
| Entrada | Senha: `12345678` · Depois, no login: E-mail `validacao2@teste.com` · Senha `12345678` |
| Saída esperada | O sistema vai para o **login** com o aviso **"Sua conta foi excluída."**; ao tentar entrar de novo, continua no login com **"E-mail ou senha inválidos."** |
| Saída obtida | ![CV-24](prints/CV-24.png) |
| Resultado | Aprovado |

---

## Resumo da execução

| ID | Funcionalidade | Resultado |
| --- | --- | --- |
| CV-19 | RF021 Cadastrar desejo | Aprovado |
| CV-20 | RN29 Valor zero | Aprovado |
| CV-21 | RF022 / RN08 Situação do desejo | Aprovado |
| CV-22 | RF024 Excluir desejo | Aprovado |
| CV-23 | RF005 / RN20 Senha errada ao excluir a conta | Aprovado |
| CV-24 | RF005 Excluir conta | Aprovado |
