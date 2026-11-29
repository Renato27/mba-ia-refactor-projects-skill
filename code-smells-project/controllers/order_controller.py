import logging

from controllers.access import ensure_owner_or_admin
from constants import MONEY_DECIMALS, SALES_DISCOUNT_TIERS
from errors import NotFoundError
from validators.order_validator import validate_order, validate_status

log = logging.getLogger(__name__)


class OrderController:
    def __init__(self, orders, page_limits):
        self.orders = orders
        self.page_limits = page_limits

    def create(self, dados, current_user):
        usuario_id, itens = validate_order(dados)
        ensure_owner_or_admin(current_user, usuario_id)
        resultado = self.orders.create(usuario_id, itens)
        log.info("Pedido %s criado para usuario %s", resultado["pedido_id"], usuario_id)
        return resultado

    def list_by_user(self, usuario_id, current_user, limit, offset):
        ensure_owner_or_admin(current_user, usuario_id)
        return self.orders.list_by_user(usuario_id, *self.page_limits.parse(limit, offset))

    def list_all(self, limit, offset):
        return self.orders.list_all(*self.page_limits.parse(limit, offset))

    def update_status(self, pedido_id, dados):
        novo_status = validate_status(dados)
        if not self.orders.exists(pedido_id):
            raise NotFoundError("Pedido não encontrado")
        self.orders.update_status(pedido_id, novo_status)
        log.info("Pedido %s com status %s", pedido_id, novo_status)

    def sales_report(self):
        totais = self.orders.sales_totals()
        faturamento, total_pedidos = totais["faturamento"], totais["total_pedidos"]
        desconto = next((faturamento * taxa for limite, taxa in SALES_DISCOUNT_TIERS if faturamento > limite), 0)
        return {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, MONEY_DECIMALS),
            "desconto_aplicavel": round(desconto, MONEY_DECIMALS),
            "faturamento_liquido": round(faturamento - desconto, MONEY_DECIMALS),
            "pedidos_pendentes": totais["pendentes"],
            "pedidos_aprovados": totais["aprovados"],
            "pedidos_cancelados": totais["cancelados"],
            "ticket_medio": round(faturamento / total_pedidos, MONEY_DECIMALS) if total_pedidos > 0 else 0,
        }
