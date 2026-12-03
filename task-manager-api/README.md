# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Diferente dos outros projetos, este já possui alguma separação de camadas (`models/`, `routes/`, `services/`, `utils/`), mas ainda contém problemas arquiteturais e de qualidade.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo. **Rode-o antes do primeiro boot**, senão os endpoints vão retornar listas vazias.

## Configuração

Variáveis de ambiente (veja `.env.example`): `PORT` (padrão 5000), `HOST` (padrão 127.0.0.1), `APP_DEBUG`, `DATABASE_URL`, `CORS_ORIGINS` (vazio por padrão, sem acesso cross-origin), `DEFAULT_PAGE_SIZE` (100), `MAX_PAGE_SIZE` (500), `SECRET_KEY`, `TOKEN_TTL_SECONDS` (86400), `ADMIN_TOKEN` e `SEED_ADMIN_PASSWORD`, `SEED_USER_PASSWORD`, `SEED_MANAGER_PASSWORD` (senhas do `seed.py`) e `APP_ENV` (padrão `development`). Fora de produção, uma senha não definida é gerada (`secrets.token_urlsafe`) e exibida uma única vez na saída do `seed.py`; com `APP_ENV=production` as três são obrigatórias e o seed é cancelado sem elas. Em produção o boot também falha sem `SECRET_KEY`, ou se `SECRET_KEY`/`ADMIN_TOKEN` forem o placeholder `change-me`.

## Autenticação

Só `GET /`, `GET /health`, `POST /login` e `POST /users` são públicas. As demais rotas exigem `Authorization: Bearer <token>` (token devolvido por `POST /login`) ou o header `X-Admin-Token` igual a `ADMIN_TOKEN`, que age como administrador em todas as rotas. Sem credencial a resposta é 401; sem permissão, 403.

- `PUT /users/<id>`, `DELETE /users/<id>` e `DELETE /categories/<id>` são só para administrador.
- `GET /users/<id>`, `GET /users/<id>/tasks` e `GET /reports/user/<id>` valem para o próprio usuário ou administrador.
- `GET /users` e `GET /reports/summary` são só para administrador e gerente (`manager`). Administrador e gerente leem todas as tasks. Usuário comum lê (listagem, detalhe, busca e estatísticas) apenas as próprias tasks e as sem dono. `GET /categories` vale para qualquer autenticado.
- Uma task criada por usuário comum sem `user_id` é atribuída a quem criou. Usuário comum também não pode remover o dono de uma task (`user_id: null`), pois ela ficaria sem ninguém que a edite.
- Um usuário comum só altera, apaga ou atribui tasks a si mesmo, e só um administrador cria usuários com `role` diferente de `user`.
- Senhas novas (cadastro e troca de senha) precisam ter de 8 a 128 caracteres, senão 400. O login não aplica o mínimo, então senhas curtas já gravadas, ou definidas por `SEED_*_PASSWORD`, continuam entrando.
- Listagens aceitam `page` e `limit`; sem `limit` valem `DEFAULT_PAGE_SIZE` itens e `limit` é limitado a `MAX_PAGE_SIZE`.
