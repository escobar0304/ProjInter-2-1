# Carga dos dados de exemplo no arranque do Docker em desenvolvimento (US_B016, US_B020).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /seed

# Só as dependências do gerador; o Jupyter e o matplotlib são do notebook das métricas.
COPY requirements.txt .
RUN grep -E '^(Faker|argon2-cffi|numpy|psycopg)' requirements.txt > requirements-seed.txt \
    && pip install -r requirements-seed.txt

COPY gerar_dados.py dados_exemplo.py ./
USER nobody

CMD ["python", "dados_exemplo.py", "--se-vazia"]
