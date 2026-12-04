# Casos de teste de validação: Lançamentos e Dashboard

Responsável: Gabriel (pessoa B) · Versão testada: `dev` · Data da execução: __/__/2026

Ambiente: back-end com `uvicorn` (porta 8000), front-end com `npm run dev` (porta 5173), PostgreSQL no Docker. Navegador em janela anônima.

Os casos usam a conta `validacao@teste.com` (criada no CV-01 do outro arquivo). Os prints ficam em `prints/CV-xx.png`.

---

## CV-07: Lançamento com valor zero

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF010 / RN02 Valor maior que zero (IE_LancamentoValorInvalido) |
| Pré-condição | Logado como `validacao@teste.com`, na tela **Extrato** |
| Passos | 1. Clicar em **+ Nova transação**. 2. Preencher Descrição e Valor. 3. Clicar em **Salvar transação**. |
| Entrada | Descrição: `Teste` · Valor: `0` · Categoria: não escolhida |
| Saída esperada | A transação não é salva; a janela continua aberta com **"Informe um valor maior que zero."** embaixo do campo Valor |
| Saída obtida | ![CV-07](![alt text](prints/image.png)) |
| Resultado | |

## CV-08: Saldo do Dashboard é receitas menos despesas

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF025 / RN03 Saldo calculado (I_Dashboard) |
| Pré-condição | Conta sem lançamentos |
| Passos | 1. No **Extrato**, registrar uma receita. 2. Registrar uma despesa. 3. Clicar em **Dashboard** no menu. |
| Entrada | Receita `Salário` R$ 1.000,00 (hoje) · Despesa `Mercado do mês` R$ 250,00 (hoje) |
| Saída esperada | Cartões: **Saldo atual R$ 750,00**, **Receitas do período R$ 1.000,00**, **Despesas do período R$ 250,00**; as duas transações aparecem em **Últimas transações** |
| Saída obtida | ![CV-08](![alt text](prints/image-1.png)) |
| Resultado | |

## CV-09: Dashboard de um período sem despesas

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF026 Gráfico de despesas por categoria (período vazio) |
| Pré-condição | Conta sem despesas no período escolhido |
| Passos | 1. Clicar em **Dashboard** no menu. 2. Escolher **Última semana** (ou datas em **De** e **Até** sem lançamentos). 3. Olhar o bloco **Despesas por categoria**. |
| Entrada | Período padrão (mês atual), sem despesas |
| Saída esperada | O bloco mostra **"Sem despesas neste período."** no lugar do gráfico |
| Saída obtida | ![CV-09](![alt text](prints/image-4.png)) |
| Resultado | |

## CV-10: Despesas por categoria com valor e percentual

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF026 Gráfico de despesas por categoria |
| Pré-condição | Conta sem despesas no mês |
| Passos | 1. No **Extrato**, registrar uma despesa em uma categoria. 2. Clicar em **Dashboard**. 3. Olhar o bloco **Despesas por categoria**. |
| Entrada | Despesa `Compras` R$ 80,00 (hoje) |
| Saída esperada | O gráfico aparece e a tabela ao lado mostra a categoria com **R$ 80,00** e **100%** |
| Saída obtida | ![CV-10](![alt text](prints/image-3.png)) |
| Resultado | |

## CV-11: Filtro do Dashboard por atalho e por intervalo de datas

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF025 / RF026 Filtro de período (I_Dashboard) |
| Pré-condição | Conta com uma despesa de R$ 40,00 feita hoje |
| Passos | 1. Abrir o **Dashboard**. 2. Clicar em **Última semana**. 3. Em **De** digitar `01/01/2020` e em **Até** digitar `31/12/2020`. |
| Entrada | Atalho **Última semana**; depois intervalo 01/01/2020 a 31/12/2020 |
| Saída esperada | Com **Última semana**, **Despesas do período R$ 40,00**; com o intervalo de 2020, o bloco de categorias mostra **"Sem despesas neste período."** |
| Saída obtida | ![CV-11](prints/CV-11.png) |
| Resultado | |

---

## Resumo da execução

| ID | Funcionalidade | Resultado |
| --- | --- | --- |
| CV-07 | RN02 Valor maior que zero | |
| CV-08 | RF025 / RN03 Saldo | |
| CV-09 | RF026 Mês sem despesas | |
| CV-10 | RF026 Valor e percentual | |

Os mesmos casos estão automatizados em `teste/selenium/test_cv_lancamentos_painel.py`.