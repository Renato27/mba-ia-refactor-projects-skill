import logging

from constants import ORDER_STATUS_APPROVED, ORDER_STATUS_CANCELED
from controllers.access import ensure_owner_or_admin
from errors import NotFoundError, ValidationError
from validators.common import parse_pagination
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
        # Placeholders for real integrations (email/SMS/push); only logged for now.
        log.info("Pedido %s criado para usuario %s (notificações email/sms/push enfileiradas)",
                 resultado["pedido_id"], usuario_id)
        return resultado

    def list_by_user(self, usuario_id, current_user, limit, offset):
        ensure_owner_or_admin(current_user, usuario_id)
        return self.orders.list_by_user(usuario_id, *parse_pagination(limit, offset, self.page_limits))

    def list_all(self, limit, offset):
        return self.orders.list_all(*parse_pagination(limit, offset, self.page_limits))

    def update_status(self, pedido_id, dados):
        novo_status = validate_status(dados)
        if not self.orders.exists(pedido_id):
            raise NotFoundError("Pedido não encontrado")
        self.orders.update_status(pedido_id, novo_status)
        if novo_status == ORDER_STATUS_APPROVED:
            log.info("Pedido %s aprovado. Preparar envio.", pedido_id)
        if novo_status == ORDER_STATUS_CANCELED:
            log.info("Pedido %s cancelado. Devolver estoque.", pedido_id)

    def sales_report(self):
        return self.orders.sales_report()
