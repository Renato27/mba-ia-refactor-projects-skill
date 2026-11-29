# Relatório de auditoria: ecommerce-api-legacy

Saída da Fase 2 da skill `/refactor-arch` (Claude Code, modelo Sonnet), executada em `ecommerce-api-legacy/` antes de qualquer modificação. Log completo: [`logs/run-project-2-phase1-2.txt`](logs/run-project-2-phase1-2.txt).

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js + Express 4.18 (sqlite3 5.1)
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 5 | HIGH: 6 | MEDIUM: 5 | LOW: 4
Deprecated APIs: none found

## Findings

### [CRITICAL] Hardcoded Credentials (AP-01)
File: src/utils.js:1-7
Description: O objeto `config` define como literais `dbUser`, `dbPass` (senha de produção), `paymentGatewayKey` (chave live do gateway, prefixo `pk_live_`) e `smtpUser`.
Impact: Quem tem acesso ao repositório obtém as credenciais; remover a linha depois não as revoga do histórico do git.
Recommendation: Criar módulo de configuração que lê tudo de variáveis de ambiente, sem defaults secretos (T-01).

### [CRITICAL] God Class / God Module (AP-03)
File: src/AppManager.js:4-139
Description: A classe `AppManager` abre o banco (7), cria o schema e o seed (10-23), registra as rotas (25-138) e implementa checkout, relatório e exclusão de usuário.
Impact: Nada pode ser testado ou alterado isoladamente; qualquer mudança arrisca todos os domínios.
Recommendation: Separar em config, database, models (user, course, enrollment, payment, audit), controllers e routes (T-03, T-15).

### [CRITICAL] Insecure Password Storage (AP-04)
File: src/utils.js:17-23, src/AppManager.js:18, src/AppManager.js:68-69
Description: `badCrypto` repete 10.000 vezes o base64 dos 2 primeiros caracteres e devolve 10 caracteres; a saída depende só dos 2 primeiros caracteres da senha. O usuário seed é inserido com senha em texto puro ('123') e novos usuários recebem esse hash fraco, com senha padrão '123456'.
Impact: Colisões triviais e hashes reversíveis; um vazamento do banco expõe todas as credenciais.
Recommendation: Hash com `node:crypto` (scrypt com salt), com migração do formato legado para o seed continuar válido (T-04).

### [CRITICAL] Sensitive Data Exposure (AP-05)
File: src/AppManager.js:45
Description: O `console.log` imprime o número completo do cartão (`cc`) junto com `config.paymentGatewayKey`.
Impact: Dados de cartão e chave do gateway vão para os logs (violação de PCI/LGPD).
Recommendation: Remover o dado sensível do log e registrar apenas um identificador mascarado (T-05, T-13).

### [CRITICAL] Unauthenticated Destructive/Admin Endpoints (AP-06)
File: src/AppManager.js:80, src/AppManager.js:131-137
Description: `GET /api/admin/financial-report` expõe nomes de alunos e receita, e `DELETE /api/users/:id` apaga qualquer usuário, ambos sem autenticação ou autorização.
Impact: Qualquer chamador anônimo lê dados financeiros e apaga usuários.
Recommendation: Proteger por middleware que exige token vindo da configuração (T-06).

### [HIGH] Business Logic in Controllers (AP-07)
File: src/AppManager.js:28-78, src/AppManager.js:80-129
Description: Os handlers de checkout e de relatório decidem aprovação do pagamento (`cc.startsWith("4")`), criam usuário, calculam receita e acessam o banco diretamente.
Impact: As regras não são reutilizáveis nem testáveis sem HTTP.
Recommendation: Extrair para services/models e deixar a rota só mapear request/response (T-03, T-15).

### [HIGH] Global Mutable State (AP-08)
File: src/utils.js:9-10, src/utils.js:12-15, src/utils.js:25
Description: `globalCache` e `totalRevenue` são variáveis de módulo mutáveis; `logAndCache` escreve no cache global (chamada em AppManager.js:59) e ambas são exportadas.
Impact: Estado compartilhado entre requisições, que contamina testes e é impossível de trocar por ambiente.
Recommendation: Remover o estado global ou encapsulá-lo em um componente injetável (T-10).

### [HIGH] Tight Coupling Without Dependency Injection (AP-09)
File: src/AppManager.js:6-8, src/AppManager.js:1-2, src/app.js:8-10
Description: O construtor de `AppManager` abre `new sqlite3.Database(':memory:')`, importa `config` e utilitários diretamente, e `app.js` instancia a classe sem injetar nada.
Impact: Não dá para trocar o banco ou o gateway de pagamento, nem testar com dublês.
Recommendation: Criar a conexão em um módulo database e injetá-la em models/services (T-10, T-03).

### [HIGH] Non-Atomic Multi-Step Writes / Callback Pyramid (AP-10)
File: src/AppManager.js:37-77, src/AppManager.js:83-128
Description: O checkout encadeia INSERT de usuário, enrollment, payment e audit_log em callbacks aninhados 6 níveis, sem transação. O callback do audit_log ignora `err` (linha 57), e no relatório `err` não é checado nas linhas 92, 104 e 106.
Impact: Falha no meio deixa matrícula sem pagamento ou usuário órfão; erros silenciosos; o relatório quebra se `enrollments` vier `undefined`.
Recommendation: Envolver as escritas em transação (BEGIN/COMMIT/ROLLBACK) e promisificar para fluxo linear com tratamento de erro (T-09).

### [HIGH] Insecure Runtime Configuration (AP-11)
File: src/utils.js:6, src/app.js:12
Description: A porta é o literal `3000` em `config.port` e `app.listen(config.port, ...)` não aceita `PORT` do ambiente.
Impact: Impossível configurar por ambiente; conflito de porta exige editar o código.
Recommendation: Ler `PORT` do ambiente com default 3000 no módulo de configuração (T-01, T-15).

### [HIGH] Missing Authorization (AP-12)
File: src/AppManager.js:40-41, src/AppManager.js:66-74
Description: Se o e-mail informado já existe, o checkout usa o usuário existente sem verificar `pwd` (a senha só é usada para criar contas novas).
Impact: Qualquer pessoa matricula e gera pagamento em nome de outro usuário só sabendo o e-mail.
Recommendation: Verificar a senha do usuário existente com o hash seguro antes de prosseguir (T-06, T-04). Isso muda o contrato, então entra em "Intentional Behavior Changes".

### [MEDIUM] N+1 Queries (AP-13)
File: src/AppManager.js:89-125
Description: Para cada curso o relatório consulta `enrollments`, e para cada matrícula consulta `users` e `payments` (1 + N + 2M queries).
Impact: A latência cresce com o número de matrículas.
Recommendation: Substituir por uma consulta com JOIN (T-08).

### [MEDIUM] Missing Input Validation (AP-15)
File: src/AppManager.js:29-35, src/AppManager.js:46, src/AppManager.js:132
Description: O checkout só verifica presença de `usr`, `eml`, `c_id` e `card`. `cc.startsWith` lança TypeError se `card` não for string, e dentro do callback do sqlite isso derruba o processo. E-mail e `c_id` não são validados em formato ou tipo.
Impact: Entrada malformada causa queda do processo ou dados inconsistentes.
Recommendation: Validar tipo e formato na borda, mantendo as respostas atuais para os casos já tratados (T-11).

### [MEDIUM] No Centralized Error Handler / Inconsistent Errors (AP-16)
File: src/AppManager.js:35, 38, 41, 48, 51, 55, 70, 84, 133-136
Description: Cada rota responde erros com `res.status(n).send("texto")` ad hoc, sem middleware global `(err, req, res, next)`. `DELETE` ignora `err` e responde sempre com mensagem de sucesso.
Impact: Falhas silenciosas, formatos de erro inconsistentes e nenhum ponto único de tratamento.
Recommendation: Adicionar handler de erro central e usar erros tipados, preservando status e corpo atuais (T-07).

### [MEDIUM] Orphaned Data on Delete (AP-18)
File: src/AppManager.js:131-137, src/AppManager.js:12-16
Description: `DELETE FROM users` não remove `enrollments` nem `payments` (a própria resposta diz que "ficaram sujos"), e o schema não tem FOREIGN KEY nem `PRAGMA foreign_keys`.
Impact: Registros dangling distorcem o relatório (exibe 'Unknown') e vazam dados.
Recommendation: Excluir os filhos na mesma transação ou declarar FKs com cascade (T-16).

### [MEDIUM] Missing Pagination (AP-20)
File: src/AppManager.js:83, src/AppManager.js:92
Description: `SELECT * FROM courses` e `SELECT * FROM enrollments WHERE course_id = ?` devolvem tudo, sem limit/offset. Mantido em MEDIUM porque as matrículas crescem sem limite.
Impact: Memória e latência crescem com os dados.
Recommendation: Adicionar paginação opcional com defaults que preservem a resposta atual (T-08).

### [LOW] Console Logging Instead of a Logger (AP-21)
File: src/AppManager.js:45, src/utils.js:13, src/app.js:13
Description: Uso de `console.log` para log de processamento, cache e inicialização.
Impact: Sem níveis nem estrutura, e já vaza dados no caso da linha 45.
Recommendation: Usar um logger mínimo centralizado (T-13).

### [LOW] Magic Numbers and Strings (AP-22)
File: src/utils.js:19-22, src/AppManager.js:46, src/AppManager.js:68
Description: Literais sem nome: `10000`, `substring(0, 2)`, `substring(0, 10)`, prefixo de cartão `"4"`, status `"PAID"`/`"DENIED"` repetidos, senha padrão `"123456"`.
Impact: A regra fica escondida e mudar exige caçar cada cópia.
Recommendation: Extrair constantes nomeadas (T-14).

### [LOW] Poor Naming (AP-23)
File: src/AppManager.js:29-33, src/AppManager.js:90, src/AppManager.js:102
Description: Variáveis crípticas `u`, `e`, `p`, `cid`, `cc`, `c`, `enr` e o alias `self`; `badCrypto` descreve a qualidade, não a função.
Impact: Leitura difícil e risco de erro.
Recommendation: Renomear para nomes de domínio, sem alterar os nomes dos campos da API (`usr`, `eml`, `pwd`, `c_id`, `card`) (T-14).

### [LOW] Unused Imports and Dead Code (AP-24)
File: src/AppManager.js:2, src/utils.js:3-5, src/utils.js:9-10, src/utils.js:25
Description: `totalRevenue` é importado e nunca usado (e não é lido em lugar nenhum), `globalCache` é só escrito, e `dbUser`, `dbPass` e `smtpUser` do config nunca são lidos.
Impact: Ruído e falsas dependências.
Recommendation: Remover o código morto (T-14).

================================
Total: 20 findings
================================
```

## Rodadas seguintes

Depois da refatoração rodei a skill de novo sobre o código já refatorado, para conferir o que tinha sobrado. Os relatórios abaixo são a Fase 2 de cada rodada. Todos os findings de cada uma foram corrigidos na Fase 3 seguinte e validados de novo contra o baseline do código original.

### 2ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy (Frankenstein LMS)
Stack:   Node.js + Express 4.18
Files:   25 analyzed | ~499 lines of code

## Summary
CRITICAL: 1 | HIGH: 2 | MEDIUM: 4 | LOW: 1
Deprecated APIs: none found

## Findings

### [CRITICAL] Hardcoded Credentials (AP-01)
File: src/config/index.js:7, src/constants.js:3, src/controllers/checkout.controller.js:40
Description: `seedPassword` cai no literal '123' quando `SEED_USER_PASSWORD` não está definida, e o usuário semeado (leonan@fullcycle.com.br) recebe essa senha. `DEFAULT_NEW_USER_PASSWORD = '123456'` é atribuída a toda conta registrada sem `pwd`. Ambas são senhas fixas, públicas no repositório, que funcionam em produção.
Impact: Quem conhece o e-mail de uma conta criada sem senha (ou o usuário semeado) autentica no checkout com a senha conhecida e passa a matricular/agir em nome dela.
Recommendation: Remover os literais (T-01): exigir `SEED_USER_PASSWORD` ou gerar senha aleatória no boot, e gerar senha aleatória irrecuperável (`crypto.randomBytes`) para contas registradas sem `pwd`, sem alterar rotas nem respostas (T-04).

### [HIGH] Non-atomic Multi-step Writes (AP-10)
File: src/controllers/checkout.controller.js:14-22, src/database/index.js:32-48
Description: No checkout o usuário novo é gravado (`register`, linha 42) antes da cobrança (linha 19) e da transação de matrícula/pagamento (linhas 52-57). Pagamento recusado ou falha em `enroll` deixa o usuário criado sem matrícula. Além disso, `Database.transaction` usa uma única conexão e o próprio comentário `shortcut:` (linha 33) admite que consultas de outras requisições podem cair dentro da transação aberta (e sofrer COMMIT/ROLLBACK junto).
Impact: Linhas órfãs em `users`; sob requisições concorrentes, escritas de outra requisição podem ser desfeitas ou confirmadas indevidamente.
Recommendation: Cobrar antes de criar usuário e cobrir registro + matrícula + pagamento numa única transação; isolar transações em conexão própria ou serializar todas as escritas pela fila de `Database` (T-09).

### [HIGH] Insecure Runtime Configuration (AP-11)
File: src/app.js:13, src/config/index.js:1-9, src/createApp.js:24
Description: `listen(config.port, ...)` não recebe host e portanto escuta em todas as interfaces; não existe `HOST` em `loadConfig`. `createApp` não desabilita o cabeçalho `X-Powered-By` do Express (nenhum `app.disable('x-powered-by')`).
Impact: A API fica exposta em todas as interfaces por padrão e anuncia o framework a qualquer cliente.
Recommendation: Adicionar `HOST` na config (padrão restritivo, sobrescrevível por env) e desabilitar `x-powered-by` no composition root (T-01, T-15).

### [MEDIUM] Missing Input Validation (AP-15)
File: src/validators/checkout.validator.js:6-10, src/routes/user.routes.js:6-7
Description: `c_id` só precisa ser truthy: objeto/array chega ao bind do SQLite em `CourseModel.findActiveById` e vira 500. `eml` não tem checagem de formato; `usr`, `eml`, `pwd` e `card` não têm limite de tamanho nem `card` formato numérico. `req.params.id` de `DELETE /api/users/:id` não é validado (id não numérico responde 200 "Usuário deletado...").
Impact: Erros 500 por entrada malformada, dados inválidos persistidos e respostas enganosas.
Recommendation: Validar tipo/formato/tamanho de `c_id`, `eml`, `usr`, `pwd`, `card` e do `:id` com 400 ('Bad Request'), mantendo aceitos os valores válidos de hoje (T-11).

### [MEDIUM] Broad Exception Handling / Leaked Internals (AP-16)
File: src/middlewares/errorHandler.js:11
Description: Erros com `status < 500` (ex.: corpo JSON inválido) são repassados ao handler padrão do Express. O `finalhandler` instalado devolve `err.stack` quando `NODE_ENV` não é 'production' (node_modules/finalhandler/index.js:176-178). O formato também difere do texto puro dos demais erros.
Impact: Stack trace com caminhos internos vaza para o cliente e o formato de erro fica inconsistente.
Recommendation: Tratar esses erros no handler central, respondendo texto puro com o mesmo status e sem stack (T-07).

### [MEDIUM] Missing Pagination on List Endpoints (AP-20)
File: src/validators/pagination.validator.js:12, src/models/enrollment.model.js:10-21
Description: `parsePagination` usa `limit: -1` (sem limite) quando `limit` não é enviado; `reportRows` pagina só cursos e traz todas as matrículas de cada curso. Severidade mantida em MEDIUM: o dado cresce com cada checkout, embora o endpoint seja administrativo.
Impact: Memória e latência do relatório crescem sem teto com o volume de matrículas.
Recommendation: Definir tamanho de página padrão e máximo (constantes em config/constants) que não altera a resposta enquanto houver menos registros que o limite (T-08).

### [MEDIUM] Misplaced Responsibility (AP-19)
File: src/models/enrollment.model.js:10-21, src/controllers/checkout.controller.js:32-47
Description: `EnrollmentModel.reportRows` consulta `courses`, `users` e `payments` (entidades de outros models). `CheckoutController` implementa `authenticate` e `register` de usuário, regra do domínio de usuários, e recebe `db` apenas para abrir transação.
Impact: Difícil localizar e testar regras de usuário e de relatório; acoplamento do controller ao handle de banco.
Recommendation: Mover a consulta do relatório para um model/read-model próprio e a autenticação/registro para o `UserController`/model de usuário, deixando o checkout só orquestrar (T-03).

### [LOW] Magic Numbers and Strings (AP-22)
File: src/controllers/report.controller.js:19-20, src/controllers/checkout.controller.js:50,54, src/database/index.js:68-73
Description: Literais 'Unknown' e `0` no relatório; 'Erro Matrícula' e 'Erro Pagamento' usados como chaves de lógica e corpo de resposta; seed com ids fixos (`VALUES (1, 1)`) e preços/valores repetidos (997.0, 497.0, 997.00).
Impact: Significado escondido; mudar uma regra exige caçar cada cópia.
Recommendation: Extrair constantes nomeadas e derivar os ids do seed dos `lastID` retornados (T-14).

================================
Total: 8 findings
================================
```

### 3ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js + Express 4.18
Files:   28 analyzed | ~708 lines of code

## Summary
CRITICAL: 0 | HIGH: 0 | MEDIUM: 2 | LOW: 2
Deprecated APIs: none found

## Findings

### [MEDIUM] Misplaced Responsibility (AP-19)
File: src/controllers/checkout.controller.js:6, src/controllers/checkout.controller.js:17, src/controllers/checkout.controller.js:38, src/controllers/user.controller.js:10-34
Description: `UserController` guarda regras de domínio que não são handlers HTTP (`identify`, `authenticate`, `register`: verificação de senha, hash, corrida de e-mail). O `CheckoutController` recebe `userController` por injeção e chama esses métodos, ou seja, um controller depende de outro controller.
Impact: A regra de identidade/cadastro não pode ser reutilizada nem testada sem passar pela camada de controllers. O acoplamento horizontal entre controllers borra as camadas.
Recommendation: Extrair `identify/authenticate/register` para um service de usuários (`services/user.service.js`), injetado em `UserController` e `CheckoutController`, deixando os controllers só com orquestração (T-03, T-15).

### [MEDIUM] Duplicated Logic (AP-14)
File: src/validators/checkout.validator.js:8, src/validators/checkout.validator.js:13-18, src/validators/user.validator.js:3-6, src/validators/pagination.validator.js:3-7
Description: O mesmo parse de inteiro positivo (`/^\d+$/` seguido de `Number.isSafeInteger`) está reimplementado em três validators (`parseCourseId`, `parseUserId`, `parseOptionalInt`), cada um com sua regex e seu `throw new ValidationError('Bad Request')`.
Impact: Uma correção de regra de id (por exemplo, limites) tem de ser replicada em três lugares, e o comportamento pode divergir.
Recommendation: Centralizar o parse de inteiro não negativo num helper único de validators e reutilizá-lo nos três (T-11).

### [LOW] Magic Numbers and Strings (AP-22)
File: src/validators/checkout.validator.js:28, src/validators/pagination.validator.js:5, src/validators/user.validator.js:4, src/middlewares/auth.js:26, src/middlewares/auth.js:33, src/middlewares/auth.js:37, src/config/index.js:28, src/config/index.js:30, src/utils/password.js:9, src/routes/user.routes.js:9
Description: As strings `'Bad Request'` (3 arquivos) e `'Forbidden'` (3 vezes) estão repetidas como literais. Os tamanhos de bytes `16` (`randomSecret(16)`, salt de `randomBytes(16)`) e `32` (`randomSecret(32)`) estão soltos. A mensagem longa de resposta do DELETE está escrita dentro do arquivo de rota.
Impact: Mudar uma mensagem ou um tamanho exige caçar cada cópia. O significado dos números não é visível.
Recommendation: Mover as mensagens para `ERROR_MESSAGES`/`constants.js` e nomear os tamanhos (`SALT_BYTES`, `NEW_USER_PASSWORD_BYTES`, `SECRET_KEY_BYTES`) (T-14).

### [LOW] Poor Naming (AP-23)
File: src/database/index.js:67, src/models/user.model.js:5, src/models/user.model.js:14, src/controllers/user.controller.js:17
Description: A coluna `users.pass` e o campo `user.pass` têm nome críptico, e hoje guardam um hash scrypt e não uma senha.
Impact: O nome induz a pensar em senha em texto puro e dificulta leitura e auditoria. Os campos de request (`usr`, `eml`, `pwd`, `c_id`) também são crípticos, mas fazem parte do contrato público e ficam como estão.
Recommendation: Renomear a coluna e o campo para `password_hash` (schema é criado no boot, sem dados legados a migrar) (T-14).

================================
Total: 4 findings
================================
```

### 4ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js + Express 4.18
Files:   30 analyzed | ~745 lines of code

## Summary
CRITICAL: 0 | HIGH: 0 | MEDIUM: 1 | LOW: 1
Deprecated APIs: none found

## Findings

### [MEDIUM] Orphaned data / missing referential integrity (AP-18)
File: src/database/index.js:67
Description: A tabela `users` é criada sem UNIQUE em `email`. O checkout (`src/services/user.service.js:25-27`) evita e-mails duplicados só com `findByEmail` dentro da transação, e isso depende do mutex em memória de `Database` (`src/database/index.js:33-37`). As FKs e o ON DELETE CASCADE de `enrollments` e `payments` já estão corretos (linhas 69-79).
Impact: Se mais de um processo usar o mesmo `DATABASE_PATH`, ou se alguém inserir direto no banco, podem existir dois usuários com o mesmo e-mail. Depois disso `findByEmail` devolve um deles arbitrariamente e o login do checkout fica ambíguo.
Recommendation: Declarar `email TEXT UNIQUE` (ou criar um índice único) no schema e manter o tratamento da corrida em `register` (T-16).

### [LOW] Magic Numbers (AP-22)
File: src/utils/token.js:7, src/utils/token.js:18, src/config/index.js:22-23
Description: O literal `1000` (ms para segundos) aparece sem nome em `signToken` e `verifyToken`. A porta `3000` e o host `'127.0.0.1'` estão inline em `loadConfig`, enquanto os demais padrões do mesmo arquivo já são constantes nomeadas.
Impact: Regra implícita e inconsistente com o resto do módulo; mudar um padrão exige caçar o literal.
Recommendation: Extrair `MS_PER_SECOND` em `src/constants.js`, e `DEFAULT_PORT` e `DEFAULT_HOST` em `src/config/index.js` (T-14).

================================
Total: 2 findings
================================
```

### 5ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js + Express 4.18 (SQLite)
Files:   30 analyzed | ~752 lines of code

## Summary
CRITICAL: 0 | HIGH: 0 | MEDIUM: 1 | LOW: 1
Deprecated APIs: none found

## Findings

### [MEDIUM] Misplaced Responsibility (AP-19)
File: src/database/index.js:65-96, src/middlewares/errorHandler.js:6
Description: `initSchema` no módulo de banco mistura DDL (linhas 66-80) com dados demo de domínio (cursos, usuário, matrícula e pagamento, linhas 82-95). Para isso o módulo importa `hashPassword` de utils e `PAYMENT_STATUS` das constantes de domínio. Além disso, `asyncHandler` (linha 6) está em `errorHandler.js`, embora seja um wrapper de rotas e não trate erros.
Impact: A camada de infraestrutura passa a conhecer regras e fixtures do domínio. Trocar ou desligar o seed exige editar o módulo de conexão e schema, e quem procura `asyncHandler` não o encontra pelo nome do arquivo.
Recommendation: Mover o seed para um módulo próprio (`src/database/seed.js`) chamado por `app.js` depois de `initSchema`. Mover `asyncHandler` para `src/middlewares/asyncHandler.js` (T-03).

### [LOW] Magic Numbers (AP-22)
File: src/services/paymentGateway.service.js:7, src/middlewares/errorHandler.js:13, 15, src/routes/checkout.routes.js:9, src/database/index.js:84, src/models/course.model.js:5
Description: Literais sem nome: `card.slice(-4)` (quantidade de dígitos do cartão exibidos no log), `err.status < 500` e `res.status(500)`, `res.status(200)`, e a flag `active` escrita como `1` no INSERT de cursos (linha 84) e em `active = 1` na consulta de curso (linha 5).
Impact: O significado fica implícito. Mudar o número de dígitos mascarados, o limite de erro de servidor ou a convenção da flag exige caçar cada cópia.
Recommendation: Extrair constantes nomeadas em `src/constants.js`, como `CARD_LOG_DIGITS`, `HTTP_STATUS` e `COURSE_ACTIVE` (T-14).

================================
Total: 2 findings
================================
```

### 6ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy (desafio-arquitetura-ia-boilerplate)
Stack:   Node.js + Express ^4.18.2
Files:   32 analyzed | ~770 lines of code

## Summary
CRITICAL: 0 | HIGH: 0 | MEDIUM: 0 | LOW: 1
Deprecated APIs: none found

## Findings

### [LOW] Unused Imports and Dead Code (AP-24)
File: src/config/index.js:23
Description: `loadConfig` retorna o campo `production` (shorthand na linha 23), mas nenhum arquivo lê `config.production`. A variável local é usada só em `devFallback` (linha 20).
Impact: Campo morto no objeto de configuração sugere um uso que não existe.
Recommendation: Remover `production,` do objeto retornado e manter só a variável local (T-14).

================================
Total: 1 findings
================================
```

### 7ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js + Express 4.18
Files:   32 analyzed | ~769 lines of code

## Summary
CRITICAL: 0 | HIGH: 2 | MEDIUM: 1 | LOW: 0
Deprecated APIs: none found

## Findings

### [HIGH] Fake/forgeable auth tokens and missing authorization (AP-12)
File: src/database/index.js:59, src/middlewares/auth.js:22-23, src/utils/token.js:7-10
Description: O token assinado carrega só `<userId>.<exp>.<hmac>`, e `authenticate` aceita o token se `users.exists(userId)` for verdadeiro. A tabela `users` é criada com `id INTEGER PRIMARY KEY` sem `AUTOINCREMENT`, então o SQLite pode reaproveitar o id do maior rowid depois de um DELETE.
Impact: Se o último usuário (id N) é apagado em `DELETE /api/users/:id` e um novo cadastro recebe o id N, o token antigo do usuário apagado passa a autenticar como o novo usuário até expirar (`tokenTtlSeconds`, 3600 s por padrão). Ele consegue apagar a conta alheia (`requireSelfOrAdmin`). O reaproveitamento de rowid segue a documentação do SQLite sobre AUTOINCREMENT, que não reconsultei nesta sessão. Phase 3 deve cobri-lo com um teste contra o SQLite real.
Recommendation: Impedir o reuso de id (`INTEGER PRIMARY KEY AUTOINCREMENT`) e/ou amarrar o token a um atributo imutável do usuário, como parte do hash da senha ou uma versão de sessão, verificado em `authenticate` (T-06, T-04).

### [HIGH] Non-atomic multi-step writes (AP-10)
File: src/database/index.js:57-73, src/database/seed.js:10-25, src/config/index.js:25, src/app.js:9-11, src/app.js:26-29
Description: `initSchema` usa `CREATE TABLE` sem `IF NOT EXISTS`, e `seedDemoData` faz de 3 a 5 `INSERT` (cursos, usuário, matrícula, pagamento) sem transação nem checagem de existência. `DATABASE_PATH` aceita um arquivo, mas só `:memory:` funciona: no segundo boot com um arquivo, `CREATE TABLE users` falha (tabela já existe) e `main().catch` encerra o processo com código 1. A falha no meio do seed deixa dados parciais, como curso sem usuário demo ou matrícula sem pagamento. A conclusão vem da leitura do código; não executei o app, pois a fase é somente leitura.
Impact: Persistir o banco em arquivo torna a aplicação impossível de reiniciar, e uma falha parcial no boot deixa o seed incompleto.
Recommendation: Criar o schema com `CREATE TABLE IF NOT EXISTS`, rodar o seed dentro de `db.transaction` e torná-lo idempotente (só semear quando `courses`/`users` estiverem vazios ou por `INSERT OR IGNORE`), preservando o auto-create e o seed no boot (T-09).

### [MEDIUM] Broad exception handling / swallowed errors (AP-16)
File: src/database/index.js:45-52
Description: No `catch` de `transaction`, `await tx.run('ROLLBACK')` roda antes de `throw err`. Se o `ROLLBACK` falhar, por exemplo quando o SQLite já desfez a transação sozinho após um erro grave (a documentação do `ROLLBACK` no SQLite não foi reconsultada), o erro do `ROLLBACK` substitui o `err` original.
Impact: A causa raiz some. O controller e o logger registram "cannot rollback" no lugar da falha real, e o diagnóstico fica enganoso.
Recommendation: Envolver o `ROLLBACK` em try/catch próprio, registrar a falha dele e relançar sempre o erro original (T-07).

================================
Total: 3 findings
================================
```

### 8ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js + Express ^4.18.2
Files:   33 analyzed | ~842 lines of code

## Summary
CRITICAL: 0 | HIGH: 1 | MEDIUM: 0 | LOW: 1
Deprecated APIs: none found

## Findings

### [HIGH] Non-atomic multi-step writes / callback pyramid (AP-10)
File: src/services/user.service.js:25-28, src/controllers/checkout.controller.js:36-38, src/database/index.js:38-39
Description: O cadastro do usuário novo roda dentro de runInTransaction: UserService.register chama hashPassword (scrypt, CPU) na linha 28 enquanto a transação está aberta. Database.transaction segura o mutex da conexão única (#exclusive) até o COMMIT, então nenhuma outra requisição acessa o banco durante o hash. O seed já evita isso (database/seed.js:12 calcula o hash antes de abrir a transação), mas o checkout não.
Impact: Cada checkout com e-mail novo bloqueia todo o acesso ao banco pelo tempo do scrypt. Um chamador anônimo, com cartão iniciado em 4 (aprovado) e e-mails distintos, consegue degradar a API inteira.
Recommendation: Calcular o hash antes de abrir a transação, só quando o e-mail ainda não existe, e deixar dentro da transação apenas as escritas e a releitura anti-corrida (T-09).

### [LOW] Magic Numbers (AP-22)
File: src/validators/checkout.validator.js:9
Description: CARD_PATTERN usa os limites literais {4,19} para o tamanho do cartão, enquanto os outros limites do arquivo (MAX_NAME_LENGTH, MAX_EMAIL_LENGTH, MAX_PASSWORD_LENGTH) são constantes nomeadas.
Impact: A regra de tamanho fica escondida na regex e foge do padrão do arquivo.
Recommendation: Extrair MIN_CARD_DIGITS e MAX_CARD_DIGITS e montar a regex com eles (T-14).

================================
Total: 2 findings
================================
```

### 9ª rodada

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js + Express 4.18
Files:   32 analyzed | ~790 lines of code

## Summary
CRITICAL: 0 | HIGH: 2 | MEDIUM: 0 | LOW: 1
Deprecated APIs: none found

## Findings

### [HIGH] Fake/forgeable auth tokens and missing authorization (AP-12)
File: src/routes/checkout.routes.js:8-11, src/controllers/checkout.controller.js:17, src/services/user.service.js:12-22
Description: A rota pública POST /api/checkout funciona como login: para um e-mail já cadastrado, `userService.identify` chama `verifyPassword` e responde 401 "Credenciais inválidas" se a senha errar, ou 200 com um token assinado se acertar. Não há limite de tentativas por e-mail ou IP. Quem tenta um e-mail desconhecido recebe 200 e cria a conta, então a diferença entre 401 e 200 também revela se o e-mail existe. O token e o custo do scrypt estão corretos; falta só o controle de abuso.
Impact: Dá para fazer força bruta de senha de usuários existentes e enumerar e-mails sem nenhum bloqueio.
Recommendation: Adicionar um limitador de tentativas falhas em memória (stdlib, sem nova dependência), por e-mail e por IP, com janela e máximo configuráveis em `config`. Excedido o limite, devolver 429 antes de chamar `verifyPassword` (T-06, T-04). O contrato válido não muda. O 401/200 para e-mail novo ou existente é preservado e vira nota na documentação.

### [HIGH] Non-atomic multi-step writes (AP-10)
File: src/controllers/checkout.controller.js:19-22, src/controllers/checkout.controller.js:24-28
Description: `paymentGateway.charge(card)` (linha 19) roda antes da transação de `enroll` (linhas 33-49). Se a transação falhar depois de uma cobrança aprovada (erro de usuário, matrícula ou pagamento), o cartão foi cobrado e nada foi gravado, e não existe estorno nem registro da tentativa. O `auditLogs.record` (linhas 24-28) fica fora da transação e seu erro é só logado. O gateway atual é um stub (`startsWith('4')`), mas a ordem das operações já está errada para um gateway real.
Impact: Com um gateway real, o cliente seria cobrado sem matrícula e sem rastro.
Recommendation: Reordenar de acordo com T-09: gravar matrícula e pagamento como pendentes na transação, cobrar, e confirmar ou compensar (estornar) em seguida. Pelo menos registrar a cobrança aprovada com falha de gravação no log/audit. O audit log de sucesso entra na mesma transação ou o descarte do erro fica explícito. Respostas e status do contrato ficam iguais.

### [LOW] Magic Numbers and Strings (AP-22)
File: src/middlewares/auth.js:13, src/middlewares/auth.js:21, src/config/index.js:19, src/app.js:22
Description: Literais sem nome: o header `'X-Admin-Token'` (auth.js:13), o esquema `/^Bearer (.+)$/` (auth.js:21), o ambiente `'production'` com o default `'development'` (config/index.js:19) e o nome de produto `'Frankenstein LMS'` na mensagem de boot (app.js:22).
Impact: Mudar o nome do header, do esquema ou do ambiente exige caçar os literais.
Recommendation: Extrair constantes nomeadas (`ADMIN_TOKEN_HEADER`, `BEARER_PATTERN`, `PRODUCTION_ENV`) para `src/constants.js` (T-14).

================================
Total: 3 findings
================================
```
