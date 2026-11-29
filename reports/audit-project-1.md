# Relatório de auditoria: code-smells-project

Saída da Fase 2 da skill `/refactor-arch` (Claude Code, modelo Sonnet), executada em `code-smells-project/` antes de qualquer modificação. Log completo: [`logs/run-project-1-phase1-2.txt`](logs/run-project-1-phase1-2.txt).

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 5 | HIGH: 6 | MEDIUM: 7 | LOW: 4
Deprecated APIs: none found

## Findings

### [CRITICAL] SQL injection via string building (AP-02)
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-299; app.py:69
Description: Quase toda query é montada por concatenação (`"... WHERE id = " + str(id)`, `"... email = '" + email + "' AND senha = '" + senha + "'"`, `LIKE '%" + termo + "%'`). Em `app.py:69`, `/admin/query` executa o SQL recebido no corpo da requisição.
Impact: Leitura, alteração e remoção arbitrárias do banco por qualquer chamador. O login é contornável com `' OR '1'='1`.
Recommendation: Usar placeholders `?` com parâmetros em todas as queries (T-02).

### [CRITICAL] Hardcoded Credentials (AP-01)
File: app.py:7, controllers.py:289
Description: `SECRET_KEY` é um literal no código ("minha-chave-super-secreta-...") e o mesmo valor é repetido dentro do `health_check`.
Impact: Quem tem acesso ao repositório consegue forjar sessões. O segredo continua no histórico do git mesmo depois de removido.
Recommendation: Criar um módulo `config` que lê `SECRET_KEY` de variável de ambiente (T-01).

### [CRITICAL] Insecure password storage (AP-04)
File: database.py:75-79, models.py:109-111, 126-129
Description: As senhas são salvas em texto puro: seed `admin123`, `123456`, `senha123`, e `criar_usuario` insere `senha` sem hash. O login compara a senha em texto puro dentro do SQL.
Impact: Um vazamento do banco expõe todas as credenciais.
Recommendation: Hash com werkzeug e migração de hash legado, para que as senhas do seed continuem funcionando (T-04).

### [CRITICAL] Sensitive data exposure (AP-05)
File: models.py:83, 99; controllers.py:132, 140, 285-289
Description: `get_todos_usuarios` e `get_usuario_por_id` retornam o campo `senha` em `/usuarios` e `/usuarios/<id>`. `/health` devolve `secret_key`, `db_path` e `debug`.
Impact: Qualquer cliente anônimo lê as senhas de todos os usuários e a chave secreta.
Recommendation: Remover `senha` das respostas e remover `secret_key`, `db_path` e `debug` do health (T-05). São desvios de contrato justificados por segurança.

### [CRITICAL] Unauthenticated destructive/admin endpoints (AP-06)
File: app.py:47-57, 59-78
Description: `POST /admin/reset-db` apaga todas as tabelas, e `POST /admin/query` executa SQL arbitrário. Nenhum dos dois tem autenticação.
Impact: Qualquer pessoa na rede destrói ou lê todo o banco.
Recommendation: Proteger com token vindo da config (`ADMIN_TOKEN`) e mover para um controller de admin (T-06).

### [HIGH] Insecure runtime configuration (AP-11)
File: app.py:8, 9, 88; controllers.py:286-288
Description: `DEBUG=True` e `app.run(debug=True)` no código, `host="0.0.0.0"` e porta 5000 fixos, `CORS(app)` sem restrição de origem. O health afirma `"ambiente": "producao"` com `"debug": True`.
Impact: O debugger do Werkzeug permite execução remota de código. O CORS aberto facilita abuso entre sites.
Recommendation: Ler debug, host, porta e origens da config via env, mantendo o padrão 5000 e aceitando `PORT` (T-01, T-15).

### [HIGH] Missing authorization / forgeable identity (AP-12)
File: controllers.py:128-144, 167-186, 195, 222-255
Description: O login devolve o usuário sem token nem sessão. `/usuarios`, `/pedidos`, `/pedidos/usuario/<id>` e `PUT /pedidos/<id>/status` não verificam identidade ou papel. `usuario_id` vem do corpo da requisição em `criar_pedido`.
Impact: Qualquer pessoa lista usuários e pedidos de terceiros, cria pedidos em nome de outros e cancela ou aprova pedidos.
Recommendation: Criar um mecanismo de autenticação/autorização em `middlewares`, com token assinado da config (T-06, T-04). Deve ser mínimo, para não quebrar o contrato (decisão a confirmar na fase 3).

### [HIGH] Non-atomic multi-step writes (AP-10)
File: models.py:133-169
Description: `criar_pedido` insere o pedido e depois, em loop, os itens e o `UPDATE` de estoque. Não há `try/rollback`, e a checagem de estoque (140-146) é separada da baixa (163-166).
Impact: Uma falha no meio deixa escritas pendentes na conexão global compartilhada, e outra requisição pode commitá-las. Duas requisições simultâneas podem vender estoque que já acabou.
Recommendation: Executar tudo numa transação com commit ou rollback explícito (T-09).

### [HIGH] Global mutable state (AP-08)
File: database.py:4-5, 8-10
Description: `db_connection` é global, reatribuída via `global`, aberta com `check_same_thread=False`, e `db_path = "loja.db"` é fixo.
Impact: Conexão única compartilhada entre threads, com race conditions. Não dá para trocar o banco por ambiente nem isolar testes.
Recommendation: Conexão por requisição (`g`/teardown) com caminho vindo da config (T-10).

### [HIGH] Business logic in controllers / SQL outside the data layer (AP-07)
File: controllers.py:24-62, 64-93, 237-255, 264-292
Description: `criar_produto` e `atualizar_produto` concentram regras de validação (preço, estoque, nome, categorias válidas). `atualizar_status_pedido` carrega a lista de status e as notificações. `health_check` abre cursor e executa 4 `SELECT` diretamente.
Impact: As regras não são reutilizáveis nem testáveis sem HTTP, e a validação já divergiu entre criar e atualizar.
Recommendation: Mover validação para uma camada de validators/models e o SQL do health para um model. O controller só mapeia request/response (T-03, T-15).

### [HIGH] Tight coupling without dependency injection (AP-09)
File: controllers.py:3, 266; models.py:1
Description: `controllers` importa `database.get_db` diretamente, inclusive para executar SQL. Todo model chama `get_db()` global, sem receber a conexão.
Impact: Não dá para substituir o banco nem testar os models isoladamente.
Recommendation: Fornecer a conexão pela camada de dados/app factory e remover o import de DB dos controllers (T-10, T-03).

### [MEDIUM] N+1 queries (AP-13)
File: models.py:187-199, 219-231
Description: `get_pedidos_usuario` e `get_todos_pedidos` fazem 1 query de itens por pedido e 1 query de nome de produto por item (`cursor2`, `cursor3` dentro de loops).
Impact: 1 + N + M round-trips, e a latência cresce com o volume de pedidos.
Recommendation: Buscar itens e nomes com `JOIN`, agrupando em memória (T-08).

### [MEDIUM] Duplicated logic (AP-14)
File: models.py:12-21, 31-40, 304-313; models.py:79-86, 95-102; models.py:178-200, 211-232; controllers.py:28-50, 72-90
Description: O dict de produto é construído em 3 lugares, o de usuário em 2, e a montagem de pedido com itens é idêntica em duas funções. Os blocos de validação de produto se repetem entre criar e atualizar.
Impact: As cópias divergem. A validação de nome e categoria só existe no `criar`.
Recommendation: Extrair serializers e validadores únicos, preservando o comportamento atual (T-11).

### [MEDIUM] Missing input validation (AP-15)
File: controllers.py:43-46, 87-90, 119-121, 170-171, 195-201, 239-243; models.py:139-146
Description: `preco`/`estoque` sem checagem de tipo (string causa `TypeError` e 500). `float(preco_min)` sem tratamento. `login` e `atualizar_status_pedido` chamam `.get` em `get_json()` possivelmente `None`. Os itens do pedido não validam `produto_id` e `quantidade`, e uma `quantidade` negativa passa na checagem de estoque (`models.py:144`). Não há validação de formato de email.
Impact: 500 em entrada malformada, estoque inflado e total negativo com quantidade negativa, dados inválidos persistidos.
Recommendation: Validar tipo, faixa e presença nas fronteiras (T-11), preservando as mensagens e os status existentes.

### [MEDIUM] Broad exception handling / no centralized error handler (AP-16)
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292; app.py:77-78
Description: Cada handler repete `try/except Exception` e devolve `str(e)` ao cliente. Não existe `@app.errorhandler`.
Impact: Vaza detalhes internos (mensagens do SQLite) e deixa o formato de erro inconsistente. Erros de programação viram 500 silenciosos.
Recommendation: Um error handler central e exceções de domínio mapeadas para os mesmos status atuais (T-07).

### [MEDIUM] Orphaned data / missing referential integrity (AP-18)
File: models.py:65-70; database.py:36-53
Description: `deletar_produto` remove o produto sem tratar `itens_pedido.produto_id`. As tabelas não declaram `FOREIGN KEY` e `PRAGMA foreign_keys` nunca é ativado.
Impact: Itens de pedido ficam apontando para produtos inexistentes (já tratado como "Desconhecido" em `models.py:196`). Não há integridade entre pedidos, itens e usuários.
Recommendation: Declarar FKs e habilitar o PRAGMA, mantendo o comportamento observável do delete (T-16).

### [MEDIUM] Misplaced responsibility (AP-19)
File: app.py:32-78
Description: A rota `/`, `reset_database` e `executar_query` são handlers (com SQL direto) definidos no arquivo de entrada, fora dos controllers. As demais rotas passam por `add_url_rule` de forma manual.
Impact: Lógica de admin fica difícil de achar. O entry point mistura bootstrap, rotas e acesso a dados.
Recommendation: Mover para um controller/rotas de admin e deixar `app.py` apenas como bootstrap (T-03).

### [MEDIUM] Missing pagination on list endpoints (AP-20)
File: models.py:7, 75, 174, 206
Description: `/produtos`, `/usuarios`, `/pedidos` e `/pedidos/usuario/<id>` retornam a tabela inteira, sem `LIMIT`/`page`. Os pedidos crescem sem limite.
Impact: Memória e latência crescem com os dados.
Recommendation: Não alterar o envelope ou as chaves de resposta (contrato). Registrar como limitação e, no máximo, aceitar `limit`/`offset` opcionais (T-08).

### [LOW] print instead of a logger (AP-21)
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250; app.py:56, 83-86
Description: Logs e "notificações" falsas (`ENVIANDO EMAIL/SMS/PUSH`) usam `print`.
Impact: Sem níveis nem formato, e a mensagem de login registra o email do usuário.
Recommendation: Usar o módulo `logging` (T-13).

### [LOW] Magic numbers and strings (AP-22)
File: models.py:256-262; controllers.py:47-52, 242; controllers.py:285-286
Description: Faixas de desconto (10000/5000/1000 com 0.1/0.05/0.02), limites de nome (2/200), lista de categorias, lista de status e `"1.0.0"` são literais.
Impact: A regra fica escondida e a mudança exige caçar cada cópia.
Recommendation: Extrair constantes nomeadas em um módulo de constantes/config (T-14).

### [LOW] Poor naming (AP-23)
File: controllers.py:14, 24, 64, 98, 136, 160; models.py:24, 54, 65, 89; app.py:13-16, 19; models.py:187, 191, 219, 223
Description: O parâmetro e a variável `id` escondem o builtin. `cursor2` e `cursor3` não dizem o que fazem.
Impact: Risco de shadowing e baixa legibilidade.
Recommendation: Renomear para `produto_id`/`usuario_id` e cursores descritivos, mantendo os nomes de campos da API (T-14). Os parâmetros de rota (`<int:id>`) devem permanecer, pois fazem parte do contrato.

### [LOW] Unused imports and dead code (AP-24)
File: models.py:2, database.py:2
Description: `import sqlite3` em `models.py` e `import os` em `database.py` nunca são usados.
Impact: Ruído e dependências falsas.
Recommendation: Remover os imports (T-14).

================================
Total: 22 findings
================================
```

## Rodadas seguintes

Depois da refatoração rodei a skill de novo sobre o código já refatorado, para conferir o que tinha sobrado. Os relatórios abaixo são a Fase 2 de cada rodada. Todos os findings de cada uma foram corrigidos na Fase 3 seguinte e validados de novo contra o baseline do código original.

### 2ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   31 analyzed | ~840 lines of code

## Summary
CRITICAL: 1 | HIGH: 3 | MEDIUM: 7 | LOW: 3
Deprecated APIs: none found

## Findings

### [CRITICAL] Hardcoded Credentials (AP-01)
File: database/connection.py:55-59
Description: `SEED_USERS` grava no código senhas em texto puro (`admin123`, `123456`, `senha123`) para o usuário admin e dois clientes. Elas são inseridas em todo banco novo, inclusive em produção. Os valores são hasheados ao gravar, mas o literal continua no repositório e as credenciais são conhecidas.
Impact: Qualquer pessoa com acesso ao repositório consegue logar como `admin@loja.com` em qualquer instalação nova.
Recommendation: Ler as senhas do seed de variáveis de ambiente (ex.: `SEED_ADMIN_PASSWORD`) e mover o seed para um módulo próprio (T-01). Manter o valor atual só como fallback explícito de desenvolvimento, para que as credenciais semeadas continuem funcionando.

### [HIGH] Fake/forgeable auth e ausência de autorização (AP-12)
File: views/product_views.py:22-35, views/user_views.py:7-18, views/order_views.py:7-27, controllers/user_controller.py:35-52, validators/order_validator.py:8-11
Description: Só `/admin/*` exige autenticação. `POST/PUT/DELETE /produtos`, `GET /usuarios` (lista e-mails e tipo de todos), `GET /pedidos`, `GET /pedidos/usuario/<id>`, `PUT /pedidos/<id>/status` e `GET /relatorios/vendas` são anônimos. O `login` devolve só os dados do usuário e nenhum token. O `usuario_id` do pedido vem do corpo da requisição.
Impact: Qualquer anônimo altera ou apaga produtos, muda o status de pedidos, lê pedidos de outros usuários, cria pedidos em nome de terceiros e lê o relatório de vendas.
Recommendation: Emitir token de usuário assinado no login com `itsdangerous`, que vem com o Flask. Criar middleware `require_auth` (usuário ou admin) e `require_admin` para as escritas e o relatório. Deixar públicos só `/`, `/health`, `/login` e `POST /usuarios`. Derivar o dono do pedido do token (T-06, T-04).

### [HIGH] Configuração de runtime insegura: CORS aberto (AP-11)
File: config/settings.py:15, .env.example:7
Description: `CORS_ORIGINS` tem default `"*"`, passado a `CORS(app, origins=...)` em `app.py:32`. O `.env.example` também recomenda `*`.
Impact: Qualquer site consegue chamar a API a partir do navegador de um usuário, o que facilita abuso cross-site.
Recommendation: Mudar o default para lista vazia/restritiva (mesma origem) e exigir origens explícitas por env (T-01, T-15).

### [HIGH] Escritas não atômicas / verificação de estoque fora da transação (AP-10)
File: models/order_model.py:19-44
Description: `create` lê produto e estoque (linhas 21-28) fora do `with db`, e só depois grava em `pedidos`, `itens_pedido` e `UPDATE produtos SET estoque = estoque - ?`. O estoque não é rechecado dentro da transação. Itens repetidos do mesmo `produto_id` são validados cada um contra o estoque cheio.
Impact: Pedidos concorrentes, ou um pedido com o mesmo produto duas vezes, vendem acima do estoque e deixam `estoque` negativo.
Recommendation: Fazer leitura, validação e escrita numa única transação (`BEGIN IMMEDIATE`). Agregar quantidades por produto e usar `UPDATE ... WHERE estoque >= ?` verificando `rowcount`, com rollback em falha (T-09).

### [MEDIUM] Dados órfãos / integridade referencial (AP-18)
File: database/connection.py:26-39, 62-66; models/product_model.py:29-32; models/order_model.py:64
Description: `pedidos` e `itens_pedido` não têm `FOREIGN KEY`, e `PRAGMA foreign_keys` nunca é ativado em `get_db`. `ProductModel.delete` apaga o produto e deixa `itens_pedido.produto_id` pendurado. O fallback `"Desconhecido"` em `order_model.py:64` esconde o problema.
Impact: Itens apontam para produtos inexistentes, e há pedidos de usuários inexistentes. Relatórios ficam inconsistentes.
Recommendation: Declarar FKs no schema e ativar `PRAGMA foreign_keys=ON` na conexão. No delete de produto, bloquear ou tratar os itens referenciados (T-16).

### [MEDIUM] Falta de paginação em listagens (AP-20)
File: models/product_model.py:6, 48-49; models/user_model.py:9; models/order_model.py:46-51
Description: `list_all`, `search`, `list_by_user` e `list_all` de pedidos retornam todas as linhas, sem `LIMIT`, `page` ou `limit`. A tabela de pedidos cresce sem limite.
Impact: Memória e latência crescem com o volume de dados.
Recommendation: Aplicar `LIMIT/OFFSET` com tamanho de página default alto. As respostas continuam iguais enquanto os dados ficam abaixo do limite (T-08).

### [MEDIUM] Consultas N+1 (AP-13)
File: models/order_model.py:21-28
Description: O laço `for item in itens` executa um `SELECT * FROM produtos WHERE id = ?` por item do pedido.
Impact: 1+N idas ao banco por pedido, e latência proporcional ao tamanho do pedido.
Recommendation: Buscar todos os produtos com um único `WHERE id IN (...)` e indexar por id (T-08).

### [MEDIUM] Validação de entrada ausente ou incompleta (AP-15)
File: validators/order_validator.py:8-20, validators/product_validator.py:12-15, controllers/user_controller.py:26, 38, controllers/order_controller.py:30-36
Description: Um corpo JSON que não seja objeto (por exemplo uma lista) faz `dados.get(...)` ou `dados["nome"]` levantar AttributeError/TypeError, que vira 500. `usuario_id` não é checado quanto a tipo nem existência. `quantidade` aceita 0 e fracionários. `PUT /pedidos/<id>/status` devolve sucesso para pedido inexistente. Não há validação de formato ou tamanho de `email`, nem de unicidade.
Impact: 500 em entrada malformada, pedidos para usuários inexistentes, quantidades inválidas e e-mails duplicados ou inválidos.
Recommendation: Checar `isinstance(dados, dict)` na borda, validar tipos, faixas e existência de usuário e pedido, e validar o e-mail. Os códigos de status existentes ficam preservados (T-11).

### [MEDIUM] Tratamento de exceção amplo e vazamento do driver (AP-16)
File: views/system_views.py:31-35, controllers/system_controller.py:2, 32-36
Description: A view `health_check` captura `Exception` e monta a própria resposta de erro, em vez de usar o handler central. `SystemController` importa `sqlite3` e captura `sqlite3.Error`, então o driver vaza para a camada de controller.
Impact: Há um formato de erro paralelo e a camada de controle fica acoplada ao driver do banco.
Recommendation: Converter o erro de banco em `AppError` na camada de dados e deixar o handler central formatar. Manter o corpo `{"status":"erro",...}` do `/health` por um handler específico (T-07).

### [MEDIUM] Responsabilidade misplaced em database/connection.py (AP-19)
File: database/connection.py:7-59, 75-90
Description: O módulo de conexão também define o schema, os dados de seed (produtos e usuários) e importa `utils.security.hash_password` para semear usuários.
Impact: Conexão, schema e seed misturados dificultam testar e alterar cada um isoladamente.
Recommendation: Separar em `database/connection.py`, `database/schema.py` e `database/seed.py` (T-03).

### [MEDIUM] Lógica duplicada (AP-14)
File: controllers/user_controller.py:24-30, 36-42; controllers/order_controller.py:31-32; validators/order_validator.py:6-7; validators/product_validator.py:8-9
Description: O bloco `if not dados: raise ValidationError("Dados inválidos")` e as checagens `isinstance(..., str)` se repetem em `create` e `login` do usuário, no pedido e no produto.
Impact: Correções de validação precisam ser replicadas e podem divergir.
Recommendation: Extrair um validador de corpo de requisição e de campos de texto em `validators/common.py` (T-11).

### [LOW] Números e strings mágicos (AP-22)
File: database/connection.py:23, 29, 56-58; models/order_model.py:64; middlewares/auth.py:13; config/settings.py:14
Description: Os literais `'cliente'`, `'pendente'` e `'admin'` repetem as constantes de `constants.py:9,13`. `"Desconhecido"`, o nome do header `"X-Admin-Token"` e o default `"producao"` são strings soltas.
Impact: Mudar uma regra exige procurar cada cópia.
Recommendation: Referenciar as constantes existentes e criar constantes nomeadas para os demais valores (T-14).

### [LOW] Nomes que sombreiam builtins (AP-23)
File: views/product_views.py:19, 28, 33; views/user_views.py:11
Description: Os parâmetros dos handlers se chamam `id`, que sombreia o builtin `id`.
Impact: Risco de bug e menor legibilidade.
Recommendation: Renomear para `produto_id` e `usuario_id` mantendo o conversor `<int:...>` na rota (T-14).

### [LOW] Condição verbosa e redundante (AP-25)
File: validators/order_validator.py:12
Description: `if not itens or len(itens) == 0` repete a mesma condição duas vezes. A checagem `isinstance(itens, list)` só vem depois, na linha 14.
Impact: Ruído e ordem de validação confusa.
Recommendation: Simplificar para `if not itens` e validar o tipo primeiro (T-14).

================================
Total: 14 findings
================================
```

### 3ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   35 analyzed | ~1117 lines of code

## Summary
CRITICAL: 0 | HIGH: 0 | MEDIUM: 3 | LOW: 1
Deprecated APIs: none found

## Findings

### [MEDIUM] Missing input validation (AP-15)
File: validators/product_validator.py:21-28, validators/product_validator.py:29-35, validators/product_validator.py:40-46, validators/user_validator.py:7-24, validators/order_validator.py:18-23, app.py:33-35
Description: `validate_product` aceita `preco` com `is_number(preco)` e só rejeita `preco < 0`, então `NaN` e `Infinity` passam. O parser JSON do Python aceita esses literais por padrão, mas eu não rodei o app para confirmar. `parse_price_filter` usa `float(value)` e também aceita `"nan"` e `"inf"`. As regras de tamanho do nome e de categoria válida só rodam com `creating=True` (linhas 29-35), então um PUT grava qualquer categoria e qualquer tamanho de nome. `nome`, `email` e `senha` não têm tamanho máximo (`user_validator.py:7-24`), e o `senha` vai inteiro para o hash scrypt. A lista `itens` e `quantidade` em `validate_order` não têm teto, e `app.py` não define `MAX_CONTENT_LENGTH`.
Impact: Preços inválidos entram no banco, o PUT burla regras que o POST aplica, e senhas ou corpos enormes consomem CPU e memória.
Recommendation: Em `validators/`, rejeitar valores não finitos com `math.isfinite` em `preco` e nos filtros. Aplicar nome e categoria também no update. Definir tamanhos máximos para nome, email, senha e itens. Configurar `MAX_CONTENT_LENGTH` pelo `Settings` (T-11).

### [MEDIUM] Broad exception handling / inconsistent error shape (AP-16)
File: middlewares/error_handler.py:16-17
Description: `handle_unexpected` devolve `HTTPException` do Werkzeug como está (`return e`). Rota inexistente, método não permitido e id não numérico em `<int:...>` voltam como página HTML, enquanto os demais erros voltam como `{"erro": ...}`.
Impact: Os clientes recebem dois formatos de erro, e o corpo HTML não é tratado como JSON.
Recommendation: Converter `HTTPException` para `{"erro": e.description}` mantendo `e.code` e os headers, para que o status continue o mesmo (T-07).

### [MEDIUM] Duplicated logic (AP-14)
File: models/product_model.py:1, models/order_model.py:37, validators/order_validator.py:12, validators/order_validator.py:19-22, validators/product_validator.py:23, views/product_views.py:9, views/product_views.py:17, views/user_views.py:12, views/order_views.py:18, views/order_views.py:25, controllers/order_controller.py:30, controllers/order_controller.py:33, controllers/product_controller.py:16, controllers/product_controller.py:46, controllers/user_controller.py:20
Description: O filtro SQL de produto ativo existe em dois lugares: a constante `ACTIVE` em `product_model.py:1` e o literal `COALESCE(ativo, 1) = 1` em `order_model.py:37`. O teste "é int e não é bool" (`isinstance(x, int) and not isinstance(x, bool)`) aparece três vezes nos validators, sem um helper `is_int` ao lado de `is_number`. A leitura de `limit` e `offset` em `request.args.get(...)` e a chamada `*parse_pagination(limit, offset, self.page_limits)` se repetem em 5 views e 6 controllers.
Impact: Mudar a regra de produto ativo ou de paginação em uma cópia deixa as outras com o comportamento antigo.
Recommendation: Exportar `ACTIVE` do `product_model` para o `order_model`. Criar `is_int` em `validators/common.py` e usá-lo nos validators. Centralizar a leitura de paginação em um helper (T-11).

### [LOW] Magic numbers and strings (AP-22)
File: models/order_model.py:120-122, models/order_model.py:126, config/settings.py:20-23
Description: O literal `2` aparece como casas decimais em quatro chamadas `round(..., 2)` do relatório de vendas. O `Settings` mistura defaults em `constants.py` (`DEFAULT_PAGE_SIZE`, `DEFAULT_TOKEN_TTL_SECONDS`) com literais soltos: porta `5000`, host `"127.0.0.1"` e banco `"loja.db"`.
Impact: A regra de arredondamento e os defaults ficam espalhados, e mudar um exige procurar cada cópia.
Recommendation: Criar `MONEY_DECIMALS`, `DEFAULT_PORT`, `DEFAULT_HOST` e `DEFAULT_DATABASE_PATH` em `constants.py` e usá-los nesses pontos (T-14).

================================
Total: 4 findings
================================
```

### 4ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   36 analyzed | ~1166 lines of code

## Summary
CRITICAL: 0 | HIGH: 1 | MEDIUM: 3 | LOW: 1
Deprecated APIs: none found

## Findings

### [HIGH] Non-atomic multi-step writes (AP-10)
File: controllers/user_controller.py:30-32, database/schema.py:17, database/connection.py:29-30, database/seed.py:31-35
Description: O cadastro faz check-then-insert (`find_by_email` em :30 e `create` em :32) sem transação única, e a coluna `email TEXT` (schema.py:17) não tem UNIQUE. Duas requisições simultâneas passam pela checagem e inserem o mesmo email. O seed no boot também é decidido só pela contagem de `produtos` (connection.py:29), mas insere em `usuarios` sem checar existência (seed.py:31-35). Se os produtos sumirem e o app reiniciar, `admin@loja.com` e os demais usuários são duplicados.
Impact: Emails duplicados. `login` precisa iterar várias linhas por email (user_controller.py:38), e a identidade do usuário fica ambígua.
Recommendation: Tornar a unicidade atômica: índice UNIQUE em `usuarios.email` criado de forma segura, mapeando IntegrityError para ConflictError, e seed de usuários idempotente (`INSERT ... WHERE NOT EXISTS` por email) (T-09, T-16).

### [MEDIUM] Missing Input Validation: tipo de `descricao` (AP-15)
File: validators/product_validator.py:37
Description: `dados.get("descricao", "")` é repassado ao banco sem checar o tipo. Um JSON como `{"descricao": ["x"]}` ou `{"descricao": {"a": 1}}` chega ao bind do sqlite3, que só aceita None, int, float, str e bytes.
Impact: A requisição responde 500 genérico em vez de 400 com mensagem clara. Isso também vale para `descricao` numérico ou booleano, que seria gravado em coluna TEXT.
Recommendation: Validar que `descricao` é str (ou ausente) e limitar o tamanho, com 400 em caso contrário (T-11).

### [MEDIUM] Missing Input Validation: inteiros fora do limite de 64 bits (AP-15)
File: validators/common.py:15-20, validators/order_validator.py:8,12,21-22, views/product_views.py:22,32,38, views/order_views.py:22,28, views/user_views.py:16
Description: `offset` (common.py:15) só é checado contra negativo, sem teto. `usuario_id` e `produto_id` do corpo (order_validator.py:12,21-22) só passam por `is_int`, sem faixa. Os ids de path `<int:...>` das rotas também não têm limite. Valores acima de 2^63-1 são vinculados em queries `LIMIT ? OFFSET ?` e `WHERE id = ?`. O sqlite3 do Python levanta OverflowError nesse caso (comportamento não executado nesta fase read-only, será confirmado na validação).
Impact: Entradas ruins viram 500 "Erro interno do servidor" com log de exceção, em vez de 400/404.
Recommendation: Limitar ids e offset à faixa de INTEGER do SQLite no validador e em um conversor/guard comum, retornando 400 (ou 404 para id de path) (T-11).

### [MEDIUM] Duplicated Logic (AP-14)
File: views/order_views.py:14,20,26,32,37, views/product_views.py:12,20,24,30,36,42, views/user_views.py:14,19,24,29, views/system_views.py:33,40,41, validators/product_validator.py:10-13
Description: O envelope `jsonify({"dados": ..., "sucesso": True, ...}), <status>` é montado à mão em 18 pontos das views. `validate_product` (product_validator.py:10-13) reimplementa a regra de `require_body` (common.py:32-36) só para trocar a mensagem do caso não-dict.
Impact: Mudar o envelope ou a regra de corpo exige editar várias cópias, e o comportamento diverge entre elas.
Recommendation: Extrair um helper único de resposta de sucesso para as views e reaproveitar `require_body` com a mensagem como parâmetro, mantendo as mensagens atuais (T-11).

### [LOW] Dead code / log stubs (AP-24)
File: controllers/order_controller.py:22-24, controllers/order_controller.py:39-42
Description: Os logs afirmam "notificações email/sms/push enfileiradas", "Preparar envio" e "Devolver estoque", mas nada disso é executado. `update_status` só atualiza a coluna `status`, e o estoque não é devolvido no cancelamento.
Impact: Os logs enganam quem opera o sistema e escondem o comportamento real (o cancelamento não repõe estoque).
Recommendation: Remover os stubs de log que descrevem ações inexistentes, mantendo o log do fato ocorrido (pedido criado, status alterado). Não implementar devolução de estoque, para preservar o contrato (T-14).

================================
Total: 5 findings
================================
```

### 5ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   37 analyzed | ~1207 lines of code

## Summary
CRITICAL: 0 | HIGH: 0 | MEDIUM: 4 | LOW: 2
Deprecated APIs: none found

## Findings

### [MEDIUM] Non-atomic multi-step writes (AP-10)
File: models/product_model.py:35-44
Description: ProductModel.delete faz SELECT em itens_pedido e depois DELETE/UPDATE em produtos dentro de `with db:`, sem BEGIN IMMEDIATE. O SELECT não abre transação no sqlite3, então a checagem e a escrita não são atômicas.
Impact: Se um pedido referenciar o produto entre o SELECT e o DELETE, a FK (PRAGMA foreign_keys = ON) levanta sqlite3.IntegrityError e o cliente recebe 500 genérico, em vez de o produto ser desativado.
Recommendation: Abrir a transação de escrita antes da checagem (BEGIN IMMEDIATE, como já é feito em OrderModel.create) para que verificar e apagar/desativar sejam um único passo atômico (T-09).

### [MEDIUM] Missing input validation (AP-15)
File: controllers/system_controller.py:31-35, models/system_model.py:36-46
Description: run_query só testa se `sql` é truthy. Um valor não string, como {"sql": 5} ou {"sql": ["x"]}, passa e chega a `db.execute(sql)`/`sql.strip()`, que levantam TypeError/AttributeError, e não sqlite3.Error.
Impact: Entrada inválida vira 500 "Erro interno do servidor" e erro logado, em vez de 400 "Query não informada/inválida". O endpoint já exige o token de admin, então o impacto é só de robustez.
Recommendation: Validar que `sql` é str não vazia no controller/validator e responder 400 (T-11).

### [MEDIUM] Misplaced responsibility (AP-19)
File: models/order_model.py:113-117, models/order_model.py:19-31, 45-52, controllers/order_controller.py:18-20
Description: A regra de negócio das faixas de desconto (SALES_DISCOUNT_TIERS, loop em sales_report) está dentro do model. create devolve erros em banda como dicts {"erro": ...} e o controller os traduz para ValidationError, em vez de o model lançar erros tipados.
Impact: A regra de desconto não é testável sem banco. O contrato de erro em banda é frágil, porque a ausência da chave "erro" decide o fluxo.
Recommendation: O model devolve só os agregados (contagem, soma e contagens por status), e o controller aplica as faixas de desconto. Em OrderModel.create, levantar ValidationError/NotFoundError em vez de dict "erro" (T-03, T-07).

### [MEDIUM] Duplicated logic (AP-14)
File: controllers/product_controller.py:19-23, controllers/product_controller.py:31-34, controllers/product_controller.py:36-40
Description: O bloco "buscar produto, se não existir lançar NotFoundError('Produto não encontrado')" aparece três vezes (get, update, delete), com a mensagem repetida como literal.
Impact: Uma mudança na regra ou na mensagem precisa ser feita em três lugares, e as cópias podem divergir (a de get já carrega {"sucesso": False} e as outras não).
Recommendation: Extrair um helper privado `_require(produto_id)` no controller, com uma única definição, mantendo as chaves de erro de cada rota (T-11).

### [LOW] Magic numbers and strings (AP-22)
File: controllers/order_controller.py:20, controllers/product_controller.py:22, controllers/user_controller.py:47, config/settings.py:35
Description: O dict `{"sucesso": False}` é repetido como literal de envelope de erro em três controllers. `secrets.token_hex(32)` usa o literal 32 para o tamanho da chave.
Impact: O formato do envelope de erro está espalhado e sem nome. O tamanho da chave está escondido num literal.
Recommendation: Extrair constantes nomeadas em constants.py, como o extra de erro de falha e SECRET_KEY_BYTES (T-14).

### [LOW] Poor naming (AP-23)
File: controllers/product_controller.py:14, controllers/user_controller.py:18
Description: Os métodos `list` de ProductController e UserController têm o nome do builtin `list`. Dentro do corpo da classe, o nome passa a apontar para o método.
Impact: Sombreia o builtin dentro do namespace da classe e confunde quem lê. Qualquer uso de `list(...)` no corpo da classe quebraria.
Recommendation: Renomear para `list_all` (como já nos models) e atualizar os blueprints (T-14).

================================
Total: 6 findings
================================
```

### 6ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   37 analyzed | ~1208 lines of code

## Summary
CRITICAL: 0 | HIGH: 0 | MEDIUM: 3 | LOW: 2
Deprecated APIs: none found

## Findings

### [MEDIUM] Duplicated Logic (AP-14)
File: config/settings.py:12-16, database/seed.py:17-22
Description: A lista dos três e-mails de seed (`admin@loja.com`, `joao@email.com`, `maria@email.com`) existe duas vezes: em `SEED_PASSWORDS` (settings) e em `SEED_USERS` (seed). O `seed()` filtra com `if email in passwords`, então um e-mail que mude em só uma das listas faz o usuário ser pulado sem erro.
Impact: As duas cópias podem divergir, e o usuário de seed some em silêncio.
Recommendation: Manter uma única definição dos usuários de seed (nome, e-mail, tipo, variável de env, senha demo) e derivar dela a leitura de senhas e o insert (T-11).

### [MEDIUM] Missing Input Validation (AP-15)
File: validators/product_validator.py:19-23, validators/user_validator.py:8-15
Description: `descricao` aceita qualquer comprimento (só `nome` tem máximo, `PRODUCT_NAME_MAX`). Em `_text_fields`, `nome` só com espaços (`"   "`) passa no `all(values)` e é gravado, e o mesmo vale para `nome` de produto com 2 espaços (`PRODUCT_NAME_MIN`).
Impact: Dados vazios na prática entram no banco, e `descricao` só é limitada pelo `MAX_CONTENT_LENGTH` de 1 MB.
Recommendation: Aplicar `strip()` na checagem de presença/tamanho mínimo e adicionar um máximo para `descricao` em constantes (T-11).

### [MEDIUM] Misplaced Responsibility (AP-19)
File: controllers/system_controller.py:31-37
Description: `run_query` valida o corpo inline (`isinstance(dados, dict)`, `not sql`, `isinstance(sql, str)`). Os outros controllers delegam essa validação à camada `validators/`.
Impact: Regras de validação ficam em dois lugares e fora do padrão da camada.
Recommendation: Mover para `validators/system_validator.py` (`validate_query`) mantendo as mesmas mensagens e status (T-03, T-11).

### [LOW] Magic Numbers and Strings (AP-22)
File: models/product_model.py:43, database/schema.py:11
Description: A desativação grava o literal `ativo = 0` e o schema usa `DEFAULT 1`, enquanto a leitura usa a constante nomeada `ACTIVE` (`COALESCE(ativo, 1) = 1`). O significado dos flags 0/1 está espalhado.
Impact: A regra "ativo" está definida em três pontos, sem nome para o estado inativo.
Recommendation: Extrair constantes `PRODUCT_ACTIVE`/`PRODUCT_INACTIVE` e usá-las nos três pontos (T-14).

### [LOW] Poor Naming (AP-23)
File: controllers/order_controller.py:38-49
Description: A variável `t` guarda o dicionário de totais de `sales_totals()` e é usada em 5 linhas do relatório.
Impact: Nome críptico, difícil de ler e de buscar.
Recommendation: Renomear para `totais` (T-14).

================================
Total: 5 findings
================================
```

### 7ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   38 analyzed | ~1218 lines of code

## Summary
CRITICAL: 0 | HIGH: 0 | MEDIUM: 0 | LOW: 0
Deprecated APIs: none found

## Findings

Nenhum achado real após a varredura de todas as 25 entradas do catálogo contra todos os arquivos.

================================
Total: 0 findings
================================
```

O code-smells-project chegou a 0 findings na 7ª rodada e não precisou das rodadas seguintes.
