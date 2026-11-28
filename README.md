# Refatoração Arquitetural Automatizada — Skill `refactor-arch`

Entrega do desafio "Criação de Skills — Refatoração Arquitetural Automatizada" (enunciado no [repositório base](https://github.com/devfullcycle/mba-ia-refactor-projects-skill)).

A skill `refactor-arch` (Claude Code, `.claude/skills/refactor-arch/`) analisa uma codebase backend de qualquer stack, audita contra um catálogo de anti-patterns, gera um relatório por severidade, pede confirmação e então refatora para MVC validando que a aplicação continua funcionando.

| Projeto | Stack | Skill | Relatório |
|---|---|---|---|
| `code-smells-project/` | Python 3 + Flask 3.1 + sqlite3 | [`.claude/skills/refactor-arch/`](code-smells-project/.claude/skills/refactor-arch/SKILL.md) | [`reports/audit-project-1.md`](reports/audit-project-1.md) |
| `ecommerce-api-legacy/` | Node.js + Express 4 + sqlite3 | [`.claude/skills/refactor-arch/`](ecommerce-api-legacy/.claude/skills/refactor-arch/SKILL.md) | [`reports/audit-project-2.md`](reports/audit-project-2.md) |
| `task-manager-api/` | Python 3 + Flask 3.0 + Flask-SQLAlchemy | [`.claude/skills/refactor-arch/`](task-manager-api/.claude/skills/refactor-arch/SKILL.md) | [`reports/audit-project-3.md`](reports/audit-project-3.md) |

---

## A) Análise Manual

Feita lendo todo o código-fonte dos 3 projetos **antes** de escrever a skill, e conferida subindo as aplicações originais (baseline em [`reports/logs/`](reports/logs/)). Linhas referem-se ao código original (commit `6d1ce62`).

### Projeto 1 — `code-smells-project` (Python/Flask, API de e-commerce)

Monólito plano de 4 arquivos (`app.py`, `controllers.py`, `models.py`, `database.py`), sqlite3 puro, sem camadas reais.

| # | Severidade | Problema | Local | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | SQL Injection: todas as queries montadas por concatenação de strings | `models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155-166, 174, 188, 192, 279-281, 289-297` | Qualquer campo (login, busca, nome do produto) permite ler/alterar/apagar o banco. `POST /login` com `' OR '1'='1` autentica sem senha. |
| 2 | CRITICAL | Credenciais hardcoded e vazadas: `SECRET_KEY` fixa no código e devolvida por `/health` junto com `debug` e `db_path` | `app.py:7-8`, `controllers.py:285-290` | A chave que assina sessões fica no repositório e é exposta publicamente por um endpoint sem autenticação. |
| 3 | CRITICAL | Endpoints administrativos sem autenticação: `/admin/query` executa SQL arbitrário e `/admin/reset-db` apaga tudo | `app.py:47-78` | Backdoor: qualquer pessoa na rede executa `DROP TABLE` ou zera a base. |
| 4 | CRITICAL | Senhas em texto puro: gravadas, comparadas e devolvidas em `GET /usuarios` e `GET /usuarios/<id>` | `database.py:75-83`, `models.py:83, 99, 109-111, 126-129` | Vazamento direto de credenciais de todos os usuários. |
| 5 | HIGH | Sem separação de camadas: `models.py` mistura acesso a dados, regra de negócio (cálculo de pedido/estoque, faixas de desconto) e formatação; `controllers.py` faz validação, notificação e SQL direto (`health_check`); `app.py` tem rotas com SQL | `models.py:133-169, 235-273`, `controllers.py:188-220, 264-283`, `app.py:47-78` | Nenhuma regra é testável isoladamente; qualquer mudança atravessa os 3 arquivos. |
| 6 | HIGH | Estado global mutável: conexão sqlite única em variável global, compartilhada entre threads (`check_same_thread=False`) | `database.py:4-11` | Condições de corrida entre requisições e acoplamento de todo o código a um singleton. |
| 7 | HIGH | Criação de pedido sem transação/atomicidade e com checagem de estoque sujeita a corrida | `models.py:133-169` | Dois pedidos simultâneos podem vender o mesmo estoque; falha no meio deixa dados parciais. |
| 8 | MEDIUM | Queries N+1 na listagem de pedidos (1 query por pedido + 1 por item) | `models.py:171-233` | Listar 100 pedidos com 3 itens gera ~400 queries. |
| 9 | MEDIUM | Tratamento de erro genérico devolvendo `str(e)` ao cliente em todos os handlers, sem handler central | `controllers.py:10-12, 21-22, 60-62, …, 291-292` | Vaza detalhes internos (SQL, paths) e duplica o mesmo `try/except` 17 vezes. |
| 10 | MEDIUM | Validação duplicada e incompleta: create/update de produto repetem as mesmas regras; update não valida categoria nem tamanho do nome; tipos não são checados (`"preco": "abc"` → 500) | `controllers.py:24-96` | Regras divergem com o tempo e entradas inválidas viram erro 500. |
| 11 | MEDIUM | Mapeamento linha→dict copiado em 4 funções | `models.py:12-21, 31-40, 304-313` | Duplicação; alterar uma coluna exige editar vários lugares. |
| 12 | LOW | `print` no lugar de logging (inclusive "ENVIANDO EMAIL/SMS" simulados) | `controllers.py:8, 57, 106, 161, 179, 182, 208-210, 248-250` | Sem níveis, sem destino configurável; registra e-mails de usuários na saída. |
| 13 | LOW | Magic numbers/strings: faixas de desconto, lista de status e de categorias soltas no código | `models.py:256-262`, `controllers.py:52, 242` | Regras de negócio escondidas e repetidas. |
| 14 | LOW | Imports não usados e nomes ruins (`id` sombreando builtin, `cursor2/cursor3`) | `models.py:2, 24, 187-191`, `database.py:2` | Ruído e legibilidade. |

### Projeto 2 — `ecommerce-api-legacy` (Node.js/Express, LMS com checkout)

Três arquivos; `AppManager` é uma God Class com banco, schema, seed, rotas e regras de pagamento.

| # | Severidade | Problema | Local | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | Credenciais hardcoded: senha do banco, chave **live** do gateway de pagamento e usuário SMTP | `src/utils.js:1-7` | Segredos de produção versionados no Git. |
| 2 | CRITICAL | Dados sensíveis em log: número completo do cartão e chave do gateway impressos a cada checkout | `src/AppManager.js:45` | Violação de PCI-DSS; logs passam a conter dados de cartão. |
| 3 | CRITICAL | God Class: `AppManager` cria conexão, schema, seed, registra rotas e implementa checkout, relatório e exclusão | `src/AppManager.js:4-139` | Nada é testável ou reaproveitável; toda mudança toca a mesma classe. |
| 4 | CRITICAL | Hash de senha inseguro: `badCrypto` é base64 truncado em 10 chars (reversível, colisões triviais); senha default `"123456"` quando ausente | `src/utils.js:17-23`, `src/AppManager.js:68` | Senhas recuperáveis e contas criadas com senha conhecida. |
| 5 | HIGH | Checkout em "callback hell" sem transação: matrícula é gravada e, se o pagamento falhar depois, fica órfã | `src/AppManager.js:37-77` | Inconsistência de dados financeiros; fluxo ilegível. |
| 6 | HIGH | Estado global mutável exportado (`globalCache`, `totalRevenue`) | `src/utils.js:9-15, 25` | Cache que cresce sem limite e estado compartilhado entre requisições. |
| 7 | HIGH | Endpoints administrativos sem autenticação (relatório financeiro e exclusão de usuário) | `src/AppManager.js:80, 131` | Qualquer cliente lê faturamento ou apaga usuários. |
| 8 | MEDIUM | N+1 no relatório financeiro: 1 query por curso, por matrícula, por usuário e por pagamento | `src/AppManager.js:83-128` | Crescimento linear de queries e contadores manuais frágeis. |
| 9 | MEDIUM | Erros ignorados nos callbacks (`err` não verificado; `enrollments.length` quebra se a query falhar) e exclusão que deixa matrículas/pagamentos órfãos | `src/AppManager.js:57, 92-93, 104-106, 133-136` | Crash do processo ou dados inconsistentes silenciosos. |
| 10 | MEDIUM | Validação de entrada ausente (e-mail, cartão, tipo de `c_id`) e respostas de erro em texto puro inconsistentes | `src/AppManager.js:29-35` | Dados inválidos chegam ao banco; clientes não conseguem tratar erros. |
| 11 | LOW | Nomes crípticos (`u, e, p, cid, cc`, campos `usr/eml/pwd`) | `src/AppManager.js:29-33` | Dificulta leitura e manutenção. |
| 12 | LOW | Magic values: regra "cartão começa com 4 = aprovado", `10000` iterações, status `'PAID'`/`'DENIED'` soltos | `src/AppManager.js:46`, `src/utils.js:19` | Regras de negócio escondidas. |
| 13 | LOW | Import não usado (`totalRevenue`) e `console.log` como logging | `src/AppManager.js:2, 45`, `src/utils.js:13` | Código morto e logs sem nível. |

### Projeto 3 — `task-manager-api` (Python/Flask + SQLAlchemy, Task Manager)

Já tem `models/`, `routes/`, `services/`, `utils/`, mas as rotas concentram toda a regra de negócio e há falhas de segurança.

| # | Severidade | Problema | Local | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | Credenciais hardcoded: `SECRET_KEY` e usuário/senha SMTP no código | `app.py:13`, `services/notification_service.py:7-10` | Segredos versionados. |
| 2 | CRITICAL | Hash de senha com MD5 sem salt | `models/user.py:27-32` | MD5 é quebrado por rainbow tables em segundos. |
| 3 | CRITICAL | Hash da senha exposto: `User.to_dict()` inclui `password` e é devolvido em `GET /users/<id>`, `POST/PUT /users` e `/login` | `models/user.py:16-25`, `routes/user_routes.py:33, 85, 129, 209` | Vaza o hash de todos os usuários. |
| 4 | HIGH | Token falso e ausência de autorização: login devolve `'fake-jwt-token-' + id`; qualquer um cria usuário `admin` ou apaga usuários | `routes/user_routes.py:210, 52, 71, 134-151` | Autenticação inexistente na prática; escalonamento de privilégio trivial. |
| 5 | HIGH | Regra de negócio nas rotas (fat controllers): validação, cálculo de atraso, estatísticas e relatórios dentro dos blueprints; `services/` quase vazio e `process_task_data` nunca usado | `routes/task_routes.py:85-223`, `routes/report_routes.py:12-155`, `utils/helpers.py:57-108` | A "separação de camadas" é só de pastas; nada é testável fora do Flask. |
| 6 | HIGH | `debug=True` com `host='0.0.0.0'` no entry point | `app.py:34` | Debugger do Werkzeug exposto na rede permite execução remota de código. |
| 7 | MEDIUM | Queries N+1: `User.query.get`/`Category.query.get` por task, `Task.query` por usuário e por categoria, `len(u.tasks)` lazy | `routes/task_routes.py:41-57`, `routes/report_routes.py:53-68, 159-164`, `routes/user_routes.py:22` | Listagens degradam linearmente com o volume. |
| 8 | MEDIUM | Lógica de "task atrasada" duplicada em 6 lugares embora `Task.is_overdue()` exista; validações de status/prioridade repetidas | `routes/task_routes.py:30-39, 71-80, 283-287`, `routes/user_routes.py:171-180`, `routes/report_routes.py:33-43, 132-135` | Regras divergem; correções precisam ser feitas várias vezes. |
| 9 | MEDIUM | APIs deprecated: `datetime.utcnow()` (deprecated no Python 3.12+, warning visível no boot) e `Query.get()` (legado no SQLAlchemy 2.0) | `models/task.py:15-16`, `models/user.py:14`, `routes/*.py` (ex.: `task_routes.py:42, 67`) | Vão quebrar em versões futuras; já geram `DeprecationWarning`. |
| 10 | MEDIUM | `except:` nu engolindo erros e validação de tipo ausente (`priority: "alta"` → 500) | `routes/task_routes.py:62, 113, 137, 204, 236`, `routes/report_routes.py:186, 207, 221`, `utils/helpers.py:46, 49, 88` | Esconde bugs (até `KeyboardInterrupt`) e transforma entrada inválida em 500. |
| 11 | MEDIUM | Responsabilidade fora do lugar: CRUD de categorias dentro de `report_routes.py` | `routes/report_routes.py:157-223` | Quebra a organização por domínio. |
| 12 | LOW | Imports não usados | `app.py:7`, `routes/task_routes.py:7`, `routes/user_routes.py:6`, `routes/report_routes.py:8`, `utils/helpers.py:3-7` | Ruído. |
| 13 | LOW | Magic strings/numbers: listas de status/roles e limites repetidos apesar de constantes existirem em `helpers.py:110-116` | `routes/task_routes.py:110, 177`, `routes/user_routes.py:64, 71, 120` | Constantes declaradas e ignoradas. |
| 14 | LOW | `print` como logging e booleanos verbosos (`if x: return True else: return False`) | `routes/*.py`, `models/task.py:38-60`, `models/user.py:34-38` | Legibilidade e observabilidade. |

---

## B) Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                          # orquestração das 3 fases (110 linhas)
└── references/
    ├── project-analysis.md           # Fase 1: heurísticas de linguagem, framework, banco, entry point, rotas, domínio
    ├── anti-patterns-catalog.md      # Fase 2: 25 anti-patterns com sinais de detecção e severidade
    ├── audit-report-template.md      # Fase 2: formato exato do relatório + exemplo preenchido
    ├── mvc-guidelines.md             # Fase 3: camadas, regra de dependência, árvores-alvo por stack
    ├── refactoring-playbook.md       # Fase 3: 16 transformações com código antes/depois (Python e JS)
    └── validation-procedure.md       # Fase 3: baseline, porta livre, prontidão, diff, re-scan, limpeza
```

| Área exigida | Arquivo |
|---|---|
| Análise de projeto | `references/project-analysis.md` |
| Catálogo de anti-patterns | `references/anti-patterns-catalog.md` |
| Template de relatório | `references/audit-report-template.md` |
| Guidelines de arquitetura MVC | `references/mvc-guidelines.md` |
| Playbook de refatoração | `references/refactoring-playbook.md` |
| (extra) Validação | `references/validation-procedure.md` |

### Decisões de design

- **O SKILL.md só orquestra.** Ele define as fases, as regras de segurança e os formatos de saída. Também diz quando ler cada referência: análise no início da Fase 1, catálogo e template na Fase 2, guidelines, playbook e validação na Fase 3. É o padrão de *progressive disclosure* da [documentação de Skills](https://code.claude.com/docs/en/skills), que recomenda SKILL.md com menos de 500 linhas e o material detalhado em arquivos separados.
- **Frontmatter mínimo:** `name: refactor-arch`, `description` e `disable-model-invocation: true`. A skill reescreve código, então só roda quando o usuário digita `/refactor-arch`; o modelo nunca a dispara sozinho.
- **Fases 1 e 2 são somente leitura.** A regra está escrita na skill e foi garantida na execução: as Fases 1-2 rodaram com `--permission-mode dontAsk` e só ferramentas de leitura liberadas. A Fase 2 termina com `Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]` e encerra o turno. Qualquer resposta que não seja `y/yes/s/sim` encerra sem mudanças.
- **Contrato de comportamento na Fase 3.** Rotas, métodos, nomes de campos, envelope de resposta, status HTTP e comandos de execução (`python app.py`, `python seed.py`, `npm start`) são preservados. Desvios só por segurança, e cada um aparece em "Intentional Behavior Changes". Exemplos: parar de devolver senha, proteger `/admin` com token, hash de senha com migração do formato legado para os logins do seed continuarem funcionando.
- **Sem dependências novas.** O playbook usa o que já vem com a stack: `werkzeug.security` e `itsdangerous` (dependências do Flask), `node:crypto` (`scrypt` + `timingSafeEqual`).
- **A validação não aceita "parece que funciona".** O baseline da app original é capturado depois do "y" e antes de qualquer edição. A app refatorada roda com o mesmo smoke e os status e corpos são comparados. A prontidão é verificada por PID vivo + linha de startup da própria app + resposta esperada. Isso veio de um problema real: nesta máquina as portas 5000 e 5055 já eram usadas por outro servidor Express, e um teste ingênuo dava "200 OK" falso.

### Anti-patterns do catálogo (25)

| Severidade | IDs | Por quê |
|---|---|---|
| CRITICAL | AP-01 credenciais hardcoded · AP-02 SQL injection · AP-03 God class/module · AP-04 armazenamento inseguro de senha · AP-05 exposição de dados sensíveis · AP-06 endpoints admin/destrutivos sem auth ou execução arbitrária de SQL | Os 3 projetos têm pelo menos 3 desses. São os casos que a escala do desafio chama de CRITICAL (segurança e separação de responsabilidades). |
| HIGH | AP-07 regra de negócio na rota/controller · AP-08 estado global mutável · AP-09 acoplamento sem DI · AP-10 escrita multi-etapa sem transação / callback hell · AP-11 config de runtime insegura (`debug=True`, `0.0.0.0`) · AP-12 token falso / falta de autorização | Violações de MVC/SOLID que encontrei na análise manual: rotas gordas no P3, `AppManager` e cache global no P2, conexão global no P1. |
| MEDIUM | AP-13 N+1 · AP-14 duplicação · AP-15 validação ausente · AP-16 exceções genéricas / sem handler central · **AP-17 APIs deprecated** · AP-18 dados órfãos · AP-19 responsabilidade fora do lugar · AP-20 falta de paginação | Performance e padronização. O AP-17 tem uma tabela "deprecated → substituto moderno" para Python, SQLAlchemy, Flask, Node, Express, Mongoose e Sequelize, e exige confirmar a versão no manifest. |
| LOW | AP-21 print/console.log · AP-22 magic numbers · AP-23 nomes ruins · AP-24 imports/código morto · AP-25 booleanos verbosos / aninhamento | Legibilidade. |

Cada entrada tem sinais de detecção concretos (regex para `grep -rnE` por stack), motivo e a transformação T-xx do playbook que a corrige. O playbook tem 16 transformações (T-01 a T-16); 12 delas têm exemplo antes/depois em Python e em JavaScript.

### Como garanti que é agnóstica de tecnologia

- As heurísticas da Fase 1 cobrem manifests e frameworks de Python, Node, Go, Java, Ruby, PHP, .NET e Rust. A Fase 1 extrai rotas por framework (decorators, `add_url_rule`, `app.get`, routers).
- Os sinais do catálogo vêm em três colunas: Python, JS/TS e regex genérico. Os anti-patterns sem sinal confiável (God class, duplicação, responsabilidade fora do lugar) são marcados como *read-only signal* e exigem leitura de todos os arquivos.
- As guidelines MVC têm árvores-alvo para Flask e Express e uma tabela de mapeamento para Django, FastAPI, Spring, Rails, Laravel e Go. Há uma regra explícita para projetos já organizados: manter as camadas boas e os nomes (`routes/` continua sendo a View), acrescentar o que falta e afinar as rotas.
- Nenhuma regra usa nomes destes repositórios. Rodei `grep` por `produtos`, `AppManager`, `loja.db`, `task_routes`, `usr`/`eml` e não há ocorrências; os exemplos usam um domínio genérico (Product/Order/User).
- A mesma pasta, byte a byte (`diff -r`), foi usada nos 3 projetos.

### Desafios e como resolvi

| Desafio | Solução |
|---|---|
| Portas 5000/5055 ocupadas por outro servidor na máquina: o teste batia no servidor errado e "passava" | A validação escolhe uma porta livre, sobe com `PORT=<porta>` e só considera pronto com PID vivo + log de startup da própria app + resposta esperada. As apps refatoradas aceitam `PORT` (padrão original mantido). |
| `kill` no PID do `npm start` deixa o `node` filho vivo | O procedimento manda matar os filhos por PID (`pgrep -P`), nunca `pkill -f` (que pode atingir o shell e outros servidores do usuário). |
| Corrigir hash de senha sem quebrar os logins do seed | Migração de hash legado no playbook (T-04): verifica o formato antigo e, se bater, regrava no formato novo. No P3 foi testado com uma linha MD5. |
| Garantir que a Fase 2 não modifica nada | Instrução explícita na skill + execução headless com só ferramentas de leitura. A confirmação "y" foi enviada na mesma sessão (`claude -p "y" --resume <id>`). |
| Handler genérico do Flask transformando 404 em 500 | O playbook (T-07) passa `HTTPException` adiante antes do handler genérico. |
| Projeto 3 já tinha camadas | As guidelines dizem "keep, add, thin, realign". A skill manteve `models/` e `routes/`, criou `controllers/`, `config/`, `validators/` e `middlewares/`, e moveu `/categories` para módulo próprio em vez de achatar tudo. |

---

## C) Resultados

### Resumo dos relatórios

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | Deprecated | Relatório |
|---|---|---|---|---|---|---|---|
| 1 — code-smells-project | 5 | 6 | 7 | 4 | **22** | none found | [audit-project-1.md](reports/audit-project-1.md) |
| 2 — ecommerce-api-legacy | 5 | 6 | 5 | 4 | **20** | none found | [audit-project-2.md](reports/audit-project-2.md) |
| 3 — task-manager-api | 4 | 3 | 9 | 5 | **21** | 2 found (`datetime.utcnow()`, `Query.get()`) | [audit-project-3.md](reports/audit-project-3.md) |

Cobertura da Análise Manual pelos relatórios da skill: P1 14/14 itens (o mínimo exigido era 5), P2 13/13, P3 14/14. Os itens têm IDs e agrupamentos diferentes: por exemplo, o meu "sem separação de camadas" do P1 aparece como AP-07 + AP-19 na skill.

### Antes / depois

**Projeto 1 — code-smells-project** (4 arquivos → MVC por domínio)
```
ANTES                         DEPOIS
app.py        (rotas+SQL)     app.py                 # composition root: create_app(); `python app.py`
controllers.py                config/settings.py     # env: SECRET_KEY, PORT, HOST, ADMIN_TOKEN, CORS…
models.py     (SQL+regras)    database/connection.py # conexão por request (flask.g), schema + seed
database.py   (global)        models/        product · user · order · system   (único lugar com SQL, parametrizado)
requirements.txt              controllers/   product · user · order · system   (casos de uso, erros tipados)
                              views/         product · user · order · system   (Blueprints)
                              validators/    common · product · order
                              middlewares/   error_handler · auth (X-Admin-Token)
                              utils/security.py · constants.py · errors.py · .env.example
```

**Projeto 2 — ecommerce-api-legacy** (God class → camadas)
```
ANTES                         DEPOIS
src/app.js                    src/app.js            # launcher: config → DB → createApp → listen (`npm start`)
src/AppManager.js (tudo)      src/createApp.js      # composition root
src/utils.js (segredos,       src/config/ · src/database/ (run/get/all/transaction, FKs, seed)
  cache global, badCrypto)    src/models/      user · course · enrollment · payment · auditLog
                              src/controllers/ checkout · report · user
                              src/routes/      checkout · admin · user · index
                              src/services/paymentGateway.service.js
                              src/middlewares/ errorHandler (+asyncHandler) · auth
                              src/validators/ · src/utils/ (logger, password scrypt) · constants.js · errors.js
```

**Projeto 3 — task-manager-api** (camadas parciais → MVC completo)
```
ANTES                         DEPOIS
app.py                        app.py                 # create_app(); `python app.py` e `from app import app, db` (seed) mantidos
database.py                   config/settings.py · database/connection.py
models/ task·user·category    models/ task·user·category·base    (+ regras de dados: is_overdue, hash)
routes/ task·user·report      routes/ task·user·category·report·system   (finos: parse → controller → JSON)
  (regras de negócio aqui;    controllers/ task·user·category·report     (NOVO: casos de uso)
   categories em report)      validators/ common·task·user               (NOVO)
services/notification (morto) middlewares/ error_handler·auth            (NOVO)
utils/helpers (regra+morto)   utils/ helpers(puro)·dates·pagination·tokens · constants.py · errors.py
seed.py                       seed.py (hash novo)
```

### Checklist de validação

| Item | P1 | P2 | P3 |
|---|---|---|---|
| **Fase 1:** Linguagem detectada corretamente | ✅ Python | ✅ JavaScript (Node.js) | ✅ Python |
| Framework detectado corretamente | ✅ Flask 3.1.1 | ✅ Express ^4.18.2 | ✅ Flask 3.0.0 |
| Domínio descrito corretamente | ✅ E-commerce (Produto, Usuário, Pedido) | ✅ LMS/checkout (User, Course, Enrollment, Payment) | ✅ Task Manager (Task, User, Category) |
| Nº de arquivos condiz com a realidade | ✅ 4 | ✅ 3 | ✅ 15 `.py` |
| **Fase 2:** Relatório segue o template | ✅ | ✅ | ✅ |
| Cada finding tem arquivo e linhas exatos | ✅ (6 citações conferidas no commit original) | ✅ (6 conferidas) | ✅ (7 conferidas) |
| Ordenado CRITICAL → LOW | ✅ | ✅ | ✅ |
| Mínimo de 5 findings | ✅ 22 | ✅ 20 | ✅ 21 |
| APIs deprecated (se aplicável) | ✅ checado: nenhuma | ✅ checado: nenhuma | ✅ 2 encontradas |
| Pausa e pede confirmação antes da Fase 3 | ✅ | ✅ | ✅ |
| **Fase 3:** Estrutura segue MVC | ✅ | ✅ | ✅ |
| Config extraída (sem hardcoded) | ✅ `config/settings.py` | ✅ `src/config/index.js` | ✅ `config/settings.py` |
| Models abstraem dados | ✅ | ✅ | ✅ |
| Views/Routes separadas | ✅ `views/` | ✅ `src/routes/` | ✅ `routes/` (finos) |
| Controllers concentram o fluxo | ✅ | ✅ | ✅ |
| Error handling centralizado | ✅ | ✅ | ✅ |
| Entry point claro | ✅ `app.py` | ✅ `src/app.js` | ✅ `app.py` |
| Aplicação inicia sem erros | ✅ | ✅ | ✅ (sem `DeprecationWarning`) |
| Endpoints originais respondem | ✅ 24/24 status iguais ao baseline com token admin | ✅ 7/7 | ✅ 26/26 |

### Logs das aplicações rodando após a refatoração

Validação independente da feita pela skill: os mesmos smoke scripts ([`validation/`](validation/)) rodaram contra o código original (commit `6d1ce62`) e o refatorado, iniciado pelo comando documentado. Arquivos em [`reports/logs/`](reports/logs/):

- `baseline-project-N.txt`: app original
- `after-project-N.txt`: refatorada, sem `ADMIN_TOKEN`
- `after-project-N-with-admin-token.txt`: refatorada, com `ADMIN_TOKEN`
- `run-project-N-phase1-2.txt` e `run-project-N-phase3.txt`: saída completa da skill

Conferência das citações: `git show 6d1ce62:<arquivo> | sed -n '<linha>p'`, com 19 citações dos 3 relatórios (ex.: `models.py:110`, `AppManager.js:45`, `user_routes.py:210`). Todas batem com a linha citada.

Boot do Projeto 1 refatorado (`PORT=5101 python app.py`):
```
2026-11-28 17:30:29,867 INFO __main__: SERVIDOR INICIADO - rodando em http://127.0.0.1:5101
 * Serving Flask app 'app'
 * Debug mode: off
 * Running on http://127.0.0.1:5101
```
Boot do Projeto 2 refatorado (`PORT=3101 npm start`):
```
[WARN] ADMIN_TOKEN não definido: endpoints administrativos desabilitados
[INFO] Frankenstein LMS rodando na porta 3101...
[INFO] Processando cartão final 4444          # antes: número completo do cartão + chave live do gateway
```

Diferenças em relação ao baseline (todas intencionais, de segurança):

| Projeto | Sem token | Com token |
|---|---|---|
| P1 | `/admin/query` e `/admin/reset-db` → 403; `senha` sai de `/usuarios`; `secret_key`/`db_path`/`debug` saem de `/health` | status 100% iguais; só os campos sensíveis removidos |
| P2 | `/api/admin/financial-report` e `DELETE /api/users/:id` → 403 | status 100% iguais. O relatório tem ordem determinística, e o DELETE apaga em cascata (não aparece mais `"Unknown"`). Checkout com e-mail existente e senha errada → 401. |
| P3 | `PUT/DELETE /users/<id>` e `DELETE /categories/<id>` → 403 | status e corpos 100% iguais, exceto `password` (removido) e o valor do `token` (agora assinado) |

### Observações sobre stacks diferentes

- **Flask monolítico (P1):** a skill criou a estrutura completa e escolheu `views/`, porque o projeto não tinha `routes/`. Também injetou models nos controllers via `create_app()`. Ela não usou o rótulo AP-03 (God Module) para o P1; registrou o problema como AP-07, AP-09 e AP-19. É uma escolha defensável, já que o código está em 4 arquivos, e não em um.
- **Express com callbacks (P2):** a maior mudança foi de paradigma. Os callbacks viraram `async/await` com wrapper promisificado do `sqlite3`, e checkout e pagamento passaram a rodar dentro de uma transação. A skill não inventou API deprecated onde não havia.
- **Flask parcialmente organizado (P3):** a skill seguiu a regra "keep, add, thin, realign". Manteve `routes/` como camada View, criou `controllers/`, separou categorias e removeu `NotificationService`, que era código morto com credenciais SMTP. É o único projeto com deprecated real (`utcnow`, `Query.get`), e o seed passou com `-W error::DeprecationWarning`.
- **Itens deixados de lado de propósito, para não quebrar o contrato:** paginação obrigatória (no P2 e no P3 ficou opcional), autorização por usuário nas rotas não-admin e, no P1 e no P3, cascata de integridade referencial. Todos aparecem como "não resolvidos" na saída da Fase 3.

---

## D) Como Executar

### Pré-requisitos

- [Claude Code](https://code.claude.com/docs/en) instalado e autenticado (usado: 2.1.332)
- Python 3.10+ (testado com 3.14) e Node.js 18+ (testado com 23.11)
- Dependências de cada projeto:
  ```bash
  cd code-smells-project && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cd ..
  cd task-manager-api    && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cd ..
  cd ecommerce-api-legacy && npm install && cd ..
  ```

### Executar a skill

Interativo (a skill pausa no fim da Fase 2 e espera `y`):
```bash
cd code-smells-project   && claude "/refactor-arch"
cd ../ecommerce-api-legacy && claude "/refactor-arch"
cd ../task-manager-api     && claude "/refactor-arch"
```

Headless, como foi executado nesta entrega (Fases 1-2 só com ferramentas de leitura; a Fase 3 continua a mesma sessão):
```bash
cd code-smells-project
claude -p "/refactor-arch" --model sonnet --permission-mode dontAsk \
  --allowedTools "Read,Grep,Glob,Bash(grep *),Bash(find *),Bash(wc *),Bash(ls *),Bash(cat *),Bash(sed -n *),Bash(head *),Bash(xargs *)" \
  --output-format json > phase1-2.json                     # imprime as Fases 1-2 e para na pergunta [y/n]
claude -p "y" --resume "$(jq -r .session_id phase1-2.json)" --model sonnet --permission-mode auto
```

### Validar a refatoração

```bash
# Projeto 1 (porta livre qualquer; o padrão continua 5000)
cd code-smells-project && rm -f loja.db && ADMIN_TOKEN=dev PORT=5101 .venv/bin/python app.py &   # banco limpo: o smoke termina com /admin/reset-db
TOKEN=dev bash ../validation/smoke_p1.sh http://localhost:5101

# Projeto 2 (padrão 3000)
cd ecommerce-api-legacy && ADMIN_TOKEN=dev PORT=3101 node src/app.js &
TOKEN=dev bash ../validation/smoke_p2.sh http://localhost:3101

# Projeto 3 (padrão 5000)
cd task-manager-api && .venv/bin/python seed.py && ADMIN_TOKEN=dev PORT=5103 .venv/bin/python app.py &
TOKEN=dev bash ../validation/smoke_p3.sh http://localhost:5103
```
Cada linha da saída é `STATUS MÉTODO ROTA` seguida do corpo. Compare com `reports/logs/baseline-project-N.txt`:
```bash
diff <(grep -E '^[0-9]{3} ' reports/logs/baseline-project-1.txt) <(TOKEN=dev bash validation/smoke_p1.sh http://localhost:5101 | grep -E '^[0-9]{3} ')
```
Endpoints admin (`/admin/*` no P1, `/api/admin/*` e `DELETE /api/users/:id` no P2, `PUT/DELETE /users/<id>` e `DELETE /categories/<id>` no P3) exigem o header `X-Admin-Token` com o valor de `ADMIN_TOKEN`. Variáveis disponíveis: `.env.example` de cada projeto.
