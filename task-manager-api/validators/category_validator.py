import re

from constants import CATEGORY_COLOR_PATTERN, CATEGORY_DESCRIPTION_MAX_LENGTH
from errors import ValidationError
from validators.common import validate_text


def validate_category_description(description):
    return validate_text(description, 'Descrição', CATEGORY_DESCRIPTION_MAX_LENGTH, nullable=True)


def validate_category_color(color):
    if color is None:
        return color
    if not isinstance(color, str) or not re.fullmatch(CATEGORY_COLOR_PATTERN, color):
        raise ValidationError('Cor inválido')
    return color
