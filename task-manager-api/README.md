# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Diferente dos outros projetos, este já possui alguma separação de camadas (`models/`, `routes/`, `services/`, `utils/`), mas ainda contém problemas arquiteturais e de qualidade.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

## Configuração

Variáveis de ambiente (veja `.env.example`): `PORT` (padrão 5000), `HOST` (padrão 127.0.0.1), `APP_DEBUG`, `DATABASE_URL`, `CORS_ORIGINS`, `SECRET_KEY` e `ADMIN_TOKEN`.
`PUT /users/<id>`, `DELETE /users/<id>` e `DELETE /categories/<id>` exigem o header `X-Admin-Token` igual a `ADMIN_TOKEN`; sem `ADMIN_TOKEN` configurado respondem 403.
