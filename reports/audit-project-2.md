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
