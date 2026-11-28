from constants import ORDER_STATUS_APPROVED, ORDER_STATUS_CANCELED, ORDER_STATUS_PENDING, SALES_DISCOUNT_TIERS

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
        """Return the new order id and total, or an error message. Writes are one transaction."""
        db = self._db()
        total = 0
        prices = []
        for item in itens:
            produto = db.execute("SELECT * FROM produtos WHERE id = ?", (item["produto_id"],)).fetchone()
            if produto is None:
                return {"erro": f"Produto {item['produto_id']} não encontrado"}
            if produto["estoque"] < item["quantidade"]:
                return {"erro": f"Estoque insuficiente para {produto['nome']}"}
            total = total + (produto["preco"] * item["quantidade"])
            prices.append(produto["preco"])

        with db:
            pedido_id = db.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
                (usuario_id, ORDER_STATUS_PENDING, total),
            ).lastrowid
            for item, preco in zip(itens, prices):
                db.execute(
                    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                    (pedido_id, item["produto_id"], item["quantidade"], preco),
                )
                db.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                    (item["quantidade"], item["produto_id"]),
                )
        return {"pedido_id": pedido_id, "total": total}

    def list_by_user(self, usuario_id):
        return self._group(self._db().execute(
            ORDERS_WITH_ITEMS + " WHERE p.usuario_id = ? ORDER BY p.id, i.id", (usuario_id,)))

    def list_all(self):
        return self._group(self._db().execute(ORDERS_WITH_ITEMS + " ORDER BY p.id, i.id"))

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
                    "produto_nome": r["produto_nome"] if r["produto_nome"] is not None else "Desconhecido",
                    "quantidade": r["quantidade"],
                    "preco_unitario": r["preco_unitario"],
                })
        return list(pedidos.values())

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
            "faturamento_bruto": round(faturamento, 2),
            "desconto_aplicavel": round(desconto, 2),
            "faturamento_liquido": round(faturamento - desconto, 2),
            "pedidos_pendentes": pendentes or 0,
            "pedidos_aprovados": aprovados or 0,
            "pedidos_cancelados": cancelados or 0,
            "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
        }
