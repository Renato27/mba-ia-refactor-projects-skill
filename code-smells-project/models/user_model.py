import sqlite3

from errors import ConflictError

PUBLIC_COLUMNS = "id, nome, email, tipo, criado_em"


class UserModel:
    def __init__(self, get_db):
        self._db = get_db

    def list_all(self, limit, offset):
        rows = self._db().execute(
            f"SELECT {PUBLIC_COLUMNS} FROM usuarios ORDER BY id LIMIT ? OFFSET ?", (limit, offset))
        return [dict(r) for r in rows]

    def get(self, usuario_id):
        row = self._db().execute(
            f"SELECT {PUBLIC_COLUMNS} FROM usuarios WHERE id = ?", (usuario_id,)
        ).fetchone()
        return dict(row) if row else None

    def find_by_email(self, email):
        return self._db().execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchall()

    def create(self, nome, email, senha_hash, tipo):
        db = self._db()
        try:
            with db:
                cur = db.execute(
                    "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                    (nome, email, senha_hash, tipo),
                )
        except sqlite3.IntegrityError as exc:  # unique email index: lost a race with a concurrent signup
            raise ConflictError("Email já cadastrado") from exc
        return cur.lastrowid

    def update_password_hash(self, usuario_id, senha_hash):
        db = self._db()
        with db:
            db.execute("UPDATE usuarios SET senha = ? WHERE id = ?", (senha_hash, usuario_id))
