import logging

from errors import NotFoundError
from validators.common import parse_pagination
from validators.product_validator import parse_price_filter, validate_product

log = logging.getLogger(__name__)


class ProductController:
    def __init__(self, products, page_limits):
        self.products = products
        self.page_limits = page_limits

    def list(self, limit, offset):
        produtos = self.products.list_all(*parse_pagination(limit, offset, self.page_limits))
        log.info("Listando %d produtos", len(produtos))
        return produtos

    def get(self, produto_id):
        produto = self.products.get(produto_id)
        if not produto:
            raise NotFoundError("Produto não encontrado", {"sucesso": False})
        return produto

    def create(self, dados):
        campos = validate_product(dados, creating=True)
        produto_id = self.products.create(**campos)
        log.info("Produto criado com ID: %s", produto_id)
        return produto_id

    def update(self, produto_id, dados):
        if not self.products.get(produto_id):
            raise NotFoundError("Produto não encontrado")
        self.products.update(produto_id, **validate_product(dados, creating=False))

    def delete(self, produto_id):
        if not self.products.get(produto_id):
            raise NotFoundError("Produto não encontrado")
        self.products.delete(produto_id)
        log.info("Produto %s deletado", produto_id)

    def search(self, termo, categoria, preco_min, preco_max, limit, offset):
        return self.products.search(
            termo, categoria, parse_price_filter(preco_min), parse_price_filter(preco_max),
            *parse_pagination(limit, offset, self.page_limits))
