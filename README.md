# Skill refactor-arch

Entrega do desafio "Criação de Skills: Refatoração Arquitetural Automatizada" do MBA. O enunciado está no [repositório base](https://github.com/devfullcycle/mba-ia-refactor-projects-skill).

A skill fica em `.claude/skills/refactor-arch/` (Claude Code) e está copiada, idêntica, nos três projetos. Ela roda em três fases: analisa o projeto, audita contra um catálogo de anti-patterns e, depois de eu confirmar, refatora para MVC e valida que a API continua respondendo.

| Projeto | Stack | Relatório da Fase 2 |
|---|---|---|
| `code-smells-project/` | Python, Flask 3.1, sqlite3 | [reports/audit-project-1.md](reports/audit-project-1.md) |
| `ecommerce-api-legacy/` | Node.js, Express 4, sqlite3 | [reports/audit-project-2.md](reports/audit-project-2.md) |
| `task-manager-api/` | Python, Flask 3.0, Flask-SQLAlchemy | [reports/audit-project-3.md](reports/audit-project-3.md) |

No resto do texto, P1, P2 e P3 são `code-smells-project`, `ecommerce-api-legacy` e `task-manager-api`. "Contrato" é o que a API já expunha: rotas, campos, status e formato de resposta.

## A) Análise Manual

Li o código dos três projetos antes de escrever a skill e subi as aplicações originais para registrar como respondiam (arquivos `reports/logs/baseline-project-N.txt`). As linhas citadas são do código original, commit `6d1ce62`.

### Projeto 1: code-smells-project (API de e-commerce em Flask)

São 4 arquivos (`app.py`, `controllers.py`, `models.py`, `database.py`) usando sqlite3 direto, sem camadas de verdade.

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | SQL injection: todas as queries são montadas concatenando strings | `models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155-166, 174, 188, 192, 279-281, 289-297` | Qualquer campo vira comando SQL. `POST /login` com `' OR '1'='1` entra sem senha. |
| 2 | CRITICAL | `SECRET_KEY` fixa no código e devolvida pelo `/health`, junto com `debug` e `db_path` | `app.py:7-8`, `controllers.py:285-290` | A chave está no repositório e qualquer um a lê pela API. |
| 3 | CRITICAL | `/admin/query` executa SQL arbitrário e `/admin/reset-db` apaga a base, os dois sem autenticação | `app.py:47-78` | Qualquer pessoa na rede consegue apagar ou ler tudo. |
| 4 | CRITICAL | Senhas em texto puro, gravadas assim e devolvidas em `GET /usuarios` | `database.py:75-83`, `models.py:83, 99, 109-111, 126-129` | Vaza a senha de todos os usuários. |
| 5 | HIGH | Sem separação de camadas: `models.py` mistura SQL, regra de negócio (pedido, estoque, desconto) e formatação; `controllers.py` valida, notifica e faz SQL; `app.py` tem rota com SQL | `models.py:133-169, 235-273`, `controllers.py:188-220, 264-283`, `app.py:47-78` | Não dá para testar nenhuma regra isolada. |
| 6 | HIGH | Conexão sqlite global compartilhada entre threads (`check_same_thread=False`) | `database.py:4-11` | Corrida entre requisições e tudo preso a um singleton. |
| 7 | HIGH | Criação de pedido sem transação e com checagem de estoque separada da baixa | `models.py:133-169` | Dois pedidos ao mesmo tempo podem vender o mesmo estoque. |
| 8 | MEDIUM | N+1 na listagem de pedidos (uma query por pedido e outra por item) | `models.py:171-233` | 100 pedidos com 3 itens geram cerca de 400 queries. |
| 9 | MEDIUM | O mesmo `try/except` em todo handler, devolvendo `str(e)` ao cliente | `controllers.py:10-12, 21-22, 60-62, …, 291-292` | Vaza detalhes internos e repete código 17 vezes. |
| 10 | MEDIUM | Validação de produto duplicada entre criar e atualizar, e incompleta (update não valida categoria; `"preco": "abc"` dá 500) | `controllers.py:24-96` | As regras divergem e entrada ruim vira erro 500. |
| 11 | MEDIUM | O mesmo mapeamento de linha para dict copiado em várias funções | `models.py:12-21, 31-40, 304-313` | Mudar uma coluna exige mexer em vários lugares. |
| 12 | LOW | `print` no lugar de log, inclusive os falsos "ENVIANDO EMAIL/SMS" | `controllers.py:8, 57, 106, 161, 179, 182, 208-210, 248-250` | Sem nível de log e com e-mail de usuário na saída. |
| 13 | LOW | Números e listas soltos: faixas de desconto, status, categorias | `models.py:256-262`, `controllers.py:52, 242` | A regra fica escondida e repetida. |
| 14 | LOW | Imports sem uso e nomes ruins (`id` sobrescrevendo o builtin, `cursor2`, `cursor3`) | `models.py:2, 24, 187-191`, `database.py:2` | Legibilidade. |

### Projeto 2: ecommerce-api-legacy (LMS com checkout em Express)

São 3 arquivos. A classe `AppManager` faz tudo: banco, schema, seed, rotas e regra de pagamento.

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | Senha do banco, chave live do gateway e usuário SMTP fixos no código | `src/utils.js:1-7` | Segredos de produção no Git. |
| 2 | CRITICAL | Número completo do cartão e chave do gateway impressos no log a cada checkout | `src/AppManager.js:45` | Dado de cartão em log fere PCI-DSS. |
| 3 | CRITICAL | God class: `AppManager` cria conexão, schema, seed, rotas e implementa checkout, relatório e exclusão | `src/AppManager.js:4-139` | Nada pode ser testado ou reaproveitado. |
| 4 | CRITICAL | `badCrypto` é base64 truncado em 10 caracteres; conta nova sem senha recebe `"123456"` | `src/utils.js:17-23`, `src/AppManager.js:68` | Senha recuperável e contas com senha conhecida. |
| 5 | HIGH | Checkout em callbacks aninhados e sem transação; se o pagamento falha, a matrícula fica gravada | `src/AppManager.js:37-77` | Dado financeiro inconsistente. |
| 6 | HIGH | Estado global exportado (`globalCache`, `totalRevenue`) | `src/utils.js:9-15, 25` | Cache sem limite compartilhado entre requisições. |
| 7 | HIGH | Relatório financeiro e exclusão de usuário sem autenticação | `src/AppManager.js:80, 131` | Qualquer um lê o faturamento ou apaga usuários. |
| 8 | MEDIUM | N+1 no relatório: query por curso, por matrícula, por usuário e por pagamento | `src/AppManager.js:83-128` | Cresce linearmente e depende de contadores manuais. |
| 9 | MEDIUM | `err` ignorado nos callbacks e exclusão de usuário que deixa matrícula e pagamento órfãos | `src/AppManager.js:57, 92-93, 104-106, 133-136` | Pode derrubar o processo ou sujar o banco em silêncio. |
| 10 | MEDIUM | Sem validação de entrada (e-mail, cartão, tipo de `c_id`) e erros em texto puro sem padrão | `src/AppManager.js:29-35` | Dado inválido chega ao banco. |
| 11 | LOW | Nomes crípticos (`u, e, p, cid, cc`) | `src/AppManager.js:29-33` | Leitura difícil. |
| 12 | LOW | Valores mágicos: "cartão começando com 4 é aprovado", `10000` iterações, `'PAID'`/`'DENIED'` | `src/AppManager.js:46`, `src/utils.js:19` | Regra de negócio escondida. |
| 13 | LOW | Import sem uso (`totalRevenue`) e `console.log` como log | `src/AppManager.js:2, 45`, `src/utils.js:13` | Código morto e log sem nível. |

### Projeto 3: task-manager-api (Task Manager em Flask com SQLAlchemy)

Já tem `models/`, `routes/`, `services/` e `utils/`, mas as rotas concentram a regra de negócio e há falhas de segurança.

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | `SECRET_KEY` e usuário/senha SMTP fixos no código | `app.py:13`, `services/notification_service.py:7-10` | Segredos no repositório. |
| 2 | CRITICAL | Senha com MD5 sem salt | `models/user.py:27-32` | MD5 se quebra em segundos com rainbow table. |
| 3 | CRITICAL | `User.to_dict()` inclui o hash da senha e é devolvido em `/users/<id>`, `POST/PUT /users` e `/login` | `models/user.py:16-25`, `routes/user_routes.py:33, 85, 129, 209` | Vaza o hash de todos os usuários. |
| 4 | HIGH | Login devolve `'fake-jwt-token-' + id` e nenhuma rota exige autenticação; qualquer um cria usuário `admin` | `routes/user_routes.py:210, 52, 71, 134-151` | Na prática não existe autenticação. |
| 5 | HIGH | Regra de negócio dentro dos blueprints; `services/` quase vazio e `process_task_data` nunca usado | `routes/task_routes.py:85-223`, `routes/report_routes.py:12-155`, `utils/helpers.py:57-108` | As camadas existem só como pastas. |
| 6 | HIGH | `debug=True` com `host='0.0.0.0'` | `app.py:34` | O debugger do Werkzeug exposto permite executar código remotamente. |
| 7 | MEDIUM | N+1: `User.query.get` e `Category.query.get` por task, contagem por usuário e por categoria, `len(u.tasks)` | `routes/task_routes.py:41-57`, `routes/report_routes.py:53-68, 159-164`, `routes/user_routes.py:22` | Listagens pioram com o volume. |
| 8 | MEDIUM | A regra de "task atrasada" repetida em 6 lugares, mesmo existindo `Task.is_overdue()` | `routes/task_routes.py:30-39, 71-80, 283-287`, `routes/user_routes.py:171-180`, `routes/report_routes.py:33-43, 132-135` | Correção precisa ser feita várias vezes. |
| 9 | MEDIUM | APIs deprecated: `datetime.utcnow()` (Python 3.12+) e `Query.get()` (SQLAlchemy 2.0) | `models/task.py:15-16`, `models/user.py:14`, `routes/task_routes.py:42, 67` e outros | Já gera `DeprecationWarning` no boot. |
| 10 | MEDIUM | `except:` sem tipo e falta de checagem de tipo (`priority: "alta"` dá 500) | `routes/task_routes.py:62, 113, 137, 204, 236`, `routes/report_routes.py:186, 207, 221`, `utils/helpers.py:46, 49, 88` | Esconde bugs e transforma entrada inválida em 500. |
| 11 | MEDIUM | CRUD de categorias dentro de `report_routes.py` | `routes/report_routes.py:157-223` | Quebra a organização por domínio. |
| 12 | LOW | Imports sem uso | `app.py:7`, `routes/task_routes.py:7`, `routes/user_routes.py:6`, `routes/report_routes.py:8`, `utils/helpers.py:3-7` | Ruído. |
| 13 | LOW | Listas de status e roles repetidas, apesar de existirem constantes em `helpers.py:110-116` | `routes/task_routes.py:110, 177`, `routes/user_routes.py:64, 71, 120` | Constantes declaradas e ignoradas. |
| 14 | LOW | `print` como log e `if x: return True else: return False` | `routes/*.py`, `models/task.py:38-60`, `models/user.py:34-38` | Legibilidade. |

## B) Construção da Skill

### Arquivos

```
.claude/skills/refactor-arch/
├── SKILL.md                       orquestra as 3 fases e as regras
└── references/
    ├── project-analysis.md        Fase 1: como detectar linguagem, framework, banco, entry point, rotas e domínio
    ├── anti-patterns-catalog.md   Fase 2: 25 anti-patterns com sinais de detecção e severidade
    ├── audit-report-template.md   Fase 2: formato do relatório, com um exemplo preenchido
    ├── mvc-guidelines.md          Fase 3: camadas, regra de dependência e estrutura alvo por stack
    ├── refactoring-playbook.md    Fase 3: 16 transformações com código antes e depois (Python e JS)
    └── validation-procedure.md    Fase 3: baseline, porta livre, comparação de respostas, re-scan e limpeza
```

As cinco áreas pedidas no desafio estão cobertas: análise de projeto, catálogo, template, guidelines e playbook. A validação ganhou um arquivo próprio porque foi onde mais errei no começo.

### Decisões

O `SKILL.md` só orquestra. Ele define as fases, as regras e os formatos de saída, e diz em que momento ler cada referência. A [documentação de Skills](https://code.claude.com/docs/en/skills) recomenda SKILL.md com menos de 500 linhas e o material detalhado em arquivos à parte; o meu tem 124.

No frontmatter usei `name`, `description` e `disable-model-invocation: true`. Como a skill reescreve código, ela só roda quando alguém digita `/refactor-arch`.

As Fases 1 e 2 não podem alterar arquivos. Isso está escrito na skill e, na execução, rodei essas fases só com ferramentas de leitura liberadas (`--permission-mode dontAsk` com `--allowedTools` de leitura). A Fase 2 termina com `Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]` e encerra o turno.

A Fase 3 segue um contrato. Rotas, métodos, nomes de campos, formato da resposta, status HTTP e comandos de execução (`python app.py`, `python seed.py`, `npm start`) se mantêm para requisições válidas. Correções de segurança e de validação podem mudar respostas, e cada mudança tem que aparecer em "Intentional Behavior Changes" na saída. Todo finding precisa ser resolvido; manter o contrato não serve de desculpa para deixar problema aberto.

Nenhuma dependência nova. O playbook usa o que já vem com a stack: `werkzeug.security` e `itsdangerous` no Flask, `node:crypto` no Node.

A validação compara respostas reais. Antes de editar, a skill sobe a app original, roda um smoke com todas as rotas e guarda status e corpo. Depois repete com a versão refatorada e compara. Também roda sem credencial (rotas protegidas precisam negar) e com token de usuário comum (só acessa o que é dele).

### Catálogo

| Severidade | Anti-patterns |
|---|---|
| CRITICAL | AP-01 credenciais no código, AP-02 SQL injection, AP-03 God class, AP-04 senha mal armazenada, AP-05 dado sensível exposto, AP-06 endpoint admin sem autenticação ou que executa SQL arbitrário |
| HIGH | AP-07 regra de negócio na rota, AP-08 estado global mutável, AP-09 acoplamento sem injeção de dependência, AP-10 escrita em várias etapas sem transação, AP-11 configuração insegura (debug, 0.0.0.0, CORS aberto), AP-12 token falso ou falta de autorização |
| MEDIUM | AP-13 N+1, AP-14 duplicação, AP-15 validação ausente, AP-16 exceção genérica sem handler central, AP-17 API deprecated, AP-18 dado órfão, AP-19 responsabilidade no lugar errado, AP-20 listagem sem paginação |
| LOW | AP-21 print/console.log, AP-22 número mágico, AP-23 nome ruim, AP-24 import ou código morto, AP-25 booleano verboso ou if aninhado |

Escolhi esses porque são os que encontrei nos três projetos na análise manual, mais alguns comuns em outras stacks. Cada entrada tem regex de busca para Python, JS/TS e uma genérica, o motivo e qual transformação do playbook resolve. O AP-17 traz uma tabela de APIs deprecated com o substituto (Python, SQLAlchemy, Flask, Node, Express, Mongoose, Sequelize) e manda conferir a versão declarada no manifest antes de reportar.

### Por que funciona em qualquer stack

As heurísticas da Fase 1 cobrem manifests e frameworks de Python, Node, Go, Java, Ruby, PHP, .NET e Rust. O catálogo traz sinais por linguagem e, para o que não dá para achar com grep (God class, duplicação), manda ler cada arquivo. As guidelines têm a estrutura alvo para Flask e Express e uma tabela de equivalência para Django, FastAPI, Spring, Rails, Laravel e Go. Para projeto já organizado, a regra é manter as camadas boas e completar o que falta, em vez de recomeçar.

Conferi com grep que nenhuma regra usa nome destes projetos (`produtos`, `AppManager`, `loja.db`, `task_routes`). Os exemplos usam Product, Order e User.

### Problemas que tive

| Problema | O que fiz |
|---|---|
| As portas 5000 e 5055 já estavam ocupadas por outro servidor na minha máquina, e o primeiro teste "passou" batendo no servidor errado | A validação escolhe uma porta livre, sobe a app com `PORT` e só considera pronta quando o processo está vivo, o log mostra a linha de startup da própria app e a resposta bate. As apps refatoradas aceitam `PORT`, mantendo as portas padrão. |
| `kill` no PID do `npm start` deixava o `node` filho rodando | O procedimento manda matar os filhos pelo PID e proíbe `pkill -f`. |
| Trocar o hash de senha sem quebrar o login dos usuários do seed | O playbook descreve a migração: verifica o formato antigo e, se bater, regrava no novo. No P3 os MD5 antigos são embrulhados no boot (detalhes em C). |
| O handler genérico do Flask transformava 404 em 500 | O exemplo do playbook deixa `HTTPException` passar antes do handler genérico. |
| Na 1ª execução a skill deixou pendências (autorização, integridade, paginação, CORS, lock de transação) porque o contrato dizia para preservar tudo | Reescrevi o contrato: preservar o comportamento das requisições válidas, resolver todo finding e tratar senhas de seed como fixture de desenvolvimento. Rodei a skill de novo nos três projetos. |

Fiz o P1 primeiro, ajustei as referências com o que aprendi e só depois copiei a skill para P2 e P3.

## C) Resultados

### Relatórios da Fase 2

Execução sobre o código original:

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | Deprecated |
|---|---|---|---|---|---|---|
| 1 code-smells-project | 5 | 6 | 7 | 4 | 22 | nenhuma |
| 2 ecommerce-api-legacy | 5 | 6 | 5 | 4 | 20 | nenhuma |
| 3 task-manager-api | 4 | 3 | 9 | 5 | 21 | 2 (`datetime.utcnow()`, `Query.get()`) |

A skill encontrou todos os itens da minha análise manual: 14 de 14 no P1, 13 de 13 no P2 e 14 de 14 no P3. Às vezes com outro agrupamento; por exemplo, o meu "sem separação de camadas" do P1 virou AP-07 e AP-19 no relatório dela.

Depois rodei a skill de novo sobre o código já refatorado, para ver o que tinha sobrado. Cada rodada foi uma Fase 2 somente leitura seguida da Fase 3 de correção. As colunas P1, P2 e P3 são o número de findings que a auditoria de cada rodada reportou:

| Rodada | P1 | P2 | P3 | O que apareceu |
|---|---|---|---|---|
| 2ª (`reports/logs/iteration-2/`) | 14 | 8 | 14 | pendências da 1ª: autorização, integridade, paginação, CORS, lock de transação, senhas de seed |
| 3ª (`reports/logs/final-audit/run-project-N-*`) | 4 | 4 | 5 | só MEDIUM e LOW: validação, duplicação, números mágicos |
| 4ª (`reports/logs/final-audit/closing-*`) | 5 | 2 | 5 | detalhes: seed sem transação, e-mail sem `UNIQUE`, limites de inteiro |
| 5ª (`reports/logs/round-5/`) | 6 | 2 | 3 | `SECRET_KEY` obrigatória em produção, `.env.example` sem token de exemplo, seed criando a própria app |
| 6ª (`reports/logs/round-6/`) | 5 | 1 | 6 | parâmetros de SQL (com hash de senha) no log de erro, debug bloqueado em produção, validações menores |
| 7ª (`reports/logs/round-7/`) | 0 | 3 | 5 | id de usuário reaproveitável no token e seed não idempotente (P2), leitura sem checagem de dono (P3) |
| 8ª (`reports/logs/round-8/`) | não rodou (já zerado) | 2 | 3 | hash de senha calculado com a transação aberta (P2), duplicação e constantes (P3) |
| 9ª (`reports/logs/round-9/`) | não rodou | 3 | 2 | checkout sem limite de tentativas de senha e cobrança fora da transação (P2), validação e duplicação (P3) |

A partir da 3ª rodada não houve mais CRITICAL, e todos os findings de todas as rodadas foram corrigidos, exceto os três itens do P2 que ficaram abertos de propósito e a migração de MD5 do P3 que mantive, ambos descritos abaixo. Parei na 9ª porque cada nova auditoria passou a apontar detalhes cada vez menores, e não problemas que tinham ficado para trás. O estado validado no fim está em `reports/logs/round-9/` (smoke com token admin e anônimo, concorrência do P2 e re-scan), além do `npm test` do ecommerce-api-legacy com 12 de 12 testes passando.

Meu re-scan final (`validation/catalog_scan.sh`, saída em `reports/logs/final-audit/catalog-scan.txt`) procura os sinais principais do catálogo e no P1 não acha nada; no P2 só aparecem 3 funções auxiliares em `test/*.test.js` que montam `SELECT COUNT(*)` com nomes de tabela fixos do próprio teste, sem dado de requisição. No P3 sobra um `hashlib.md5`, em `models/user.py`, que eu mantive de propósito. Os usuários de bancos antigos tinham hash MD5; no boot esse hash é embrulhado num hash werkzeug com salt (`md5+scrypt:...`). No login, o MD5 da senha digitada é conferido contra esse hash forte e a senha é regravada no formato novo. Tirar o MD5 impediria esses usuários de entrar.

Os relatórios de todas as rodadas estão em `reports/audit-project-N.md`: primeiro a auditoria do código original, depois as seguintes.

### Mudanças de contrato

O PROMPT pede que os endpoints originais continuem respondendo e também que os problemas encontrados sejam eliminados. Quando as duas coisas entraram em conflito, mantive o endpoint respondendo para quem tem permissão e corrigi o problema. Todas as requisições originais do smoke dão o mesmo status do original quando enviadas com credencial de admin. O que mudou:

| Mudança | Projetos | Por quê |
|---|---|---|
| Rotas que não são públicas pedem `X-Admin-Token` ou `Authorization: Bearer <token do login>`; sem credencial dão 401 ou 403 | P1, P2, P3 | Endpoints de admin abertos e falta de autorização eram CRITICAL/HIGH (AP-06, AP-12). Antes qualquer pessoa apagava usuários, lia senhas ou executava SQL. |
| Senha, hash e `secret_key` saíram das respostas | P1, P3 | Exposição de dado sensível (AP-05). |
| `token` novo na resposta do login e do checkout | P1, P2, P3 | É o que o cliente usa para se autenticar. Os campos antigos continuam iguais. |
| Entradas inválidas que antes passavam ou davam 500 agora dão 400, 404 ou 409 | P1, P2, P3 | Validação ausente (AP-15). Exemplos: quantidade negativa, preço em texto, e-mail duplicado. |
| `/health` do P1 mostra o ambiente real (`development` por padrão) em vez do `"producao"` fixo | P1 | O valor fixo não correspondia à configuração. |
| `DELETE` de usuário apaga matrícula e pagamento em cascata, e produto com pedido é desativado em vez de sumir | P1, P2 | Dados órfãos (AP-18). |
| Checkout responde 429 depois de 5 senhas erradas para o mesmo e-mail (ou 20 por IP) em 15 minutos | P2 | Sem limite, o checkout permitia força bruta de senha (AP-12). |

Ficaram abertos de propósito no P2: a diferença entre 401 e 200 no checkout ainda revela se um e-mail existe (mudar isso quebraria o contrato do checkout); o limitador de tentativas vale por processo (um armazenamento compartilhado exigiria dependência nova); o estorno só é registrado em log porque o gateway de pagamento é simulado.

Manter a autenticação nas rotas protegidas e a migração de MD5 do P3 (explicada em "Relatórios da Fase 2") foram decisões minhas, depois de revisar os relatórios.

### Estrutura antes e depois

Projeto 1:
```
antes                         depois
app.py                        app.py                 create_app(), continua rodando com python app.py
controllers.py                config/settings.py     configuração por variável de ambiente
models.py                     database/connection.py conexão por requisição, schema com FKs, seed
database.py                   models/                product, user, order, system (único lugar com SQL)
requirements.txt              controllers/           product, user, order, system
                              views/                 blueprints de cada domínio
                              validators/            common, product, order
                              middlewares/           error_handler, auth
                              utils/security.py, constants.py, errors.py, .env.example
```

Projeto 2:
```
antes                         depois
src/app.js                    src/app.js             sobe config, banco e servidor (npm start)
src/AppManager.js             src/createApp.js       monta models, controllers, rotas e error handler
src/utils.js                  src/config/, src/database/ (run/get/all, transação com lock, FKs, seed)
                              src/models/            user, course, enrollment, payment, auditLog, report
                              src/controllers/       checkout, report, user
                              src/routes/            checkout, admin, user
                              src/services/paymentGateway.service.js
                              src/middlewares/       errorHandler, auth
                              src/validators/, src/utils/ (logger, password, token), constants.js, errors.js
```

Projeto 3:
```
antes                         depois
app.py                        app.py                 create_app(); seed.py continua importando app e db
database.py                   config/settings.py, database/connection.py
models/ task, user, category  models/ task, user, category, base
routes/ task, user, report    routes/ task, user, category, report, system (só recebem e respondem)
services/notification         controllers/ task, user, category, report (novo)
utils/helpers.py              validators/ (novo), middlewares/ error_handler e auth (novo)
seed.py                       utils/ helpers, dates, pagination, tokens; constants.py, errors.py
```

O `NotificationService` do P3 foi removido: ninguém o usava e ele guardava a senha SMTP no código.

### Checklist

| Item | P1 | P2 | P3 |
|---|---|---|---|
| Linguagem detectada | Python | JavaScript (Node.js) | Python |
| Framework detectado | Flask 3.1.1 | Express ^4.18.2 | Flask 3.0.0 |
| Domínio descrito | e-commerce (produto, usuário, pedido) | LMS com checkout (curso, matrícula, pagamento) | Task Manager (task, usuário, categoria) |
| Arquivos analisados batem | 4 | 3 | 15 (do código original) |
| Relatório segue o template | sim | sim | sim |
| Arquivo e linha em cada finding | sim, conferi 6 citações no commit original | sim, 6 conferidas | sim, 7 conferidas |
| Ordenado de CRITICAL a LOW | sim | sim | sim |
| Pelo menos 5 findings | 22 | 20 | 21 |
| APIs deprecated | verificado, nenhuma | verificado, nenhuma | 2 encontradas |
| Pausa antes da Fase 3 | sim | sim | sim |
| Estrutura MVC | sim | sim | sim |
| Configuração extraída | `config/settings.py` | `src/config/index.js` | `config/settings.py` |
| Models abstraem os dados | sim | sim | sim |
| Views/rotas separadas | `views/` | `src/routes/` | `routes/` |
| Controllers com o fluxo | sim | sim | sim |
| Tratamento de erro central | sim | sim | sim |
| Entry point claro | `app.py` | `src/app.js` | `app.py` |
| Sobe sem erro | sim | sim | sim, sem DeprecationWarning |
| Endpoints originais respondem | 24/24 com o mesmo status do original (com token admin) | 7/7 com o mesmo status do original, 20 checkouts simultâneos consistentes, npm test 12/12 | 26/26 com o mesmo status do original |

### Logs

Usei os mesmos scripts de smoke (`validation/smoke_pN.sh`) no código original e no refatorado, subindo cada app pelo comando documentado. Ficam em `reports/logs/`:

- `baseline-project-N.txt`: app original;
- `after-project-N*.txt`, `iteration-2/` e `final-audit/after-project-N-admin.txt` / `-anon.txt`: app refatorada, com token admin e sem credencial (o estado final está em `round-9/`);
- `final-audit/concurrency-project-2.txt`: relatório depois de 20 checkouts simultâneos no P2;
- `run-project-N-phase1-2.txt`, `run-project-N-phase3.txt` e `iteration-2/`: saída completa da skill.

Boot do P1 refatorado (`PORT=5101 python app.py`):
```
INFO __main__: SERVIDOR INICIADO - rodando em http://127.0.0.1:5101
 * Debug mode: off
 * Running on http://127.0.0.1:5101
```
Boot do P2 refatorado (`PORT=3101 npm start`); antes o log mostrava o número inteiro do cartão e a chave do gateway:
```
[INFO] Frankenstein LMS rodando na porta 3101...
[INFO] Processando cartão final 4444
```

Com o header `X-Admin-Token`, as requisições do smoke dão o mesmo status e o mesmo corpo do original, exceto pelas correções de segurança (ver "Mudanças de contrato").

### Comportamento em cada stack

No P1, um monólito Flask, a skill criou a estrutura inteira. Como não havia `routes/`, chamou a camada de view de `views/`, e passou os models para os controllers dentro do `create_app()`.

No P2, em Express, a maior mudança foi sair dos callbacks para `async/await`. Checkout e pagamento rodam numa transação, e como o SQLite em memória só tem uma conexão, as consultas passam por um lock; testei com 20 checkouts simultâneos e as contagens bateram. A skill não inventou API deprecated onde não havia.

No P3, que já tinha camadas, a skill manteve `models/` e `routes/`, criou `controllers/`, `validators/` e `middlewares/`, e tirou as categorias de `report_routes.py`. Foi o único projeto com API deprecated de verdade, e o seed roda com `-W error::DeprecationWarning` sem erro.

## D) Como executar

### Pré-requisitos

- Claude Code instalado e logado (usei a versão 2.1.332);
- Python 3.10 ou mais novo (testei com 3.14) e Node.js 18 ou mais novo (testei com 23.11);
- dependências de cada projeto:

```bash
cd code-smells-project && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cd ..
cd task-manager-api && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cd ..
cd ecommerce-api-legacy && npm install && cd ..
```

### Rodar a skill

No modo interativo, a skill para no fim da Fase 2 e espera `y`:

```bash
cd code-smells-project && claude "/refactor-arch"
cd ../ecommerce-api-legacy && claude "/refactor-arch"
cd ../task-manager-api && claude "/refactor-arch"
```

Eu rodei em modo headless, com as Fases 1 e 2 limitadas a ferramentas de leitura, e confirmei a Fase 3 na mesma sessão:

```bash
cd code-smells-project
claude -p "/refactor-arch" --model sonnet --permission-mode dontAsk \
  --allowedTools "Read,Grep,Glob,Bash(grep *),Bash(find *),Bash(wc *),Bash(ls *),Bash(cat *),Bash(sed -n *),Bash(head *),Bash(xargs *)" \
  --output-format json > fase1-2.json
claude -p "y" --resume "$(jq -r .session_id fase1-2.json)" --model sonnet --permission-mode auto
```

### Validar

Cada app aceita `PORT`. As rotas protegidas aceitam o header `X-Admin-Token` com o valor de `ADMIN_TOKEN` ou `Authorization: Bearer <token>` devolvido pelo login. As variáveis estão no `.env.example` de cada projeto.

```bash
# Projeto 1 (padrão 5000). Apague o banco antes: o smoke termina chamando /admin/reset-db
(cd code-smells-project && rm -f loja.db && ADMIN_TOKEN=dev PORT=5101 .venv/bin/python app.py) &
TOKEN=dev bash validation/smoke_p1.sh http://localhost:5101

# Projeto 2 (padrão 3000)
(cd ecommerce-api-legacy && ADMIN_TOKEN=dev PORT=3101 node src/app.js) &
TOKEN=dev bash validation/smoke_p2.sh http://localhost:3101

# Projeto 3 (padrão 5000)
(cd task-manager-api && .venv/bin/python seed.py && ADMIN_TOKEN=dev PORT=5103 .venv/bin/python app.py) &
TOKEN=dev bash validation/smoke_p3.sh http://localhost:5103
```

Para parar, use `kill %1` (ou o número do job de cada servidor) ou `kill <PID>`. Não use `pkill`.

Cada linha da saída traz `STATUS MÉTODO ROTA` e, abaixo, o corpo. Para comparar com o original:

```bash
diff <(grep -E '^[0-9]{3} ' reports/logs/baseline-project-1.txt) \
     <(TOKEN=dev bash validation/smoke_p1.sh http://localhost:5101 | grep -E '^[0-9]{3} ')
```
