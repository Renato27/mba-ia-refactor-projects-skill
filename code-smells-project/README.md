# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

## Configuração

Tudo vem de variáveis de ambiente (veja `.env.example`): `PORT` (padrão 5000), `HOST` (padrão `127.0.0.1`), `SECRET_KEY`, `DATABASE_PATH`, `ADMIN_TOKEN`, `CORS_ORIGINS`, `APP_DEBUG`. Os endpoints `/admin/*` exigem o header `X-Admin-Token` com o valor de `ADMIN_TOKEN` e ficam desativados (403) se ele não estiver definido.
