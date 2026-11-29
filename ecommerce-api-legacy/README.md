# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Configuração

Variáveis em `.env.example`. O servidor escuta em `127.0.0.1` por padrão (`HOST=0.0.0.0` para expor).

Autenticação: `GET /api/admin/financial-report` exige o header `X-Admin-Token`. `DELETE /api/users/:id` aceita `X-Admin-Token` ou `Authorization: Bearer <token>` do próprio usuário (o `POST /api/checkout` devolve o campo `token`). Sem credencial válida a resposta é 403, e sem `ADMIN_TOKEN` definido o acesso de admin fica desabilitado.

As senhas demo (`SEED_USER_PASSWORD=123`, `NEW_USER_DEFAULT_PASSWORD=123456`) só valem fora de produção (`APP_ENV`/`NODE_ENV` diferente de `production`). Em produção sem `SEED_USER_PASSWORD` o usuário demo não é criado, e contas registradas sem senha recebem uma senha aleatória.

O relatório pagina cursos com `limit`/`offset` (padrão 100, máximo 500) e os alunos de cada curso com `students_limit`/`students_offset` (padrão 1000, máximo 5000).

Limite de tentativas: no `POST /api/checkout`, senhas erradas de um e-mail já cadastrado contam como falha por e-mail (`LOGIN_MAX_FAILURES_PER_EMAIL`, padrão 5) e por IP (`LOGIN_MAX_FAILURES_PER_IP`, padrão 20) dentro de `LOGIN_WINDOW_SECONDS` (padrão 900). Passado o limite, a resposta é 429 até a janela expirar. Só falhas contam, então requisições válidas não são afetadas. O contador fica em memória, por instância. A resposta 401 para senha errada e 200 para e-mail novo continua revelando se o e-mail existe (contrato original).

Se a gravação falha depois de uma cobrança aprovada, a cobrança é estornada (`paymentGateway.refund`; o gateway é simulado e só registra).
