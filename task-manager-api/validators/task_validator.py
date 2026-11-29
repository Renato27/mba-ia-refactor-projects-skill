import math
from datetime import datetime

from constants import (DATE_FORMAT, MAX_INT_PARAM, PRIORITY_MAX, PRIORITY_MIN, TAGS_MAX_LENGTH, TASK_STATUSES,
                       TITLE_MAX_LENGTH, TITLE_MIN_LENGTH)
from errors import ValidationError
from validators.common import validate_text


def validate_title(title):
    if not isinstance(title, str):
        raise ValidationError('Título inválido')
    if len(title.strip()) < TITLE_MIN_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > TITLE_MAX_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def validate_status(status):
    if status not in TASK_STATUSES:
        raise ValidationError('Status inválido')
    return status


def validate_priority(priority):
    is_number = isinstance(priority, (int, float)) and not isinstance(priority, bool)
    # The range checks run first so that math.isnan only ever sees an in-range int or float.
    if (not is_number or priority < PRIORITY_MIN or priority > PRIORITY_MAX or math.isnan(priority)
            or priority != int(priority)):
        raise ValidationError(f'Prioridade deve ser entre {PRIORITY_MIN} e {PRIORITY_MAX}')
    return int(priority)


def validate_description(description):
    if description is not None and not isinstance(description, str):
        raise ValidationError('Descrição inválida')
    return description


def parse_due_date(value, error_message):
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (ValueError, TypeError):
        raise ValidationError(error_message)


def normalize_tags(tags):
    if isinstance(tags, list):
        tags = ','.join(str(tag) for tag in tags)
    return validate_text(tags, 'Tags', TAGS_MAX_LENGTH, nullable=True)


def parse_optional_int(args, name, error_message):
    value = args.get(name, '')
    if not value:
        return None
    try:
        number = int(value)
    except ValueError:
        raise ValidationError(error_message)
    if abs(number) > MAX_INT_PARAM:
        raise ValidationError(error_message)
    return number
