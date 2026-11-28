from constants import (MONEY_DECIMALS, ORDER_STATUS_APPROVED, ORDER_STATUS_CANCELED, ORDER_STATUS_PENDING,
                       SALES_DISCOUNT_TIERS, UNKNOWN_PRODUCT_NAME)
from models.product_model import ACTIVE

ORDERS_WITH_ITEMS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


class OrderModel:
    def __init__(self, get_db):
        self._db = get_db

    def create(self, usuario_id, itens):
        """Return {"pedido_id", "total"} or {"erro"}. Reads, checks and writes share one write transaction."""
        db = self._db()
        db.execute("BEGIN IMMEDIATE")
        try:
            resultado = self._create_in_transaction(db, usuario_id, itens)
        except BaseException:
            db.rollback()
            raise
        if "erro" in resultado:
            db.rollback()
        else:
            db.commit()
        return resultado

    @staticmethod
    def _create_in_transaction(db, usuario_id, itens):
        ids = sorted({item["produto_id"] for item in itens})
        marks = ",".join("?" * len(ids))  # placeholders only, values are bound
        produtos = {r["id"]: r for r in db.execute(
            f"SELECT * FROM produtos WHERE id IN ({marks}) AND {ACTIVE}", ids)}

        restante = {pid: p["estoque"] for pid, p in produtos.items()}
        total = 0
        for item in itens:
            produto = produtos.get(item["produto_id"])
            if produto is None:
                return {"erro": f"Produto {item['produto_id']} não encontrado"}
            if restante[produto["id"]] < item["quantidade"]:
                return {"erro": f"Estoque insuficiente para {produto['nome']}"}
            restante[produto["id"]] -= item["quantidade"]
            total = total + (produto["preco"] * item["quantidade"])

        if db.execute("SELECT 1 FROM usuarios WHERE id = ?", (usuario_id,)).fetchone() is None:
            return {"erro": f"Usuário {usuario_id} não encontrado"}

        pedido_id = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, ORDER_STATUS_PENDING, total),
        ).lastrowid
        for item in itens:
            db.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                (pedido_id, item["produto_id"], item["quantidade"], produtos[item["produto_id"]]["preco"]),
            )
            db.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                (item["quantidade"], item["produto_id"]),
            )
        return {"pedido_id": pedido_id, "total": total}

    def list_by_user(self, usuario_id, limit, offset):
        return self._group(self._db().execute(
            ORDERS_WITH_ITEMS + " WHERE p.id IN (SELECT id FROM pedidos WHERE usuario_id = ?"
            " ORDER BY id LIMIT ? OFFSET ?) ORDER BY p.id, i.id", (usuario_id, limit, offset)))

    def list_all(self, limit, offset):
        return self._group(self._db().execute(
            ORDERS_WITH_ITEMS + " WHERE p.id IN (SELECT id FROM pedidos ORDER BY id LIMIT ? OFFSET ?)"
            " ORDER BY p.id, i.id", (limit, offset)))

    @staticmethod
    def _group(rows):
        pedidos = {}
        for r in rows:
            pedido = pedidos.setdefault(r["id"], {
                "id": r["id"], "usuario_id": r["usuario_id"], "status": r["status"],
                "total": r["total"], "criado_em": r["criado_em"], "itens": [],
            })
            if r["produto_id"] is not None:
                pedido["itens"].append({
                    "produto_id": r["produto_id"],
                    "produto_nome": r["produto_nome"] if r["produto_nome"] is not None else UNKNOWN_PRODUCT_NAME,
                    "quantidade": r["quantidade"],
                    "preco_unitario": r["preco_unitario"],
                })
        return list(pedidos.values())

    def exists(self, pedido_id):
        return self._db().execute("SELECT 1 FROM pedidos WHERE id = ?", (pedido_id,)).fetchone() is not None

    def update_status(self, pedido_id, novo_status):
        db = self._db()
        with db:
            db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))

    def sales_report(self):
        row = self._db().execute(
            "SELECT COUNT(*), SUM(total), SUM(status = ?), SUM(status = ?), SUM(status = ?) FROM pedidos",
            (ORDER_STATUS_PENDING, ORDER_STATUS_APPROVED, ORDER_STATUS_CANCELED),
        ).fetchone()
        total_pedidos, faturamento, pendentes, aprovados, cancelados = row
        if faturamento is None:
            faturamento = 0

        desconto = 0
        for limite, taxa in SALES_DISCOUNT_TIERS:
            if faturamento > limite:
                desconto = faturamento * taxa
                break

        return {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, MONEY_DECIMALS),
            "desconto_aplicavel": round(desconto, MONEY_DECIMALS),
            "faturamento_liquido": round(faturamento - desconto, MONEY_DECIMALS),
            "pedidos_pendentes": pendentes or 0,
            "pedidos_aprovados": aprovados or 0,
            "pedidos_cancelados": cancelados or 0,
            "ticket_medio": round(faturamento / total_pedidos, MONEY_DECIMALS) if total_pedidos > 0 else 0,
        }
