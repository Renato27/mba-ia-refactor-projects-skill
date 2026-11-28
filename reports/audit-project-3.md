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
