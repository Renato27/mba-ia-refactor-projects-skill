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
