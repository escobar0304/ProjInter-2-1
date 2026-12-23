"""Validação do corpo dos pedidos com pydantic.

Uso numa rota:

    payload = parse_body(RegisterRequest)

Se os dados forem inválidos, o erro chega ao frontend no formato comum,
com o campo em causa (ver app/errors.py).

O PostgreSQL não guarda textos com o carácter nulo (\\u0000): estes pedidos recusam-se
aqui com 422, no corpo e nos parâmetros do endereço, em vez de falharem na base de dados.
"""

from flask import request
from pydantic import BaseModel

from app.errors import ApiError


def parse_body[T: BaseModel](model: type[T]) -> T:
    data = request.get_json(silent=True)
    if data is None:
        raise ApiError(400, "invalid_json", "O pedido tem de ter um corpo em JSON.")
    field = _nul_field(data)
    if field is not None:
        raise invalid(field)
    return model.model_validate(data)


def reject_nul_in_query() -> None:
    """before_request: recusa parâmetros do endereço com o carácter nulo."""
    for name, value in request.args.items(multi=True):
        if "\x00" in name or "\x00" in value:
            raise invalid(name.replace("\x00", ""))


def invalid(field: str | None) -> ApiError:
    return ApiError(422, "validation_error", "Há dados inválidos no pedido.", field=field)


def _nul_field(value: object, path: str = "") -> str | None:
    """Caminho do primeiro texto com o carácter nulo (ex.: "translations.pt.title")."""
    if isinstance(value, str):
        return path if "\x00" in value else None
    if isinstance(value, dict):
        items = value.items()
    elif isinstance(value, list):
        items = enumerate(value)
    else:
        return None
    for key, item in items:
        child = f"{path}.{key}" if path else str(key)
        if "\x00" in str(key):
            return child.replace("\x00", "")
        found = _nul_field(item, child)
        if found is not None:
            return found
    return None
