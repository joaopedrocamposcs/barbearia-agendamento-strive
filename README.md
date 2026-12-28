# Barbearia - Agendamento com sinal via Pix

Aplicação web simples feita para o desafio de Estágio Full Stack da
Strive / Juntos Se Faz. O cliente escolhe o serviço, o dia e o
horário, preenche nome e e-mail e paga o sinal, metade do valor do
serviço, em Pix no ambiente de testes (sandbox). O restante é pago
na barbearia. A tela mostra o Pix copia e cola, o botão de atualizar
status e a lista de agendamentos.

Nenhum valor real é cobrado: o pagamento roda no ambiente de testes
da gateway.

## Tecnologias

- **Front-end:** HTML, CSS e JavaScript (módulos), responsivo, sem framework.
- **Back-end:** Python com FastAPI.
- **Banco de dados:** SQLite, com tabelas de serviços, agendamentos
  e pagamentos. Os preços são guardados em centavos.
- **Pagamento:** Juntos Se Faz em staging, método Pix.
- **Documentação da API:** Swagger/OpenAPI gerado pelo FastAPI.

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
- **Juntos Se Faz em staging, Pix:** é a gateway do desafio e o
  ambiente de testes permite validar o fluxo inteiro, criação,
  status e erro, sem cobrar valor real de ninguém.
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
    css/style.css
    js/api.js          chamadas para a API
    js/app.js          escolha de serviço, dia, horário e pagamento
  tests/
    test_api.py        testes da API e do fluxo de pagamento
  .env.example         modelo das variáveis de ambiente, sem segredo
  requirements.txt
  README.md
```

## Como instalar e rodar

Pré-requisito: Python 3.10 ou mais novo.

```bash
# 1. Clone o repositório e entre na pasta
git clone <url-do-repositorio>
cd barbearia-agendamento-strive

# 2. Crie e ative o ambiente virtual
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Configure as variáveis de ambiente
cp .env.example .env
# Edite o .env e preencha o token de staging

# 5. Rode o servidor a partir da raiz do projeto
uvicorn backend.main:app --reload
```

Depois abra no navegador:

- Barbearia: http://127.0.0.1:8000/
- Swagger: http://127.0.0.1:8000/docs

O banco SQLite (`barbearia.db`) e os serviços são criados
automaticamente na primeira execução. Para recomeçar do zero, apague
o arquivo `barbearia.db` e rode o servidor de novo.

## Variáveis de ambiente

| Variável | Para que serve |
| --- | --- |
| `PAGAMENTO_MODO` | `sandbox` chama a gateway em staging. `mock` simula o pagamento, só para testar local sem token. |
| `JUNTOS_SE_FAZ_TOKEN` | Token de staging da gateway. Fica só no back-end e nunca vai para o GitHub. |
| `JUNTOS_SE_FAZ_BASE_URL` | Endereço da gateway em staging. |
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
3. O back-end cria o pagamento Pix do sinal na Juntos Se Faz em
   staging (`POST /api/v1/payments`, valor em centavos, moeda BRL,
   método pix), salva o id e o status retornados e devolve o Pix
   copia e cola para a tela.
4. O botão "Atualizar status" consulta a gateway, atualiza o banco
   e muda o agendamento para `confirmado`,
   `pagamento_recusado` ou mantém `aguardando_pagamento`.
5. Se a gateway falhar, o erro é salvo, a tela mostra a mensagem e
   o agendamento nunca é confirmado sem confirmação da gateway.

Para testar o fluxo sem token, defina `PAGAMENTO_MODO=mock` no
`.env`. O mock existe só para desenvolvimento e testes; a entrega
usa o sandbox com token de staging.

## Testes

```bash
python -m pytest
```

Os testes cobrem listagem de serviços com sinal, criação de
agendamento com sinal calculado no servidor, horário ocupado (409),
e-mail inválido (422), serviço inexistente (422), agendamento
inexistente (404) e o fluxo de pagamento com a gateway simulada.
Nenhum teste chama a gateway real.

## Uso de IA

Usei o Muse, assistente de IA, como suporte ao desenvolvimento:
planejamento da arquitetura, escrita do código da tela, da API e
dos testes, e revisão. Eu escolhi o projeto, um agendamento de
barbearia simples, defini a ordem de construção, HTML, CSS e
JavaScript primeiro e Python no back-end, e revisei o resultado.
Todo o código foi lido e testado localmente por mim antes da
entrega, incluindo o fluxo de pagamento em ambiente de testes e os
casos de erro, e eu consigo explicar cada parte do projeto.

## Autor

João Pedro Campos dos Santos, estudante de Ciência da Computação.
# barbearia-agendamento-strive