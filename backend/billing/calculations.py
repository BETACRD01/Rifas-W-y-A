from decimal import ROUND_HALF_UP, Decimal

from rest_framework.exceptions import ValidationError

from .models import TaxCategory

CENT = Decimal("0.01")
MAX_MONEY = Decimal("999999999999.99")


def calculate(lines):
    # Política explícita de simulación, pendiente de aprobación contable para SRI.
    categories = {
        x.code: x
        for x in TaxCategory.objects.filter(
            active=True, code__in=[line["tax_code"] for line in lines]
        )
    }
    result = []
    subtotal = discount = tax = Decimal("0.00")
    for index, line in enumerate(lines):
        category = categories.get(line["tax_code"])
        if category is None:
            raise ValidationError(
                {"lines": {index: {"tax_code": "Categoría inexistente o inactiva."}}}
            )
        gross = (line["quantity"] * line["unit_price"]).quantize(CENT, rounding=ROUND_HALF_UP)
        if line["discount"] > gross:
            raise ValidationError(
                {"lines": {index: {"discount": "El descuento supera el importe de la línea."}}}
            )
        base = gross - line["discount"]
        line_tax = (base * category.rate / Decimal("100")).quantize(CENT, rounding=ROUND_HALF_UP)
        result.append(
            {
                "code": line["code"],
                "description": line["description"],
                "quantity": str(line["quantity"]),
                "unit_price": str(line["unit_price"]),
                "discount": str(line["discount"]),
                "tax_code": category.code,
                "tax_rate": str(category.rate),
                "subtotal": str(gross),
                "tax_base": str(base),
                "tax": str(line_tax),
                "total": str(base + line_tax),
            }
        )
        subtotal += gross
        discount += line["discount"]
        tax += line_tax
    total = subtotal - discount + tax
    if max(subtotal, discount, tax, total) > MAX_MONEY:
        raise ValidationError({"lines": "Importe total fuera del rango admitido."})
    if total <= 0:
        raise ValidationError({"lines": "El total debe ser mayor que cero."})
    return {"lines": result, "subtotal": subtotal, "discount": discount, "tax": tax, "total": total}
