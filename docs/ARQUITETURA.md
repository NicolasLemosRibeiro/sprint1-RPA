# Arquitetura

A solução é um serviço autônomo em container que automatiza ponta-a-ponta o ciclo do dado: do arquivo bruto chegando na pasta até a leitura validada, classificada e auditada no banco. Não tem intervenção humana no meio.

## Componentes

```
┌──────────────────────────────────────────────────────────────────────────┐
│                       Container: rpa-motor-monitor                        │
│                                                                            │
│   ┌────────────────┐  ┌────────────────┐  ┌──────────────────────────┐  │
│   │   Simulator    │  │  File Watcher  │  │  Scheduler (APScheduler) │  │
│   │ (gera CSV/JSON │  │   (watchdog)   │  │  - inbox_scan a cada N s │  │
│   │  na inbox)     │  │ on_create      │  │  - simulator a cada N s  │  │
│   └───────┬────────┘  └───────┬────────┘  └────────────┬─────────────┘  │
│           │                   │                         │                 │
│           ▼                   ▼                         ▼                 │
│   ┌──────────────────────────────────────────────────────────────────┐  │
│   │                    Pipeline de Ingestao                          │  │
│   │   ingestion.py → transformation.py → schemas.py → persistence.py │  │
│   └────────────────────────────────┬─────────────────────────────────┘  │
│                                    │                                     │
│                    ┌───────────────┴────────────────┐                    │
│                    ▼                                ▼                    │
│         ┌─────────────────────┐         ┌──────────────────────┐        │
│         │  SQLite             │         │  Loguru → rpa.log    │        │
│         │  - assets           │         │  + console           │        │
│         │  - sensor_readings  │         └──────────────────────┘        │
│         │  - ingestion_logs   │                                          │
│         │  - data_quality_*   │                                          │
│         └─────────────────────┘                                          │
└──────────────────────────────────────────────────────────────────────────┘

         Volumes Docker (persistem entre execucoes):
         ./data  →  /app/data
         ./db    →  /app/db
         ./logs  →  /app/logs
```

## Quem faz o quê

| Camada | Módulo | Responsabilidade |
|--------|--------|------------------|
| Coleta | `watcher.py`, `simulator.py` | Detectar/gerar arquivos brutos |
| Transformação | `transformation.py` | Normalizar colunas e converter unidades |
| Validação | `schemas.py` (Pydantic) | Validar tipos, faixas e regras de negócio |
| Persistência | `persistence.py`, `models.py`, `database.py` | Gravar no SQLite (idempotente p/ assets) |
| Orquestração | `scheduler.py`, `main.py` | Coordenar jobs e ciclo de vida |
| Observabilidade | `logger.py` + tabelas de log | Logs em arquivo, console e banco |
| Configuração | `config.py` + `.env` | Externalizar parâmetros operacionais |

## Algumas decisões que vale destacar

**Cada módulo faz uma coisa só.** Isso é o que permite trocar SQLite por Postgres mexendo só em `database.py`, ou adicionar uma fonte nova (ex.: MQTT) sem reescrever o pipeline.

**O seed é idempotente.** O `upsert_asset` usa a `tag` como chave de negócio. Pode rodar 100 vezes que não duplica.

**Validação tem dois níveis.** Pydantic checa tipo e faixa por linha; o pipeline ainda registra cada erro na tabela `data_quality_events` mesmo descartando a linha problemática.

**Watcher e scheduler trabalham juntos de propósito.** Se o watcher perder um evento (acontece em volumes Docker no macOS, por exemplo), o batch periódico recupera o arquivo. É redundância controlada.

**Auditoria total.** Toda execução vira linha em `ingestion_logs`. Todo erro vira linha em `data_quality_events`. Mais o log em arquivo. Permite responder perguntas tipo "qual a taxa de sucesso da semana passada".

**Configuração externa.** Nada de constante mágica no código — tudo vem do `.env`. Dá pra mudar intervalo do scheduler sem rebuild da imagem.

## Modelo de dados

```
┌─────────────┐  1     N  ┌──────────────────┐
│   assets    │───────────│ sensor_readings  │
│             │           │                  │
│ id (PK)     │           │ id (PK)          │
│ tag (UK)    │           │ asset_id (FK)    │
│ nome        │           │ timestamp_leitura│
│ fabricante  │           │ temperatura_c    │
│ ...         │           │ vibracao_mm_s    │
└─────────────┘           │ corrente_a       │
                          │ tensao_v         │
                          │ rpm              │
                          │ fator_potencia   │
                          │ status           │
                          │ fonte_arquivo    │
                          └──────────────────┘

┌────────────────────┐ 1   N ┌─────────────────────────┐
│  ingestion_logs    │───────│  data_quality_events    │
│                    │       │                         │
│ id (PK)            │       │ id (PK)                 │
│ arquivo            │       │ ingestion_log_id (FK)   │
│ formato            │       │ arquivo                 │
│ status             │       │ linha                   │
│ registros_proc.    │       │ campo                   │
│ registros_erro     │       │ valor_recebido          │
│ inicio / fim       │       │ erro                    │
│ duracao_ms         │       │ created_at              │
└────────────────────┘       └─────────────────────────┘
```

A separação entre `assets` (cadastro estático) e `sensor_readings` (séries temporais) é deliberada. Na próxima sprint, as leituras podem ir pra um TSDB (InfluxDB ou TimescaleDB) sem afetar o cadastro mestre, que continua sendo o "Digital Twin" canônico do equipamento.

## Ciclo de vida do container

1. `main.py` inicializa logger, banco e seed
2. Watchdog começa a observar `data/inbox/`
3. APScheduler agenda os jobs `inbox_scan` e `simulator`
4. Loop principal: o processo dorme; eventos rodam em threads do watcher e do scheduler
5. Em SIGINT/SIGTERM, scheduler e observer são encerrados e o processo finaliza limpo

## Observabilidade

- **Console** — formato colorido, ideal pra `docker compose logs -f`
- **Arquivo `logs/rpa.log`** — rotação a cada 10 MB, retenção de 7 arquivos
- **Tabela `ingestion_logs`** — uma linha por execução, com duração, contagens e status
- **Tabela `data_quality_events`** — granularidade de linha/campo, pra diagnóstico fino
