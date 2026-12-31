# João Barbearia - Agendamento com sinal via Pix

Aplicação web simples feita para o desafio de Estágio Full Stack da
Strive / Juntos Se Faz. Na João Barbearia, o cliente escolhe o serviço, o dia e o
horário, preenche nome e e-mail e paga o sinal, metade do valor do
serviço, em Pix no ambiente de testes (sandbox). O restante é pago
na João Barbearia. A tela mostra o Pix copia e cola, o botão de atualizar
status e a fila do dia.

Nenhum valor real é cobrado. A Strive não forneceu token de staging
neste desafio, então, sem token, o Pix roda em sandbox simulado,
identificado como simulado na tela e no código copia e cola. Com um
token de staging no `.env`, a mesma integração chama a gateway real
da Juntos Se Faz em staging. Não afirmo teste real na gateway porque
ele não aconteceu sem o token.

## Tecnologias

- **Front-end:** HTML, CSS e JavaScript, responsivo, sem framework.
- **Back-end:** Python com FastAPI.
- **Banco de dados:** SQLite, com tabelas de serviços, agendamentos
  e pagamentos. Os preços são guardados em centavos.
- **Pagamento:** integração com a Juntos Se Faz em staging, método Pix, com sandbox simulado quando não há token.
- **Documentação da API:** Swagger/OpenAPI gerado pelo FastAPI.

O front-end é separado em arquivos, sem framework de CSS: o
`index.html` guarda só a estrutura da tela, o `css/style.css` guarda
todo o visual clássico escuro com dourado, o `js/api.js` guarda as
chamadas para a API e o `js/app.js` guarda a lógica da tela, fila do
dia, grade de horários de 40 minutos, resumo e modal de
confirmação. Serviços, horários ocupados e agendamentos vêm da API
e do banco, e o Pix do sinal é gerado pelo servidor.

## Por que essas stacks

- **HTML, CSS e JavaScript sem framework:** o desafio pede interface
  responsiva, e com o básico bem feito a tela funciona em celular e
  desktop sem depender de build nem de biblioteca nova. É a stack que
  eu já domino, então o tempo foi para o fluxo completo e não para
  aprender framework no meio do prazo.
- **Python com FastAPI:** Python é uma das linguagens que eu conheço
  e o FastAPI gera a documentação Swagger automaticamente em
  `/docs`, que é um dos requisitos. A validação de entrada com
  Pydantic também devolve erro 422 claro quando o dado vem inválido,
  como e-mail sem arroba ou data passada.
- **SQLite:** banco relacional de verdade, com tabelas de serviços,
  agendamentos e pagamentos, sem precisar instalar servidor de
  banco para rodar o projeto. Quem clonar roda com um comando.
  Os preços ficam em centavos para não ter erro de arredondamento
  com dinheiro.
- **Juntos Se Faz em staging, Pix:** é a gateway do desafio. Como
  nenhum token foi fornecido, o projeto demonstra o fluxo inteiro em
  sandbox simulado e já traz o caminho real pronto: preencher o token
  no `.env` troca a simulação pela chamada à gateway em staging, sem
  mudar o front-end nem as rotas.
- **Token só no back-end:** a chave da gateway nunca aparece no
  navegador nem no GitHub. O front-end manda só serviço, dia,
  horário, nome e e-mail, e o preço e o sinal são sempre calculados
  no servidor a partir do banco.

## Arquitetura

```
barbearia-agendamento-strive/
  backend/
    main.py            ponto de entrada da API, serve o front-end
    config.py          variáveis de ambiente
    database.py        tabelas do SQLite e serviços da barbearia
    schemas.py         validação de entrada com Pydantic
    routes/
      servicos.py      GET /servicos
      agendamentos.py  agendamentos e pagamento do sinal
    services/
      pagamento.py     integração com a gateway Juntos Se Faz
  frontend/
    index.html
    favicon.svg
    css/style.css
    js/api.js          chamadas para a API
    js/app.js          escolha de serviço, dia, horário e pagamento
  tests/
    test_api.py        testes da API e do fluxo de pagamento
  .env.example         modelo das variáveis de ambiente, sem segredo
  rodar.bat            dois cliques no Windows para ligar o servidor
  requirements.txt
  README.md
```

## Como instalar e rodar

Pré-requisito: Python 3.10 ou mais novo.

### Windows, jeito rápido

Na pasta do projeto, dê dois cliques em `rodar.bat`. Ele cria o
ambiente virtual, instala as dependências, abre o navegador e liga o
servidor. Depois é só usar a tela em http://127.0.0.1:8000/.

### Windows, pelo terminal (PowerShell)

Na pasta do projeto, nesta ordem:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --reload
```

Use `python -m pip` e `python -m uvicorn`: assim funciona mesmo quando
o Windows não reconhece `pip` ou `uvicorn` sozinhos no terminal.

### Linux/macOS

```bash
git clone https://github.com/joaopedrocamposcs/barbearia-agendamento-strive.git
cd barbearia-agendamento-strive
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
# Token de staging e opcional: sem ele, o Pix e sandbox simulado
python -m uvicorn backend.main:app --reload
```

Depois abra no navegador:

- João Barbearia: http://127.0.0.1:8000/
- Swagger: http://127.0.0.1:8000/docs

Os serviços e horários do passo 01 e da grade vêm da API, então o
servidor Python precisa estar ligado. A tela também carrega aberta
pelo Live Server do VS Code, porque ela procura a API na porta 8000,
mas sem o servidor ligado ela mostra o aviso com o passo para ligar.

O banco SQLite (`barbearia.db`) e os serviços são criados
automaticamente na primeira execução. Para recomeçar do zero, apague
o arquivo `barbearia.db` e rode o servidor de novo.

## Variáveis de ambiente

| Variável | Para que serve |
| --- | --- |
| `PAGAMENTO_MODO` | `sandbox` com token chama a gateway em staging; sem token, gera Pix de sandbox simulado e identificado. `mock` força a simulação, usado nos testes. |
| `JUNTOS_SE_FAZ_API_TOKEN` | Token de staging da gateway, se um dia for fornecido. Fica só no back-end e nunca vai para o GitHub. O nome antigo `JUNTOS_SE_FAZ_TOKEN` também é aceito. Vazio nesta entrega, porque a Strive não forneceu token. |
| `JUNTOS_SE_FAZ_BASE_URL` | Base da gateway em staging: `https://www.juntosefaz.com.br/gateway/api/v1`. |
| `DATABASE_PATH` | Caminho do arquivo do banco SQLite. |

O arquivo `.env` está no `.gitignore`. No repositório vai só o
`.env.example`, sem nenhum segredo.

## Endpoints da API

| Método | Rota | O que faz |
| --- | --- | --- |
| GET | `/servicos` | Lista serviços com preço e sinal, e os horários |
| POST | `/agendamentos` | Cria o agendamento e calcula preço e sinal no servidor (201) |
| GET | `/agendamentos` | Lista os agendamentos |
| GET | `/agendamentos/{id}` | Consulta um agendamento |
| POST | `/agendamentos/{id}/pagamento` | Cria o Pix do sinal na gateway (201) |
| GET | `/agendamentos/{id}/pagamento` | Consulta o status atual e atualiza o banco |
| GET | `/health` | Verifica se a API está no ar |

Códigos HTTP usados: 201 na criação, 404 quando o agendamento não
existe, 409 quando o horário já está ocupado ou o agendamento já
está confirmado, 422 para dado inválido e 502 quando a gateway falha.

## Fluxo de agendamento e pagamento

1. O cliente escolhe serviço, dia e horário e preenche nome e e-mail.
2. O front-end manda só essas informações. O servidor busca o preço
   do serviço no banco, calcula o sinal de 50% e cria o agendamento
   como `aguardando_pagamento`. Valor vindo do navegador nunca é
   aceito, e horário já ocupado é recusado.
3. O back-end cria o pagamento Pix do sinal. Com token no `.env`,
   chama a Juntos Se Faz em staging
   (`POST https://www.juntosefaz.com.br/gateway/api/v1/payments`,
   valor em centavos, moeda BRL, método pix, token no cabeçalho
   `Authorization: Bearer`). Sem token, gera o Pix de sandbox
   simulado, com `modo_pagamento: sandbox-simulado` na resposta e
   aviso na tela. Nos dois casos salva id, status e Pix copia e cola
   no banco e devolve o código para a tela.
4. O botão "Atualizar status" consulta o status, na gateway real
   quando há token, atualiza o banco e muda o agendamento para
   `confirmado`, `pagamento_recusado` ou mantém
   `aguardando_pagamento`. No sandbox simulado ele permanece
   aguardando, porque nenhum pagamento real foi feito.
5. Se a gateway real falhar, o erro é salvo, a tela mostra a
   mensagem e o agendamento nunca é confirmado sem confirmação da
   gateway.

## Segurança

Token só no back-end, lido do `.env`, que fica fora do Git. Preço e
sinal são calculados no servidor a partir do banco, valor vindo do
navegador é ignorado. As consultas ao banco são parametrizadas, a
tela escapa o texto do cliente antes de mostrar, o CORS aceita só
endereços locais e a listagem pública da fila devolve só serviço,
dia, horário e status, sem nome nem e-mail de cliente.

## Testes

```bash
python -m pytest
```

São 13 testes. Eles cobrem listagem de serviços com sinal, criação de
agendamento com sinal calculado no servidor, preço mandado pelo
navegador ignorado, horário ocupado (409), e-mail inválido (422),
nome muito longo (422), serviço inexistente (422), agendamento
inexistente (404), listagem pública sem nome nem e-mail de cliente,
fluxo de pagamento simulado sem duplicar Pix pendente, sandbox sem
token identificado como simulado e o fuso de Fortaleza no Windows
sem a base de fusos.
Nenhum teste chama a gateway real.

## Uso de IA

Usei o Muse, assistente de IA, no desenvolvimento deste projeto,
como permitido no desafio. Eu escolhi o projeto, um agendamento de
barbearia simples, a João Barbearia, e defini a ordem de construção
com HTML, CSS e JavaScript primeiro e Python no back-end. Testei no
meu computador, apontei os erros que apareceram e validei o fluxo
completo de agendamento e Pix em sandbox. O Muse escreveu o código
a partir dessas definições e corrigiu os problemas que eu reportei
nos testes.

## Autor

João Pedro Campos dos Santos, estudante de Ciência da Computação.
