# =====================================================
# RPA Motor Monitor - imagem Python para a automação
# =====================================================
FROM python:3.11-slim

# Boas práticas: rodar como usuário não-root, sem .pyc, output direto no log
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=America/Sao_Paulo

# Dependências de sistema mínimas (tzdata para o timezone, build-essential
# eventualmente usado por algumas wheels)
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Instalar dependências primeiro (cache eficiente do Docker)
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copiar o restante do código
COPY . .

# Garantir que diretórios de runtime existem (caso volume não esteja montado)
RUN mkdir -p data/inbox data/processed data/error data/seed db logs

# Usuário não-root
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

CMD ["python", "-m", "src.main"]
