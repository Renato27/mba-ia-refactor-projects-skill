# Relatório de auditoria: task-manager-api

Saída da Fase 2 da skill `/refactor-arch` (Claude Code, modelo Sonnet), executada em `task-manager-api/` antes de qualquer modificação. Log completo: [`logs/run-project-3-phase1-2.txt`](logs/run-project-3-phase1-2.txt).

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   15 analyzed | ~1158 lines of code

## Summary
CRITICAL: 4 | HIGH: 3 | MEDIUM: 9 | LOW: 5
Deprecated APIs: 2 found

## Findings

### [CRITICAL] Hardcoded Credentials (AP-01)
File: app.py:13, services/notification_service.py:9-10
Description: `app.config['SECRET_KEY']` recebe um literal fixo no código. `NotificationService.__init__` grava `email_user` e `email_password` (senha SMTP) como literais.
Impact: Quem tiver acesso ao repositório consegue forjar sessões e usar a conta SMTP. Remover a linha depois não revoga o segredo que já está no histórico do git.
Recommendation: Criar um módulo `config` que leia `SECRET_KEY` e as credenciais SMTP de variáveis de ambiente (T-01).

### [CRITICAL] Insecure Password Storage (AP-04)
File: models/user.py:27-32, seed.py:19,26,33
Description: `set_password` e `check_password` usam `hashlib.md5` sem salt. O seed cria senhas triviais ('1234', 'abcd', 'pass'), e o mínimo aceito é 4 caracteres (`routes/user_routes.py:64,115`).
Impact: MD5 sem salt é quebrado em segundos por rainbow table. Um vazamento do banco expõe todas as senhas.
Recommendation: Trocar por hash com salt (`werkzeug.security`, já vem com o Flask). Aceitar o MD5 legado no login e migrar o hash para o novo formato (T-04).

### [CRITICAL] Sensitive Data Exposure (AP-05)
File: models/user.py:16-25, routes/user_routes.py:33,85-86,129,209
Description: `User.to_dict()` inclui `'password'` (o hash). `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login` devolvem esse dict.
Impact: Cada resposta vaza o hash MD5 da senha, que é trivial de reverter.
Recommendation: Remover `password` da serialização pública (T-05). É uma mudança intencional de comportamento.

### [CRITICAL] Unauthenticated Destructive/Admin Endpoints (AP-06)
File: routes/user_routes.py:92-132, routes/user_routes.py:134-151, routes/report_routes.py:211-223
Description: Nenhuma rota exige autenticação. `PUT /users/<id>` altera `role`, `active` e senha de qualquer usuário. `DELETE /users/<id>` apaga o usuário e todas as tasks dele. `DELETE /categories/<id>` apaga categorias.
Impact: Qualquer chamador anônimo vira admin (`role='admin'`), troca a senha de outra pessoa ou apaga dados.
Recommendation: Proteger as rotas destrutivas e administrativas com um token vindo da config (T-06).

### [HIGH] Business Logic in Controllers (AP-07)
File: routes/task_routes.py:12-63,85-154,156-223,273-299, routes/user_routes.py:42-90,92-132,153-183, routes/report_routes.py:12-101,103-155,157-165
Description: Os handlers validam, calculam `overdue`, agregam estatísticas e usam `db.session`/`Model.query` diretamente. `summary_report` tem cerca de 90 linhas e `create_task` cerca de 70.
Impact: As regras não podem ser reutilizadas nem testadas sem HTTP, e estão copiadas em várias rotas.
Recommendation: Criar controllers/services que recebam os dados e devolvam o resultado. As rotas só mapeiam request e response (T-03, T-15).

### [HIGH] Insecure Runtime Configuration (AP-11)
File: app.py:11,15,34
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` tem debug ligado, bind em todas as interfaces e porta fixa. `CORS(app)` não define origens. A URI do banco (`sqlite:///tasks.db`) está fixa no código.
Impact: O debugger do Werkzeug permite execução remota de código. O CORS aberto facilita abuso cross-site.
Recommendation: Ler debug, host, porta (`PORT`), URI do banco e origens do CORS da config (T-01, T-15).

### [HIGH] Fake/Forgeable Auth Tokens and Missing Authorization (AP-12)
File: routes/user_routes.py:207-211, routes/task_routes.py:105
Description: `/login` devolve `'token': 'fake-jwt-token-' + str(user.id)`, que é previsível e nunca é verificado por nenhuma rota. Em `create_task`, o `user_id` vem do body e não de uma identidade autenticada.
Impact: O token é inútil e dá falsa sensação de segurança. Qualquer pessoa pode se passar por qualquer usuário.
Recommendation: Emitir token assinado (`itsdangerous`, que vem com o Flask) e verificá-lo em um decorator/middleware de autorização (T-06, T-04).

### [MEDIUM] N+1 Queries (AP-13)
File: routes/task_routes.py:41-57, routes/user_routes.py:22, routes/report_routes.py:55-56,163
Description: `get_tasks` faz `User.query.get` e `Category.query.get` para cada task. `get_users` acessa `len(u.tasks)` (lazy load) por usuário. `summary_report` consulta as tasks de cada usuário. `get_categories` faz um `count()` por categoria.
Impact: São 1+N consultas, e a latência cresce com o volume de dados.
Recommendation: Usar join/`joinedload` ou uma query agregada com `GROUP BY` (T-08).

### [MEDIUM] Duplicated Logic (AP-14)
File: routes/task_routes.py:17-39,71-80,283-287, routes/user_routes.py:162-180, routes/report_routes.py:34-43,132-135, models/task.py:23-36,38-60
Description: A regra de `overdue` (data vencida e status diferente de done/cancelled) aparece 6 vezes inline, além de `Task.is_overdue`. A serialização de task é copiada em `get_tasks` e `get_user_tasks` apesar de existir `to_dict`. A lista de status está repetida em `task_routes.py:110,177`, `models/task.py:39` e `utils/helpers.py:75,110`. O regex de e-mail está em `user_routes.py:61,106` e `helpers.py:21`. A lista de roles está em `user_routes.py:71,120` e `helpers.py:111`. A conta de `completion_rate` está em `task_routes.py:296` e `report_routes.py:67,151`.
Impact: Uma correção entra em uma cópia e as outras ficam com o comportamento antigo.
Recommendation: Centralizar em um único lugar (método do model, constantes e serializer) e reutilizar (T-11).

### [MEDIUM] Missing Input Validation (AP-15)
File: routes/task_routes.py:113,167,182,261,264, routes/user_routes.py:106,115,125, routes/report_routes.py:134-138,173-180,196-202
Description: `priority < 1` com valor não numérico levanta `TypeError`. `int(priority)` e `int(user_id)` em `/tasks/search` não têm try. `len(data['title'])` e `re.match` aceitam tipos não string. `active` não é validado. `update_category` usa `'name' in data` quando `data` pode ser `None`. Categoria não valida nome nem cor.
Impact: Entrada inválida gera 500 ou grava dado corrompido.
Recommendation: Validar tipo, faixa e formato na borda, devolvendo 400 (T-11).

### [MEDIUM] Broad Exception Handling / No Central Error Handler (AP-16)
File: routes/task_routes.py:62,137,204,236, routes/user_routes.py:130,149, routes/report_routes.py:186,207,221, utils/helpers.py:46,48,88, services/notification_service.py:23-25
Description: Há `except:` sem tipo em vários pontos e `except Exception` com `print(str(e))`. Não existe `register_error_handler` nem `@app.errorhandler`. Cada rota repete o mesmo `try/except` com `rollback`.
Impact: Falhas ficam escondidas, e o formato de erro varia entre rotas.
Recommendation: Criar uma exceção de domínio e um handler central de erros (T-07).

### [MEDIUM] Deprecated APIs: `datetime.utcnow()` (AP-17)
File: models/category.py:11, models/user.py:14, models/task.py:15,16,52, routes/task_routes.py:31,72,215,285, routes/user_routes.py:172, routes/report_routes.py:35,42,45,71,133, utils/helpers.py:38, services/notification_service.py:35, seed.py:66,67,69,70,74
Description: `datetime.utcnow()` está deprecated desde o Python 3.12, e o ambiente usa 3.14. Também aparece como `default=datetime.utcnow` nas colunas dos models.
Impact: Gera `DeprecationWarning` e datetimes sem timezone, e pode quebrar em upgrades.
Recommendation: Usar `datetime.now(timezone.utc)`. Manter datetimes naive onde o formato `str()` das respostas depende disso (T-12).

### [MEDIUM] Deprecated APIs: `Model.query.get()` (AP-17)
File: routes/task_routes.py:42,51,67,117,122,158,188,195,227, routes/user_routes.py:29,94,136,155, routes/report_routes.py:105,192,213
Description: `Query.get()` é legado no SQLAlchemy 2.0, que o flask-sqlalchemy 3.1.1 usa. A versão exata do SQLAlchemy instalada não está declarada no manifest, então a deprecation vem da tabela do catálogo e não foi conferida na documentação do SQLAlchemy.
Impact: O método pode ser removido em upgrades futuros.
Recommendation: Trocar por `db.session.get(Model, id)` (T-12).

### [MEDIUM] Orphaned Data / Missing Referential Integrity (AP-18)
File: routes/report_routes.py:211-223, routes/user_routes.py:140-145, models/task.py:13-14,20-21
Description: `delete_category` apaga a categoria e deixa `tasks.category_id` apontando para um id inexistente. `delete_user` apaga as tasks manualmente, enquanto `delete_category` não trata os filhos. Os relationships não têm `cascade`, e o SQLite não ativa `PRAGMA foreign_keys`.
Impact: Tasks ficam com `category_id` inválido, e `category_name` vira `None` sem aviso.
Recommendation: Padronizar o tratamento dos filhos no model ou service (T-16). O comportamento atual deve ser preservado, sem mudar contrato.

### [MEDIUM] Misplaced Responsibility (AP-19)
File: routes/report_routes.py:157-223, utils/helpers.py:57-108
Description: Os endpoints CRUD de `/categories` ficam em `report_routes.py`, que trata de relatórios. `utils/helpers.py` guarda a regra de negócio `process_task_data` (validação de task).
Impact: É difícil achar o código, e as camadas se misturam.
Recommendation: Criar rotas e controller de categorias próprios e mover as regras para a camada de domínio (T-03).

### [MEDIUM] Missing Pagination on List Endpoints (AP-20)
File: routes/task_routes.py:14,266, routes/user_routes.py:12, routes/report_routes.py:159
Description: `GET /tasks`, `/tasks/search`, `/users` e `/categories` devolvem a tabela inteira com `.all()`, sem `page` ou `limit`. A severidade fica MEDIUM porque o conjunto de dados não é limitado.
Impact: Memória e latência crescem com os dados.
Recommendation: Aceitar `page` e `limit` opcionais, mantendo o envelope atual como padrão (T-08).

### [LOW] print instead of a logger (AP-21)
File: routes/task_routes.py:149,153,219,234, routes/user_routes.py:83,89,147, services/notification_service.py:21,24, utils/helpers.py:39-41
Description: O código usa `print()` para registrar eventos e erros.
Impact: Não há níveis nem roteamento de log, e pode vazar dados.
Recommendation: Usar o módulo `logging` (T-13).

### [LOW] Magic Numbers and Strings (AP-22)
File: routes/task_routes.py:96,99,113, routes/user_routes.py:64,115, routes/report_routes.py:45,129, models/task.py:12,39,46
Description: Os literais 3, 200, 1, 5, 4 (tamanho mínimo da senha), 7 (dias) e 2 (limite de prioridade alta) aparecem soltos. As strings de status se repetem. As constantes de `helpers.py:110-116` existem, mas ninguém as usa.
Impact: A regra fica escondida, e mudá-la exige procurar todas as cópias.
Recommendation: Extrair constantes nomeadas e usá-las em todos os pontos (T-14).

### [LOW] Poor Naming (AP-23)
File: models/category.py:14, routes/report_routes.py:24-28, routes/task_routes.py:16,244-245, models/user.py:27
Description: `d`, `p1` a `p5`, `t`, `u`, `cat` e `pwd` são nomes crípticos. Em `search_tasks`, `query` é uma string e `tasks` é uma Query.
Impact: Dificulta a leitura.
Recommendation: Usar nomes descritivos (T-14).

### [LOW] Unused Imports and Dead Code (AP-24)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3,38-60, models/user.py:34-38, utils/helpers.py:2-7,25-55,57-108,110-116, services/notification_service.py:1-48
Description: Importações não usadas: `os`, `sys`, `json` (`app.py`); `json`, `os`, `sys`, `time` (`task_routes.py`); `hashlib`, `json` (`user_routes.py`); `format_date`, `calculate_percentage`, `json` (`report_routes.py`). Nenhum chamador foi encontrado por busca para: `validate_status`, `validate_priority`, `is_overdue`, `is_admin`, `sanitize_string`, `generate_id`, `log_action`, `is_valid_color`, `process_task_data` e `validate_email`. As constantes de `helpers.py` também não têm uso. `NotificationService` inteiro nunca é importado nem instanciado.
Impact: Gera ruído e dependências falsas, e dá a impressão de haver validação que na verdade não roda.
Recommendation: Remover o código morto e as importações não usadas (T-14).

### [LOW] Verbose Boolean Returns and Deep Nesting (AP-25)
File: models/user.py:34-38, models/task.py:38-43,45-48,50-60, utils/helpers.py:19-23,52-55, routes/task_routes.py:30-39,71-80
Description: Há `if cond: return True else: return False` e blocos de `overdue` com 4 níveis de `if` aninhado.
Impact: Leitura mais difícil.
Recommendation: Retornar a expressão booleana direto e usar guard clauses (T-14).

================================
Total: 21 findings
================================
```

## Rodadas seguintes

Depois da refatoração rodei a skill de novo sobre o código já refatorado, para conferir o que tinha sobrado. Os relatórios abaixo são a Fase 2 de cada rodada. Todos os findings de cada uma foram corrigidos na Fase 3 seguinte e validados de novo contra o baseline do código original.

### 2ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   36 analyzed | ~1172 lines of code

## Summary
CRITICAL: 3 | HIGH: 3 | MEDIUM: 5 | LOW: 3
Deprecated APIs: none found

## Findings

### [CRITICAL] Unauthenticated destructive/admin endpoints (AP-06)
File: routes/task_routes.py:23-25, routes/category_routes.py:11-17, routes/user_routes.py:15-17, controllers/user_controller.py:34, controllers/user_controller.py:46-48
Description: `DELETE /tasks/<id>` apaga tarefas sem nenhuma autenticação. `POST /categories` e `PUT /categories/<id>` não usam `admin_required` (só o DELETE usa). `POST /users` aceita o campo `role` do corpo, então qualquer anônimo cria um usuário `admin`.
Impact: Qualquer chamador anônimo destrói ou altera dados e se promove a administrador.
Recommendation: Proteger essas rotas com a autenticação de usuário/admin e restringir `role` na criação a quem for admin (T-06).

### [CRITICAL] Hardcoded credentials (AP-01)
File: seed.py:23, seed.py:30, seed.py:37
Description: `set_password('1234')`, `set_password('abcd')` e `set_password('pass')` gravam no repositório as senhas de 4 caracteres de três contas, incluindo `joao@email.com`, que é `admin`.
Impact: Quem tem acesso ao repositório conhece credenciais válidas de um admin em qualquer banco criado por `python seed.py`.
Recommendation: Ler as senhas de variáveis de ambiente (`SEED_*_PASSWORD`) e gerar senhas aleatórias, exibidas uma vez, quando ausentes (T-01, T-04).

### [CRITICAL] Insecure password storage (AP-04)
File: models/user.py:12-13, models/user.py:53-60, constants.py:16
Description: `check_password` ainda compara MD5 sem sal (`hashlib.md5(...)`) para hashes legados. A migração só ocorre no login (user_controller.py:96-101), então usuários que não logam continuam com MD5. `PASSWORD_MIN_LENGTH = 4` aceita senhas muito curtas.
Impact: Um vazamento do banco expõe senhas MD5 quebráveis de todos os usuários ainda não migrados.
Recommendation: Migrar os hashes legados no boot embrulhando o MD5 existente em PBKDF2/scrypt (verificar `md5(senha)` contra o hash embrulhado), e elevar o tamanho mínimo da senha (T-04).

### [HIGH] Forgeable/unverified auth tokens and missing authorization (AP-12)
File: utils/tokens.py:4-11, controllers/user_controller.py:105-109, routes/task_routes.py:7-33, routes/user_routes.py:7-13, routes/user_routes.py:29-31, routes/category_routes.py:7-9, routes/report_routes.py:7-13
Description: `TokenSigner` só tem `issue`; nenhum código verifica o token do `/login`. Nenhuma rota além das três com `admin_required` checa identidade. `GET /users`, `/users/<id>`, `/tasks*` e `/reports/*` expõem e-mails e dados de todos a anônimos, e `user_id` vem do corpo da requisição.
Impact: O login não protege nada; qualquer um lê dados de qualquer usuário e se passa por ele.
Recommendation: Adicionar `verify` ao `TokenSigner` e um guard que aceita token de usuário assinado ou admin token em toda rota não pública; públicas: `/`, `/health`, `/login` (T-06, T-04).

### [HIGH] Insecure runtime configuration (AP-11)
File: config/settings.py:16, .env.example:6, app.py:30
Description: `CORS_ORIGINS` tem default `'*'` e `CORS(app, origins=settings.cors_origins)` o aplica sem restrição.
Impact: Qualquer site consegue chamar a API a partir do navegador de um usuário.
Recommendation: Default restritivo (lista vazia/mesma origem), liberando origens só por `CORS_ORIGINS` explícito (T-01, T-15).

### [HIGH] Business logic in controllers (AP-07)
File: controllers/report_controller.py:17-62, controllers/task_controller.py:55-82, controllers/user_controller.py:86-109
Description: `ReportController.summary` (46 linhas) calcula produtividade, taxas e montagem do relatório. `TaskController.update` (28 linhas) encadeia ifs de campos de domínio. `UserController.login` embute a regra de re-hash de senha legada (`was_legacy`/`set_password`) que pertence ao modelo.
Impact: As regras só são testáveis via camada de controller e se espalham entre controllers e models.
Recommendation: Mover agregações para o modelo/serviço de relatório, a regra de re-hash para `User` e a aplicação de campos para o `Task` (T-03, T-15).

### [MEDIUM] Orphaned data / missing referential integrity (AP-18)
File: models/task.py:19-20, database/connection.py:12-16, controllers/category_controller.py:41-43, models/user.py:62-67
Description: As FKs `tasks.user_id`/`tasks.category_id` não têm `ondelete`, e `PRAGMA foreign_keys` nunca é ligado (SQLite não impõe FK). `CategoryController.delete` apaga a categoria e deixa tarefas com `category_id` pendurado. `User.delete_with_tasks` faz o cascade à mão, só para usuários.
Impact: Tarefas apontam para categorias inexistentes, e `to_list_dict` mostra `category_name` nulo.
Recommendation: Ligar `PRAGMA foreign_keys` por conexão e declarar `ondelete` nas FKs (SET NULL para categoria, CASCADE para usuário) (T-16).

### [MEDIUM] Missing pagination on list endpoints (AP-20)
File: utils/pagination.py:5-7, controllers/task_controller.py:22-24, controllers/task_controller.py:89-94, controllers/user_controller.py:19-23, controllers/user_controller.py:82-84, controllers/category_controller.py:12-16, controllers/report_controller.py:22, controllers/report_controller.py:27
Description: `parse_pagination` devolve `(None, None)` sem `page`/`limit`, então todas as listagens retornam a tabela inteira, assim como `overdue()` e `users.list_all()` em `/reports/summary`.
Impact: Memória e latência crescem sem limite com os dados.
Recommendation: Tamanho de página padrão grande o bastante para não mudar as respostas atuais enquanto os dados estiverem abaixo do limite, com teto para `limit` (T-08).

### [MEDIUM] Missing input validation (AP-15)
File: controllers/category_controller.py:20-25, controllers/category_controller.py:34-36, controllers/user_controller.py:58-59, validators/task_validator.py:24-28, validators/task_validator.py:38-41, controllers/task_controller.py:38-39, controllers/task_controller.py:62
Description: Categoria aceita `name`/`description`/`color` sem tipo nem tamanho (um `name` nulo no PUT vira erro 500 no commit). `PUT /users` grava `name` sem validar. `validate_priority` aceita `float` e `bool`. `normalize_tags` devolve qualquer valor não lista sem checar. `user_id`/`category_id`/`description` não têm checagem de tipo.
Impact: Dados inválidos no banco e respostas 500 em vez de 400.
Recommendation: Validadores de tipo/tamanho para esses campos, no estilo dos validators existentes (T-11).

### [MEDIUM] Duplicated logic (AP-14)
File: models/category.py:16-23, models/user.py:31-38, controllers/task_controller.py:110-114, controllers/category_controller.py:45-49, controllers/user_controller.py:111-115, controllers/report_controller.py:65-67, models/task.py:72, models/task.py:87
Description: `list_all` e `count` são idênticos em `Category` e `User`. O padrão `_find` + `NotFoundError` se repete em três controllers e em `user_report`. A regra de atraso existe duas vezes: a query `overdue()` e o método `is_overdue()`.
Impact: Uma correção entra numa cópia e a outra diverge.
Recommendation: Subir `list_all`/`count` para `Persistable`, criar um `find_or_404` compartilhado e derivar a regra de atraso de uma única definição (T-11).

### [MEDIUM] Misplaced responsibility (AP-19)
File: utils/helpers.py:18-19, validators/user_validator.py:3
Description: `validate_email`, uma regra de validação de domínio baseada em `EMAIL_PATTERN`, mora em `utils/helpers.py` e é importada por `user_validator`.
Impact: A regra de validação fica fora da camada de validators e é difícil de achar.
Recommendation: Mover para `validators/user_validator.py` (T-03).

### [LOW] Magic numbers and strings (AP-22)
File: utils/pagination.py:10, utils/tokens.py:8, utils/helpers.py:15, routes/system_routes.py:15, seed.py:24, seed.py:31, seed.py:38, seed.py:70-79
Description: Literais `20` (limite padrão), `'login-token'` (salt), `2` (casas decimais), `'1.0'` (versão) e `100`. O seed repete `'admin'`/`'user'`/`'manager'` e os status `'pending'`/`'done'` etc., que já existem em `constants.py`.
Impact: Regras escondidas, e mudar uma exige caçar cada cópia.
Recommendation: Extrair constantes nomeadas e usar as de `constants.py` no seed (T-14).

### [LOW] Poor naming (AP-23)
File: seed.py:20-94, routes/category_routes.py:15-24
Description: `u1`, `u2`, `u3`, `c1`..`c4`, `td` e `t` no seed são crípticos. O parâmetro `cat_id` destoa de `category_id` usado no resto do código.
Impact: Leitura mais difícil e nomes inconsistentes.
Recommendation: Nomes descritivos e `category_id` uniforme (T-14).

### [LOW] Unused imports and dead code (AP-24)
File: requirements.txt:4-6
Description: `marshmallow`, `requests` e `python-dotenv` estão declarados, mas nenhum arquivo `.py` os importa (conferido por grep).
Impact: Dependências falsas, superfície de ataque e instalação maiores sem uso.
Recommendation: Remover as três linhas do manifesto (T-14).

================================
Total: 14 findings
================================
```

### 3ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   37 analyzed | ~1407 lines of code

## Summary
CRITICAL: 0 | HIGH: 0 | MEDIUM: 3 | LOW: 2
Deprecated APIs: none found

## Findings

### [MEDIUM] Missing Input Validation (AP-15)
File: controllers/user_controller.py:94-100, validators/task_validator.py:25-29, validators/task_validator.py:51-58, utils/pagination.py:13-20
Description: Em login(), `email` só é testado com `not email` e vai direto para find_by_email, sem checar que é str (o `password` tem isinstance, o email não). validate_priority aceita o float NaN: as comparações com NaN são falsas e `priority != int(priority)` levanta ValueError. parse_optional_int e Paginator.parse convertem com int() sem limite de faixa, então valores gigantes viram parâmetro de SQL (offset, priority, user_id).
Impact: Entradas malformadas (email como objeto/lista, NaN, inteiros enormes) tendem a cair no handler genérico e responder 500 "Erro interno" em vez de 400. A falha de driver é inferida pela leitura, não foi executada.
Recommendation: Validar o tipo de email no login com o mesmo validador usado no cadastro, rejeitar valores não finitos em validate_priority e limitar a faixa dos inteiros de query (page/limit/priority/user_id), sempre com 400 (T-11).

### [MEDIUM] Duplicated Logic (AP-14)
File: controllers/task_controller.py:99-111, controllers/report_controller.py:41-50, controllers/report_controller.py:53-55, controllers/task_controller.py:113-126, controllers/task_controller.py:79, models/task.py:24, middlewares/auth.py:48-51, middlewares/auth.py:54-56, middlewares/auth.py:64-66
Description: O mapa status→contagem (pending/in_progress/done/cancelled + completion_rate) é montado à mão em TaskController.stats e ReportController.user_report, enquanto _tasks_by_status itera TASK_STATUSES. _existing_user_id e _existing_category_id são cópias com um nome trocado. `updated_at` é atribuído em update (`task.updated_at = utcnow()`) e também por `onupdate=utcnow` na coluna. O `if user is None: raise UnauthorizedError('Autenticação necessária')` aparece três vezes em Auth.
Impact: Mudar um status ou uma regra de auth exige editar várias cópias; o comportamento diverge se uma for esquecida.
Recommendation: Extrair um helper único de contagem por status (model ou controller), um helper genérico de "id existente" e um `_require_user` em Auth, e manter uma única fonte para updated_at (T-11).

### [MEDIUM] Broad Exception Handling (AP-16)
File: database/connection.py:29-35, controllers/user_controller.py:47-55
Description: commit_or_raise captura `Exception` e converte qualquer falha de commit em InternalError 500, inclusive IntegrityError. O cadastro verifica o email com find_by_email e só depois insere (check-then-insert), então a violação do unique em `users.email` por duas requisições concorrentes vira 500 "Erro ao criar usuário".
Impact: Conflito legítimo (email duplicado em corrida) é reportado como erro interno; a causa fica só no log.
Recommendation: Tratar IntegrityError separadamente em commit_or_raise (ConflictError 409) e manter o rollback e o log no caminho genérico (T-07).

### [LOW] Magic Numbers (AP-22)
File: models/user.py:27-29, models/task.py:17, models/task.py:19, models/task.py:26, models/category.py:12-14, controllers/user_controller.py:46
Description: Os comprimentos das colunas (`String(100)`, `String(150)`, `String(200)`, `String(500)`, `String(300)`, `String(7)`) repetem à mão NAME_MAX_LENGTH, EMAIL_MAX_LENGTH, TITLE_MAX_LENGTH, TAGS_MAX_LENGTH, CATEGORY_DESCRIPTION_MAX_LENGTH e CATEGORY_COLOR_MAX_LENGTH de constants.py. A mensagem 'Senha deve ter no mínimo 4 caracteres' embute o 4 de PASSWORD_MIN_LENGTH.
Impact: Esquema e validadores podem divergir silenciosamente; mudar o mínimo da senha deixa a mensagem desatualizada.
Recommendation: Usar as constantes nas colunas e montar a mensagem a partir de PASSWORD_MIN_LENGTH (T-14).

### [LOW] Poor Naming (AP-23)
File: controllers/task_controller.py:17-21, controllers/task_controller.py:43, controllers/user_controller.py:13-17, controllers/user_controller.py:53, controllers/category_controller.py:9-12, controllers/category_controller.py:26, controllers/report_controller.py:10-14
Description: Os atributos `self.tasks`, `self.users`, `self.categories` guardam as classes de model e não coleções, e são chamados como construtores (`self.tasks(title=...)`, `self.users(name=...)`).
Impact: A leitura sugere uma lista de registros; quem lê pode tentar iterar ou indexar o atributo.
Recommendation: Renomear para `task_model`, `user_model`, `category_model` nos controllers e nos pontos de construção (T-14).

================================
Total: 5 findings
================================
```

### 4ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   39 analyzed | ~1421 lines of code

## Summary
CRITICAL: 0 | HIGH: 1 | MEDIUM: 3 | LOW: 1
Deprecated APIs: none found

## Findings

### [HIGH] Non-atomic multi-step writes (AP-10)
File: seed.py:79-92
Description: seed_data apaga Task, User e Category e faz commit (linhas 79-81). Depois faz um commit separado para users (83-84), categories (86-89) e tasks (91-92).
Impact: Se uma etapa falhar depois do primeiro commit, o banco fica sem dados ou só com parte deles, e a limpeza anterior não é desfeita.
Recommendation: Fazer a limpeza e as inserções em uma única transação, usando flush para obter os ids e um único commit_or_raise no final, com rollback em caso de erro (T-09).

### [MEDIUM] Missing input validation (AP-15)
File: controllers/category_controller.py:38-42, controllers/user_controller.py:65-66, validators/category_validator.py:13-14
Description: Em CategoryController.update o campo `name` passa por validate_category_name, que só checa tipo e tamanho, então `""` é aceito. O create rejeita nome vazio (linha 23). UserController.update tem a mesma falha com validate_user_name (user_controller.py:65-66). validate_category_color só limita o tamanho (7 caracteres), então valores como `"red"` ou `"zz"` passam, embora o padrão seja um hex (`DEFAULT_CATEGORY_COLOR = '#000000'`).
Impact: É possível gravar nome vazio por PUT, e as regras de create e update divergem. Cores inválidas ficam persistidas.
Recommendation: Rejeitar nome vazio no próprio validator, usado por create e update, e validar a cor contra um padrão hex `#RRGGBB` (T-11). Listar como mudança intencional, por ser correção de validação.

### [MEDIUM] Centralized error handler leaves inconsistent error shapes (AP-16)
File: middlewares/error_handler.py:15-16, controllers/category_controller.py:35-36
Description: O handler global devolve `{'error': ...}` para AppError e para exceções inesperadas. Para HTTPException (404 de rota inexistente, 405, 415, JSON malformado em request.get_json) devolve o objeto Werkzeug, ou seja uma página HTML. Além disso, CategoryController.update valida o payload por conta própria (`isinstance(data, dict)`) em vez de usar require_payload.
Impact: Clientes recebem dois formatos de erro (JSON e HTML) e precisam tratar os dois.
Recommendation: No handler de HTTPException, devolver `jsonify({'error': error.description})` mantendo o status code e os headers, como mudança intencional. Padronizar a validação do payload com require_payload (T-07).

### [MEDIUM] Duplicated logic (AP-14)
File: models/task.py:121-136, models/task.py:144-154, validators/user_validator.py:14-15, validators/category_validator.py:5-6, models/task.py:37-38, models/task.py:51, models/task.py:55, models/task.py:89, models/base.py:28
Description: to_dict e to_user_task_dict montam à mão o mesmo dict com 7 chaves em comum (id, title, description, status, priority, created_at, due_date). validate_user_name e validate_category_name são idênticas (`validate_text(name, 'Nome', NAME_MAX_LENGTH)`). O fragmento `.order_by(cls.id).limit(limit).offset(offset)` é repetido em 5 consultas.
Impact: Uma mudança de formato ou regra precisa ser repetida em cada cópia, e elas podem divergir.
Recommendation: Montar to_user_task_dict a partir de um subconjunto das chaves de to_dict. Reutilizar um único validator de nome. Extrair um helper de paginação de consulta em Persistable (T-11).

### [LOW] Magic numbers and strings (AP-22)
File: controllers/category_controller.py:36, controllers/category_controller.py:44, controllers/task_controller.py:80, controllers/user_controller.py:81, controllers/user_controller.py:107, validators/common.py:6, controllers/category_controller.py:24, controllers/user_controller.py:41
Description: O literal 'Erro ao atualizar' aparece 4 vezes e 'Erro ao deletar' 3 vezes. 'Dados inválidos' aparece 2 vezes e 'Nome é obrigatório' 2 vezes, todos como strings soltas. Os padrões de config 'development', '127.0.0.1' e 'sqlite:///tasks.db' também são literais em config/settings.py:14,16,19.
Impact: Trocar uma mensagem ou um padrão exige procurar cada cópia, e as mensagens podem divergir.
Recommendation: Extrair constantes nomeadas em constants.py e usá-las em todos os pontos (T-14).

================================
Total: 5 findings
================================
```

### 5ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   37 analyzed | ~1442 lines of code

## Summary
CRITICAL: 0 | HIGH: 2 | MEDIUM: 1 | LOW: 0
Deprecated APIs: none found

## Findings

### [HIGH] Insecure Runtime Configuration (AP-11)
File: config/settings.py:26-33, .env.example:14, .env.example:19
Description: Sem `SECRET_KEY`, `Settings` gera `secrets.token_hex(32)` por processo e só emite um warning, inclusive com `APP_ENV=production`. O `.env.example` traz `SECRET_KEY=change-me` e `ADMIN_TOKEN=change-me` como valores ativos. Quem copia o arquivo sem editar fica com um `X-Admin-Token` publicamente conhecido, que age como admin em todas as rotas.
Impact: Em produção com mais de um worker, ou após reinício, cada processo assina com uma chave diferente e os tokens de login passam a falhar de forma intermitente. Com o placeholder copiado, qualquer pessoa vira administrador.
Recommendation: Em produção, exigir `SECRET_KEY` e falhar no boot se faltar. Recusar `ADMIN_TOKEN` igual ao placeholder. Deixar esses valores vazios no `.env.example` (T-01, T-15).

### [HIGH] Global Mutable State (AP-08)
File: app.py:49-50, seed.py:8
Description: `settings = Settings()` e `app = create_app(settings)` rodam no import de `app.py`. O `create_app` chama `logging.basicConfig`, cria o schema e roda `User.wrap_raw_legacy_hashes()` com commit. O `seed.py` faz `from app import app, settings`, então importar qualquer um dos dois já sobe a aplicação e escreve no banco.
Impact: Não dá para criar duas instâncias com configurações diferentes (por exemplo, nos testes). O import tem efeito colateral no banco e no logging.
Recommendation: `seed.py` passa a chamar `create_app(Settings())`. `app.py` mantém `python app.py`. Se o `app` de módulo precisar continuar existindo, ele fica atrás de uma fábrica preguiçosa (T-10).

### [MEDIUM] Missing Pagination on list endpoints (AP-20)
File: models/user.py:39-46, app.py:34-35
Description: `wrap_raw_legacy_hashes` chama `cls.list_all()` sem limite e filtra em Python. Isso carrega todos os usuários em memória a cada boot, mesmo quando nenhum hash precisa de migração. A tabela não tem limite definido, então não rebaixei a severidade.
Impact: O custo do boot cresce com o número de usuários e roda em todo reinício ou worker novo.
Recommendation: Filtrar no SQL com `where(~cls.password.startswith(...))` e processar em lotes (T-08).

================================
Total: 3 findings
================================
```

### 6ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   37 analyzed | ~1465 lines of code

## Summary
CRITICAL: 1 | HIGH: 1 | MEDIUM: 3 | LOW: 1
Deprecated APIs: none found

## Findings

### [CRITICAL] Sensitive Data Exposure (AP-05)
File: database/connection.py:36, database/connection.py:40
Description: commit_or_raise chama log.exception(error_message) quando o commit falha. O texto da exceção do SQLAlchemy inclui "[SQL: ...] [parameters: (...)]" (o engine é criado sem hide_parameters). Num INSERT/UPDATE de users, esses parâmetros contêm o hash da senha (campo `password`) e o e-mail.
Impact: Hashes de senha e e-mails vão para os logs do servidor sempre que uma gravação de usuário falha, por exemplo em corrida de cadastro com e-mail duplicado.
Recommendation: Definir SQLALCHEMY_ENGINE_OPTIONS = {'hide_parameters': True} em create_app, vindo do módulo de configuração, para que nenhuma exceção formate parâmetros (T-05, T-13).

### [HIGH] Insecure Runtime Configuration (AP-11)
File: config/settings.py:19, config/settings.py:29-30, app.py:51
Description: `self.debug` vem de APP_DEBUG e é repassado a `app.run(debug=settings.debug, ...)`. `_require_real_secrets` valida SECRET_KEY e ADMIN_TOKEN em produção, mas não recusa APP_DEBUG=true nem HOST=0.0.0.0 quando APP_ENV=production.
Impact: Um deploy com APP_ENV=production e APP_DEBUG=true sobe o debugger do Werkzeug (execução remota de código) sem nenhum aviso.
Recommendation: Em Settings, falhar no boot se is_production e debug estiverem ativos (T-01, T-15).

### [MEDIUM] Missing Input Validation (AP-15)
File: validators/user_validator.py:8, validators/category_validator.py:15, constants.py:28, constants.py:41
Description: EMAIL_PATTERN e CATEGORY_COLOR_PATTERN terminam em `$` e são aplicados com re.match. Em Python, `$` também casa antes de um "\n" final, então "a@b.com\n" e "#aabbcc\n" passam. Com a cor, o valor passa a ter 8 caracteres numa coluna String(7).
Impact: E-mails e cores com quebra de linha são gravados; o e-mail duplicado "a@b.com\n" escapa da unicidade.
Recommendation: Usar re.fullmatch nos dois validadores (T-11).

### [MEDIUM] Missing Input Validation (AP-15)
File: app.py:25-28, validators/user_validator.py:13-16
Description: Não há MAX_CONTENT_LENGTH, então request.get_json() lê corpos de qualquer tamanho. validate_password impõe só o mínimo (PASSWORD_MIN_LENGTH) e nenhum máximo; a senha vai inteira para o generate_password_hash (scrypt).
Impact: Um corpo ou senha gigante consome memória e CPU em /login e POST /users, rotas que aceitam chamadas anônimas.
Recommendation: Configurar MAX_CONTENT_LENGTH em Settings/create_app e adicionar PASSWORD_MAX_LENGTH em constants.py e validate_password (T-11, T-14).

### [MEDIUM] Misplaced Responsibility (AP-19)
File: controllers/user_controller.py:22, controllers/category_controller.py:15, controllers/report_controller.py:49, controllers/report_controller.py:70
Description: Os controllers escolhem colunas do ORM e as passam ao model: `self.task_model.count_by(self.task_model.user_id)`, `.category_id`, `.priority`. O controller precisa conhecer o esquema e a forma da query.
Impact: Uma mudança de coluna ou de agrupamento atinge quatro pontos em dois controllers; o model deixa de ser o único dono das queries.
Recommendation: Criar em Task métodos nomeados (count_by_user, count_by_category, count_by_priority) e chamá-los dos controllers (T-03).

### [LOW] Magic Numbers and Strings (AP-22)
File: utils/pagination.py:17, utils/pagination.py:19, seed.py:45-61, routes/task_routes.py:12-42
Description: A mensagem 'Parâmetros de paginação inválidos' está duplicada em pagination.py. O seed usa prioridades literais 1 a 4 (4º campo de cada linha), embora PRIORITY_LABELS e DEFAULT_PRIORITY existam. As rotas repetem os literais 200 e 201 em cada handler (22 ocorrências nos 5 arquivos de rotas).
Impact: Mudar a mensagem ou uma regra exige caçar cada cópia.
Recommendation: Extrair PAGINATION_INVALID_MESSAGE e constantes de prioridade/HTTP status em constants.py (T-14).

================================
Total: 6 findings
================================
```

### 7ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   37 analyzed | ~1495 lines of code

## Summary
CRITICAL: 0 | HIGH: 1 | MEDIUM: 3 | LOW: 1
Deprecated APIs: none found

## Findings

### [HIGH] Fake/forgeable auth tokens and missing authorization (AP-12)
File: routes/task_routes.py:10-18, routes/task_routes.py:35-43, routes/user_routes.py:10-13, routes/category_routes.py:9-12, routes/report_routes.py:9-12, controllers/task_controller.py:117-125
Description: O token é assinado e a autenticação funciona, mas falta autorização por objeto nas leituras. GET /tasks, /tasks/<id>, /tasks/search, /tasks/stats, /users (nome, e-mail e role de todos), /categories e /reports/summary usam só `auth.required`, então qualquer usuário comum lê dados de todos. As escritas checam dono (`_authorize_owner`), as leituras não. Além disso, `_authorize_assignee` aceita `user_id` nulo para usuário comum, mas `_authorize_owner` exige `task.user_id == actor.id`. Quem cria uma task sem `user_id` não consegue mais alterá-la nem apagá-la.
Impact: Vazamento horizontal de dados (e-mails e tasks de outros usuários) e regra inconsistente de posse, com tasks órfãs que só o admin mexe.
Recommendation: Restringir listagens de usuários e relatórios globais ao admin e filtrar tasks pelo dono para usuário comum, ou atribuir a task ao criador quando `user_id` vier vazio (T-06, T-04). Isso muda respostas para chamadores autenticados não-admin, fora do contrato. Exige decisão sua antes de aplicar; sem ela fica como ✗.

### [MEDIUM] Missing input validation (AP-15)
File: validators/common.py:28-30, validators/task_validator.py:10-17, validators/user_validator.py:7-10, validators/user_validator.py:25-28, constants.py:30
Description: `validate_name` e `validate_title` aceitam texto só com espaços (`'   '` passa em `allow_empty=False` e em `TITLE_MIN_LENGTH`). `EMAIL_PATTERN` (`^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$`) aceita `a@.`. `validate_active` usa `active not in (True, False)`, então `1`, `0` e `1.0` passam como booleano.
Impact: Nomes e títulos em branco, e-mails malformados e tipos errados gravados no banco.
Recommendation: Aplicar `strip()` na checagem de vazio, exigir domínio com ponto no padrão de e-mail e rejeitar não-bool em `active`, retornando 400 e listando em Intentional Behavior Changes (T-11).

### [MEDIUM] Misplaced responsibility (AP-19)
File: controllers/task_controller.py:78, controllers/report_controller.py:55-60, models/task.py:125-133
Description: Regras que pertencem aos dados estão no controller. `task.updated_at = utcnow()` é feito à mão em `TaskController.update`. O cálculo `days_overdue` (`(now - task.due_date).days`) está em `ReportController._overdue`, longe de `Task.is_overdue`, onde fica a regra de atraso.
Impact: Quem atualiza uma task por outro caminho não atualiza `updated_at`, e a noção de atraso fica espalhada em dois módulos.
Recommendation: Mover o `updated_at` para a coluna (`onupdate=utcnow`) ou para um método do model, e criar `Task.days_overdue(now)` ao lado de `is_overdue` (T-03).

### [MEDIUM] Duplicated logic (AP-14)
File: controllers/user_controller.py:23-24, controllers/category_controller.py:16-17, controllers/user_controller.py:46-49, controllers/user_controller.py:66-71
Description: O mesmo merge `{**x.to_dict(), 'task_count': counts.get(x.id, 0)}` aparece em `UserController.list` e `CategoryController.list`. A checagem de e-mail (validar formato, buscar por e-mail, lançar `ConflictError(EMAIL_TAKEN_MESSAGE)`) aparece em `create` e em `update`, com condições levemente diferentes.
Impact: Uma correção numa cópia deixa a outra com o comportamento antigo.
Recommendation: Extrair um helper de serialização com contagem e um método único (por exemplo `ensure_email_available(email, except_id=None)`) usado por `create` e `update` (T-11).

### [LOW] Magic numbers and strings (AP-22)
File: constants.py:1-3, constants.py:14, constants.py:31, constants.py:52, middlewares/auth.py:26, controllers/report_controller.py:65-66
Description: Os mesmos valores são escritos mais de uma vez. `'pending'`, `'done'` e `'cancelled'` estão literais em `DEFAULT_STATUS` e `CLOSED_STATUSES` e de novo em `TASK_STATUSES`. As prioridades 1-4 estão em `PRIORITY_LABELS` e em `PRIORITY_CRITICAL...PRIORITY_LOW`. O header `'Authorization'` é literal em `auth.py:26`, enquanto `X-Admin-Token` tem constante. As chaves `tasks_created_last_7_days` e `tasks_completed_last_7_days` fixam o `7` que também existe como `RECENT_ACTIVITY_DAYS`.
Impact: Mudar uma regra exige achar todas as cópias, e as chaves do relatório podem passar a mentir se `RECENT_ACTIVITY_DAYS` mudar.
Recommendation: Derivar `DEFAULT_STATUS` e `CLOSED_STATUSES` de `STATUS_*`, gerar os níveis de prioridade de uma só tabela e nomear o header `Authorization` (T-14). Manter as chaves do relatório como estão, pois fazem parte do contrato.

================================
Total: 5 findings
================================
```

### 8ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   37 analyzed | ~1550 lines of code

## Summary
CRITICAL: 0 | HIGH: 0 | MEDIUM: 2 | LOW: 1
Deprecated APIs: none found

## Findings

### [MEDIUM] Duplicated Logic (AP-14)
File: models/task.py:72-78, models/task.py:107-111, models/task.py:113-123, controllers/user_controller.py:39-40, controllers/category_controller.py:22-23
Description: Task.count_done_by_user refaz o GROUP BY de Task.count_by, só com o filtro `status == STATUS_DONE`. Task.overdue e Task.count_overdue montam o mesmo fragmento `where(cls.is_overdue(utcnow()))`. O guard `if not name: raise ValidationError(NAME_REQUIRED_MESSAGE)` está copiado em UserController.create e CategoryController.create.
Impact: Uma mudança numa cópia (filtro de status, regra de overdue, mensagem de nome) pode não chegar à outra.
Recommendation: Dar a Task.count_by um parâmetro opcional de filtro e usá-lo em count_done_by_user. Extrair o filtro de overdue para um helper único. Mover o guard de nome para validators.common (T-11).

### [MEDIUM] Misplaced Responsibility (AP-19)
File: models/base.py:39-40, models/base.py:35-37, models/task.py:45-47
Description: Persistable, a base genérica de persistência, define `to_dict_with_task_count`, que embute a chave de domínio `task_count`. Só User e Category usam, e Task herda o método sem sentido. Task.count também sobrescreve Persistable.count com outra assinatura (`count(cls, viewer_id=None)`).
Impact: Regra de um domínio vaza para a base compartilhada, e as assinaturas divergentes dificultam usar `count` de forma polimórfica.
Recommendation: Mover a montagem de `task_count` para os controllers de user e category, ou para um mixin só dos models que têm tarefas. Alinhar a assinatura de count ou renomear a variante com viewer (T-03).

### [LOW] Magic Numbers (AP-22)
File: controllers/task_controller.py:29, controllers/task_controller.py:131
Description: O literal 'Acesso negado a task de outro usuário' aparece duas vezes, em TaskController.get e em _authorize_owner. Outras mensagens de resposta ficam inline em vez de em constants.py.
Impact: A mensagem pode divergir entre as cópias, e mudar a regra exige procurar cada uma.
Recommendation: Extrair a mensagem para uma constante nomeada em constants.py (T-14).

================================
Total: 3 findings
================================
```

### 9ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   37 analyzed | ~1561 lines of code

## Summary
CRITICAL: 0 | HIGH: 0 | MEDIUM: 2 | LOW: 0
Deprecated APIs: none found

## Findings

### [MEDIUM] Missing Input Validation (AP-15)
File: config/settings.py:16, config/settings.py:23-26
Description: PORT, DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE e TOKEN_TTL_SECONDS são lidos com `int(env.get(...))` sem checar faixa ou formato. Valor não numérico derruba o boot com ValueError cru. DEFAULT_PAGE_SIZE=0 (ou negativo) faz `Paginator.parse` (utils/pagination.py:15-19) rejeitar toda listagem sem `limit` com 400 "Parâmetros de paginação inválidos". DEFAULT_PAGE_SIZE maior que MAX_PAGE_SIZE é aceito e cortado em silêncio. TOKEN_TTL_SECONDS não positivo invalida todo token emitido.
Impact: Uma variável de ambiente mal configurada derruba ou desativa listagens e logins, e a mensagem enviada ao cliente não indica a causa.
Recommendation: Validar a configuração em Settings (inteiros positivos, DEFAULT_PAGE_SIZE <= MAX_PAGE_SIZE, PORT no intervalo de portas) e falhar no boot com mensagem clara, no mesmo padrão de `_require_real_secrets` (T-11, T-01).

### [MEDIUM] Duplicated Logic (AP-14)
File: controllers/task_controller.py:29, models/task.py:38-43
Description: A regra "usuário comum vê só as próprias tasks e as sem dono" existe em duas formas. `Task.visible_to` a expressa em SQL (`user_id == viewer_id OR user_id IS NULL`). `TaskController.get` a repete em Python (`not actor.can_view_all and task.user_id not in (None, actor.id)`).
Impact: Uma mudança na regra de visibilidade feita em apenas uma das cópias deixa a listagem, a busca e as estatísticas divergirem do detalhe (`GET /tasks/<id>`), com risco de vazamento ou de 403 indevido.
Recommendation: Manter a regra em um único ponto do model (ex.: `Task.is_visible_to(viewer_id)` usado por `get`, junto de `visible_to` para queries) e fazer o controller só chamar esse método (T-11, T-03).

================================
Total: 2 findings
================================
```

### 10ª rodada

Rodada feita depois de reforçar a Fase 3 da skill: cada Recommendation passa a ser aplicada por inteiro, separada em ações, e a rodada confere também as Recommendations das rodadas anteriores contra o código atual. A Recommendation do AP-04 da 2ª rodada pedia duas ações (migrar os hashes MD5 e elevar o tamanho mínimo da senha) e só a primeira tinha sido aplicada. O AP-01 da 2ª rodada (senhas do seed em variáveis de ambiente e senhas aleatórias quando ausentes) e o AP-07 da 2ª rodada (aplicação de campos no `Task`) também estavam aplicados só em parte.

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   37 analyzed | ~1561 lines of code

## Summary
CRITICAL: 2 | HIGH: 1 | MEDIUM: 0 | LOW: 0
Deprecated APIs: none found

## Findings

### [CRITICAL] Hardcoded Credentials (AP-01)
File: seed.py:20-24, seed.py:72
Description: `DEV_PASSWORD_FALLBACKS` grava no repositório as senhas `'1234'`, `'abcd'` e `'pass'`, e `_create_user` as usa quando `SEED_*_PASSWORD` não está definida fora de produção. A Recommendation do AP-01 da 2ª rodada tinha duas ações, ler as senhas do ambiente e gerar senhas aleatórias, exibidas uma vez, quando ausentes. Só a leitura do ambiente foi aplicada.
Impact: Quem tem acesso ao repositório conhece credenciais válidas de um admin (`joao@email.com`) em qualquer banco criado por `python seed.py` sem as variáveis.
Recommendation: Remover o dicionário de senhas fixas. Quando `SEED_*_PASSWORD` faltar, gerar a senha com `secrets.token_urlsafe` (maior que `PASSWORD_MIN_LENGTH`) e exibi-la uma única vez na saída do seed. Em produção manter o seed cancelado sem as três variáveis. Fixar as senhas do smoke por `SEED_*_PASSWORD` na validação (T-01, T-04).

### [CRITICAL] Insecure Password Storage (AP-04)
File: constants.py:24, validators/user_validator.py:14, controllers/user_controller.py:47, controllers/user_controller.py:73
Description: `PASSWORD_MIN_LENGTH = 4` é o limite usado por `validate_password` no cadastro (`POST /users`) e na troca de senha (`PUT /users/<id>`), então senhas de 4 caracteres continuam sendo aceitas. A Recommendation do AP-04 da 2ª rodada tinha duas ações, migrar os hashes legados e elevar o tamanho mínimo, e só a migração foi aplicada (`User.wrap_raw_legacy_hashes`, models/user.py:41-57). O `hashlib.md5` de models/user.py:20 é o remédio da migração (verifica o MD5 legado só para regravar no formato novo) e não conta como pendência.
Impact: Senhas curtas caem em ataque de força bruta mesmo com hash salgado e lento, e o AP-04 fica só pela metade.
Recommendation: Elevar `PASSWORD_MIN_LENGTH` para 8 em constants.py, valendo no cadastro e na troca de senha por meio de `validate_password`. Não aplicar o mínimo ao login, para que as senhas curtas do seed (`1234`, `abcd`, `pass`) continuem entrando e sendo migradas. Atualizar o smoke com uma senha válida no cadastro e um caso com senha curta que espera 400 (T-04).

### [HIGH] Business Logic in Controllers (AP-07)
File: controllers/task_controller.py:60-85
Description: `TaskController.update` ainda atribui os campos de domínio direto na entidade (`task.title = ...`, `task.status = ...`, `task.due_date = ...`). A Recommendation do AP-07 da 2ª rodada pedia mover a aplicação de campos para o `Task`, e só as agregações e a regra de re-hash foram movidas.
Impact: A regra de como um conjunto de mudanças é aplicado ao `Task` fica no controller, fora do model.
Recommendation: O controller valida e monta o dicionário de mudanças, e `Task.apply(changes)` as aplica (T-03).

================================
Total: 3 findings
================================
```

Conferência das Recommendations das rodadas 1 a 9 contra o código atual, ação por ação: todas estão aplicadas por inteiro, exceto as três ações dos findings acima (senha mínima do AP-04, senhas aleatórias do AP-01 e aplicação de campos do AP-07). A ação "`_require_user` em Auth" do AP-14 da 3ª rodada não existe com esse nome, mas a checagem de usuário autenticado está em um único ponto (`Auth._guard`), então não a tratei como pendência.
