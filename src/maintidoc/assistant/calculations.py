"""Deterministic, bounded arithmetic on two separately cited observations."""
from decimal import Decimal, localcontext
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from maintidoc.ingestion.model import IngestionError


class Operand(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid')

    claim: Annotated[int, Field(ge=0, le=11)]
    literal: Annotated[str, Field(min_length=1, max_length=32)]


class Calculation(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid')

    operation: Literal['compare', 'difference', 'sum', 'ratio', 'percent_change']
    operands: Annotated[list[Operand], Field(min_length=2, max_length=2)]


QUANTITY = re.compile(
    r'(?P<number>[+−-]?(?:[0-9]{1,9})(?:[.,][0-9]{1,6})?)'
    r'\s*(?P<unit>%|°[CF]|mV|kV|V|mA|A|kW|W|kg|g|mm|cm|m|kPa|Pa|bar|ms|s|min|h)?'
)


def _has_literal(text, literal, unit):
    # Match the full number and unit, without accepting a substring of a
    # different number, identifier, decimal, or compound unit.
    suffix = r'(?![\w%°/]|[.,][0-9])'
    if not unit:
        suffix += r'(?![ ]+(?:[%°]|(?:mV|kV|V|mA|A|kW|W|kg|g|mm|cm|m|kPa|Pa|bar|ms|s|min|h)\b))'
    return re.search(r'(?<![\w.,/+−-])' + re.escape(literal) + suffix, text) is not None


def evaluate(calculation, claims, *, normalize):
    """Return a derived value and the claim indices that support the operands."""
    spec = Calculation.model_validate(calculation)
    indices = [operand.claim for operand in spec.operands]
    if len(set(indices)) != 2 or any(index >= len(claims) for index in indices):
        raise IngestionError('UNSUPPORTED_CITATION')

    values, units = [], []
    for operand in spec.operands:
        claim = claims[operand.claim]
        literal = normalize(operand.literal)
        match = QUANTITY.fullmatch(literal)
        quote = normalize(claim['quote'])
        statement = normalize(claim['statement'])
        if not match or not _has_literal(quote, literal, match['unit']) or not _has_literal(statement, literal, match['unit']):
            raise IngestionError('UNSUPPORTED_CITATION')
        values.append(Decimal(match['number'].replace('−', '-').replace(',', '.')))
        units.append(match['unit'] or '')

    left, right = values
    unit, right_unit = units
    operation = spec.operation
    if (unit != right_unit or (unit in ('°C', '°F') and operation not in ('compare', 'difference'))
            or (operation in ('ratio', 'percent_change') and right == 0)
            or (operation == 'percent_change' and right < 0)):
        raise IngestionError('UNSUPPORTED_CITATION')

    with localcontext() as ctx:
        ctx.prec = 40
        if operation == 'compare':
            value = abs(left - right)
        elif operation == 'difference':
            value = left - right
        elif operation == 'sum':
            value = left + right
        elif operation == 'ratio':
            value, unit = left / right, ''
        else:
            value, unit = (left - right) / right * 100, '%'
        displayed = value.quantize(Decimal('0.000001')).normalize()
    if operation in ('compare', 'difference') and unit == '%':
        unit = 'points de pourcentage'
    return dict(operation=operation, value=format(displayed, 'f'), unit=unit,
                rounded=displayed != value, operands=indices,
                higher=indices[0 if left > right else 1]
                if operation in ('compare', 'difference') and left != right else None)


def display(result, claims):
    labels = dict(compare='Écart', difference='Différence', sum='Somme', ratio='Rapport',
                  percent_change='Variation relative')
    prefix = '≈ ' if result['rounded'] else ''
    amount = f"{prefix}{result['value']} {result['unit']}".rstrip()
    if result['operation'] == 'compare':
        if result['higher'] is None:
            return 'Valeurs égales.'
        higher = claims[result['higher']]['statement']
        return f'Valeur la plus élevée parmi les deux valeurs citées · {higher.rstrip(".")}. Écart de {amount}.'
    if result['operation'] == 'difference' and result['higher'] is not None:
        higher = claims[result['higher']]['statement']
        return f'Différence de {amount}. Valeur la plus élevée parmi les deux valeurs citées · {higher.rstrip(".")}.'
    return f"{labels[result['operation']]} · {amount}."


def presentation(answer, *, normalize):
    claims = answer['claims']
    result = evaluate(answer['calculation'], claims, normalize=normalize)
    return dict(statement=display(result, claims),
                source_ids=list(dict.fromkeys(claims[index]['source_id'] for index in result['operands'])))
