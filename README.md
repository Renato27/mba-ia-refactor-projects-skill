# Refatoração Arquitetural Automatizada — Skill `refactor-arch`

Entrega do desafio "Criação de Skills — Refatoração Arquitetural Automatizada" (enunciado completo em [`PROMPT.md`](PROMPT.md)).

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

<!-- SECTIONS B, C, D: preenchidas após a execução da skill -->
