from constants import CATEGORY_COLOR_MAX_LENGTH, CATEGORY_DESCRIPTION_MAX_LENGTH, NAME_MAX_LENGTH
from validators.common import validate_text


def validate_category_name(name):
    return validate_text(name, 'Nome', NAME_MAX_LENGTH)


def validate_category_description(description):
    return validate_text(description, 'Descrição', CATEGORY_DESCRIPTION_MAX_LENGTH, nullable=True)


def validate_category_color(color):
    return validate_text(color, 'Cor', CATEGORY_COLOR_MAX_LENGTH, nullable=True)
