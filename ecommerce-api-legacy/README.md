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

Variáveis em `.env.example` (`PORT`, `DATABASE_PATH`, `ADMIN_TOKEN`, `SEED_USER_PASSWORD`). Os endpoints `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem o header `X-Admin-Token`; sem `ADMIN_TOKEN` definido eles respondem 403.
