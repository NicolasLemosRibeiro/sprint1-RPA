# Escalabilidade — caminho de evolução

Atende o requisito não funcional "Estrutura preparada para escalabilidade futura. (Expliquem)".

A solução foi pensada como MVP funcional na Sprint 1, mas com pontos de extensão claros pros próximos passos. Cada camada pode escalar independentemente, sem reescrever o resto.

## Eixo 1 — Volume de dados (mais leituras por segundo)

**Hoje.** 1 simulador gera ~1 arquivo a cada 15s, ~5 leituras por arquivo.
**Limite atual.** SQLite + 1 escritor confortavelmente até ~1k inserts/s.

**Como escalar:**

1. Trocar `DATABASE_URL=sqlite:///...` por `postgresql+psycopg://user:pass@host/db`. Nada mais muda no código (toda a persistência usa SQLAlchemy).
2. Pra séries temporais em volume real, mover `sensor_readings` pra **TimescaleDB** (extensão do Postgres) ou **InfluxDB**. O modelo já está separado do cadastro justamente pra isso.
3. Habilitar `connection_pool` do SQLAlchemy.

## Eixo 2 — Múltiplas fontes (não só pasta)

**Hoje.** Ingestão a partir de arquivos em pasta.

**Como escalar.** O `process_file()` é a porta de entrada, mas as funções `transformation.normalize_*` e `persistence.insert_reading` são agnósticas de origem. Pra adicionar:

| Fonte | O que precisaria ser feito |
|-------|----------------------------|
| API REST | Endpoint FastAPI que chama `normalize_row` + `insert_reading` |
| MQTT (IoT real) | Subscriber `paho-mqtt` que chama o mesmo pipeline |
| SFTP / S3 | Adicionar um "fetcher" que baixa pra `data/inbox/` — pipeline atual processa |
| Banco origem | Job APScheduler que faz `SELECT *` e chama o pipeline |

A separação `coleta → normalização → persistência` é justamente o que viabiliza isso.

## Eixo 3 — Múltiplas instâncias (alta disponibilidade)

**Hoje.** 1 container.

**Como escalar:**

1. Subir N réplicas atrás de um filesystem compartilhado (NFS, EFS, S3 Mountpoint) pra `data/inbox/`
2. Adicionar um lock distribuído (Redis SETNX ou `SELECT FOR UPDATE` no Postgres) pra evitar que duas instâncias processem o mesmo arquivo
3. Ou — mais limpo — substituir o file watcher por uma fila (Redis Streams, RabbitMQ, SQS): produtor enfileira o caminho do arquivo, workers consomem
4. Migrar APScheduler pra `SQLAlchemyJobStore`, pra que jobs sobrevivam a um restart e não dupliquem entre réplicas

## Eixo 4 — Orquestração mais sofisticada

**Hoje.** APScheduler in-process.

**Caminho de evolução:**

```
Sprint 1 (hoje)        →  APScheduler                    (1 processo)
Sprint 2-3 (médio)     →  Celery + Redis                 (workers separados)
Sprint final (alvo)    →  Apache Airflow / Prefect       (DAGs, retries, SLAs, UI)
```

Cada salto se justifica pelo aumento de complexidade dos pipelines (joins, branches, dependências entre tarefas).

## Eixo 5 — Observabilidade

**Hoje.** Logs em arquivo + tabelas de auditoria.

**Caminhos:**

1. **Métricas** — adicionar `prometheus-client` e expor um `/metrics` HTTP. Métricas naturais: arquivos processados por minuto, taxa de erro, latência da ingestão
2. **Tracing distribuído** — OpenTelemetry quando virarem múltiplos serviços
3. **Dashboards** — Grafana lendo Postgres/Timescale (`ingestion_logs`) já daria um painel de SRE útil

## Eixo 6 — Modelos de IA na sprint seguinte

A modelagem do banco já prepara o terreno:

- `sensor_readings` é uma tabela de séries temporais limpa e validada — ideal pra alimentar modelos
- A coluna `status` (heurística) cria *weak labels* pra experimentação supervisionada
- `fonte_arquivo` permite *audit trail* do que entrou em treino

Roadmap natural:

1. Detecção de anomalias (Isolation Forest / Autoencoder) por motor
2. Estimativa de RUL (Remaining Useful Life) com LSTM, usando `timestamp_leitura` como índice
3. Recomendação de manutenção preventiva baseada em probabilidade de falha em janela de N dias

## Resumo: o que é "barato" mudar

| Mudança | Esforço |
|---------|---------|
| SQLite → PostgreSQL | Trocar `DATABASE_URL` no `.env` |
| Adicionar nova fonte (API/MQTT) | Implementar 1 adapter + reusar pipeline |
| Trocar APScheduler por Celery | ~1 dia (mover jobs pra tasks Celery) |
| Migrar `sensor_readings` pra Timescale | 1 migration + um índice (`hypertable`) |
| Adicionar métricas Prometheus | ~2h |

A escolha de SQLAlchemy + Pydantic + APScheduler em containers é o que torna todas essas evoluções incrementais e baratas.
