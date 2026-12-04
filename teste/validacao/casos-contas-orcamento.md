# Casos de teste de validação: Contas a pagar e Orçamento

Responsável: Victor (pessoa C) · Versão testada: `dev` · Data da execução: __/12/2026

Ambiente: back-end com `uvicorn` (porta 8000), front-end com `npm run dev` (porta 5173), PostgreSQL no Docker. Navegador em janela anônima.

Os casos usam a conta `validacao@teste.com` / `12345678` (criada no CV-01; se ela não existir no seu banco, crie em **Criar conta** com esses dados). Rodam em ordem: o CV-14 cria a conta usada no CV-15. Os prints ficam em `prints/CV-xx.png`.

---

## CV-13: Cadastrar conta a pagar com valor zero

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF014 Cadastrar conta a pagar (IE_ContaCampoInvalido) |
| Pré-condição | Logado como `validacao@teste.com` |
| Passos | 1. Clicar em **Contas a pagar** no menu. 2. Clicar em **+ Nova conta**. 3. Preencher os campos. 4. Clicar em **Salvar conta**. |
| Entrada | Descrição: `Conta de luz` · Valor: `0` · Vencimento: `20/12/2026` · Categoria: `Casa` |
| Saída esperada | A conta não é salva; o formulário continua aberto com **"O valor deve ser maior que zero."** embaixo do campo Valor |
| Saída obtida | ![CV-13](prints/CV-13.png) |
| Resultado | (preencher: Aprovado ou Reprovado) |

## CV-14: Conta com vencimento passado aparece como atrasada

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF015 Consultar contas a pagar / RN05 Conta vencida e não paga fica atrasada |
| Pré-condição | Logado como `validacao@teste.com`; na tela **Contas a pagar** |
| Passos | 1. Clicar em **+ Nova conta**. 2. Preencher os campos com um vencimento anterior a hoje. 3. Clicar em **Salvar conta**. |
| Entrada | Descrição: `Internet` · Valor: `99,90` · Vencimento: `20/11/2026` · Categoria: `Casa` |
| Saída esperada | Aparece **"Conta cadastrada."**; a conta **Internet** aparece na lista com o selo **Atrasada** e a linha destacada em vermelho; o resumo mostra **Atrasadas: 1** |
| Saída obtida | ![CV-14](prints/CV-14.png) |
| Resultado | (preencher: Aprovado ou Reprovado) |

## CV-15: Marcar conta como paga registra a despesa no extrato

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF018 Marcar conta como paga (IS_ContaPaga) / RN06 Conta paga vira despesa / RN10 |
| Pré-condição | CV-14 executado (conta **Internet** atrasada) |
| Passos | 1. Na linha da conta **Internet**, clicar em **Marcar como paga**. 2. Clicar em **Extrato** no menu e escolher um período que inclua o dia de hoje. |
| Entrada | Conta `Internet` (R$ 99,90) |
| Saída esperada | Em Contas a pagar aparece **"Conta "Internet" paga. A despesa foi registrada no extrato."** e o selo muda para **Paga**; no Extrato aparece a despesa **Internet** de **R$ 99,90** na data de hoje, com o selo **conta paga** |
| Saída obtida | ![CV-15](prints/CV-15.png) |
| Resultado | (preencher: Aprovado ou Reprovado) |

## CV-16: Definir limite de orçamento vazio

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF019 Definir limite de orçamento / RN27 Limite maior que zero (IE_LimiteInvalido) |
| Pré-condição | Logado como `validacao@teste.com` |
| Passos | 1. Clicar em **Categorias** no menu. 2. Na linha **Transporte**, clicar em **Definir limite**. 3. Deixar o valor em branco. 4. Clicar em **Salvar**. |
| Entrada | Mês e ano: os atuais (padrão) · Valor limite: em branco |
| Saída esperada | O limite não é salvo; o formulário continua aberto com **"Informe um limite maior que zero."** embaixo do campo Valor limite |
| Saída obtida | ![CV-16](prints/CV-16.png) |
| Resultado | (preencher: Aprovado ou Reprovado) |

## CV-17: Alerta de atenção ao chegar em 90% do limite

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF020 Acompanhar uso do orçamento / RN07 / RN28 Alerta a partir de 90% |
| Pré-condição | Logado como `validacao@teste.com`; nenhuma despesa de **Transporte** no mês atual |
| Passos | 1. Em **Categorias**, clicar em **Definir limite** na linha **Transporte**, informar o valor e clicar em **Salvar**. 2. Clicar em **+ Novo lançamento** (topo da tela). 3. Escolher **Despesa** e preencher os campos. 4. Clicar em **Salvar**. |
| Entrada | Limite: `100` · Despesa: descrição `Combustível`, valor `95`, data de hoje, categoria `Transporte` |
| Saída esperada | Aparece **"Lançamento registrado com sucesso! ⚠️ Atenção: 95% do orçamento de Transporte já foi usado."**; na linha **Transporte**, a barra fica **laranja** com **R$ 95,00 de R$ 100,00 (95%)** |
| Saída obtida | ![CV-17](prints/CV-17.png) |
| Resultado | (preencher: Aprovado ou Reprovado) |

## CV-18: Alerta de limite ultrapassado acima de 100%

| Campo | Conteúdo |
| --- | --- |
| Funcionalidade | RF020 Acompanhar uso do orçamento / RN28 Alerta acima de 100% |
| Pré-condição | CV-17 executado (Transporte com R$ 95,00 de R$ 100,00) |
| Passos | 1. Clicar em **+ Novo lançamento**. 2. Escolher **Despesa** e preencher os campos. 3. Clicar em **Salvar**. 4. Clicar em **Dashboard** no menu e ver o bloco **Orçamento do mês**. |
| Entrada | Despesa: descrição `Estacionamento`, valor `10`, data de hoje, categoria `Transporte` |
| Saída esperada | Aparece **"Lançamento registrado com sucesso! ⚠️ Limite ultrapassado: 105% do orçamento de Transporte usado."**; no Dashboard, o bloco **Orçamento do mês** mostra Transporte com a barra **vermelha** e **R$ 105,00 de R$ 100,00 (105%)** |
| Saída obtida | ![CV-18](prints/CV-18.png) |
| Resultado | (preencher: Aprovado ou Reprovado) |

---

## Resumo da execução

| Caso | Funcionalidade | Resultado |
| --- | --- | --- |
| CV-13 | RF014 Conta com valor zero | (preencher) |
| CV-14 | RF015 / RN05 Conta atrasada | (preencher) |
| CV-15 | RF018 / RN06 Pagar conta gera despesa | (preencher) |
| CV-16 | RF019 / RN27 Limite vazio | (preencher) |
| CV-17 | RF020 / RN28 Alerta em 90% | (preencher) |
| CV-18 | RF020 / RN28 Limite ultrapassado | (preencher) |
