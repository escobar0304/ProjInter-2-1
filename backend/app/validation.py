"""Validação do corpo dos pedidos com pydantic.

Uso numa rota:

    payload = parse_body(RegisterRequest)

Se os dados forem inválidos, o erro chega ao frontend no formato comum,
com o campo em causa (ver app/errors.py).
"""

from flask import request
from pydantic import BaseModel

from app.errors import ApiError


def parse_body[T: BaseModel](model: type[T]) -> T:
    data = request.get_json(silent=True)
    if data is None:
        raise ApiError(400, "invalid_json", "O pedido tem de ter um corpo em JSON.")
    return model.model_validate(data)
