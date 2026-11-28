import logging

from controllers.access import ensure_owner_or_admin
from errors import NotFoundError, ValidationError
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
        if "erro" in resultado:
            raise ValidationError(resultado["erro"], {"sucesso": False})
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
        return self.orders.sales_report()
