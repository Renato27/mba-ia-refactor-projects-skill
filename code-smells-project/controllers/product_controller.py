import logging

from constants import FAILED
from errors import NotFoundError
from validators.product_validator import parse_price_filter, validate_product

log = logging.getLogger(__name__)


class ProductController:
    def __init__(self, products, page_limits):
        self.products = products
        self.page_limits = page_limits

    def _require(self, produto_id, extra=None):
        produto = self.products.get(produto_id)
        if not produto:
            raise NotFoundError("Produto não encontrado", extra)
        return produto

    def list_all(self, limit, offset):
        produtos = self.products.list_all(*self.page_limits.parse(limit, offset))
        log.info("Listando %d produtos", len(produtos))
        return produtos

    def get(self, produto_id):
        return self._require(produto_id, FAILED)

    def create(self, dados):
        campos = validate_product(dados)
        produto_id = self.products.create(**campos)
        log.info("Produto criado com ID: %s", produto_id)
        return produto_id

    def update(self, produto_id, dados):
        self._require(produto_id)
        self.products.update(produto_id, **validate_product(dados))

    def delete(self, produto_id):
        self._require(produto_id)
        self.products.delete(produto_id)
        log.info("Produto %s deletado", produto_id)

    def search(self, termo, categoria, preco_min, preco_max, limit, offset):
        return self.products.search(
            termo, categoria, parse_price_filter(preco_min), parse_price_filter(preco_max),
            *self.page_limits.parse(limit, offset))
