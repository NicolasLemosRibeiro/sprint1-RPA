# RPA Motor Monitor

Automação para coleta, registro e atualização de dados de motores elétricos industriais.
Sprint 1 do projeto de manutenção preditiva — base para o Digital Twin e para os modelos de IA das próximas sprints.

## Integrantes

| Nome | RM |
|------|----|
| Nicolas Lemos Ribeiro | RM553273 |
| Ricardo de Paiva Melo | RM565522 |
| Luís Fernando de Oliveira Salgado | RM561401 |
| Pedro Leal Murad | RM565460 |
| Murilo Benhossi | RM562358 |
| Jonas Alaf | RM566479 |

Curso: Inteligência Artificial — FIAP

## O que o projeto faz

Simula o cenário industrial em que sensores e sistemas legados depositam arquivos com leituras dos motores numa pasta de rede. O RPA é responsável por:

- Detectar arquivos novos (CSV ou JSON) na pasta `data/inbox/`
- Padronizar nomes de coluna e converter unidades (°F → °C, in/s → mm/s, vários formatos de data)
- Validar cada linha (faixas físicas plausíveis)
- Persistir as leituras no banco vinculadas ao motor correto
- Classificar o status da leitura (OK, WARNING, CRITICAL)
- Registrar tudo em logs (arquivo + tabela de auditoria)
- Mover o arquivo para `data/processed/` (sucesso) ou `data/error/` (falha total)

A automação roda continuamente num container Docker. Combina dois mecanismos:

- `watchdog` — reage em tempo real à criação de novos arquivos na pasta
- `APScheduler` — varredura periódica de segurança (caso o watcher perca um evento) + simulador que gera arquivos de teste

## Estrutura

```
rpa-motor-monitor/
├── docs/                       documento técnico (arquitetura, fluxo, decisões)
├── data/
│   ├── inbox/                  arquivos chegam aqui
│   ├── processed/              arquivos OK
│   ├── error/                  arquivos com falha
│   └── seed/assets.csv         cadastro inicial dos motores
├── db/                         banco SQLite (gerado em runtime)
├── logs/                       rpa.log (rotacionado)
├── src/
│   ├── config.py               settings via .env
│   ├── logger.py               loguru
│   ├── models.py               tabelas SQLAlchemy
│   ├── schemas.py              validação Pydantic
│   ├── database.py             engine + sessions
│   ├── transformation.py       normalização e conversão de unidades
│   ├── persistence.py          upsert / inserts / logs
│   ├── ingestion.py            pipeline de ingestão
│   ├── seed.py                 carga inicial do cadastro
│   ├── simulator.py            gerador de leituras
│   ├── watcher.py              file watcher
│   ├── scheduler.py            APScheduler
│   └── main.py                 entrypoint
├── tests/test_basic.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

## Como rodar

### Com Docker (recomendado)

```bash
git clone https://github.com/NicolasLemosRibeiro/rpa-motor-monitor.git
cd rpa-motor-monitor
cp .env.example .env
docker compose up --build
```

A automação sobe e:
- carrega o cadastro inicial de motores a partir de `data/seed/assets.csv`
- o simulador começa a gerar arquivos em `data/inbox/` a cada 15s
- o RPA detecta, processa e move pra `data/processed/`
- os logs aparecem no console e em `logs/rpa.log`

Pra consultar o banco depois:

```bash
docker compose exec rpa python -c "
from src.database import SessionLocal
from src.models import SensorReading, IngestionLog, Asset
with SessionLocal() as s:
    print('Motores:', s.query(Asset).count())
    print('Leituras:', s.query(SensorReading).count())
    print('Ingestoes:', s.query(IngestionLog).count())
"
```

Pra parar:

```bash
docker compose down
```

### Sem Docker

```bash
python -m venv .venv
source .venv/bin/activate          # Linux/macOS
# .venv\Scripts\activate           # Windows
pip install -r requirements.txt
cp .env.example .env
python -m src.main
```

### Rodando os testes

```bash
docker compose run --rm rpa pytest -v
# ou local:
pytest -v
```

## Dropando arquivos manualmente

É só colocar qualquer CSV ou JSON em `data/inbox/`. Exemplos válidos:

CSV (`exemplo.csv`):
```csv
tag,timestamp,temperatura_c,vibracao_mm_s,rpm,corrente_a,tensao_v,fator_potencia
MOT-001,2024-09-15T08:30:00,72.5,3.1,1748,27.5,380.2,0.91
MOT-002,2024-09-15T08:30:00,68.0,2.4,1751,41.0,381.0,0.89
```

JSON (`exemplo.json`):
```json
[
  {
    "asset_tag": "MOT-003",
    "ts": "2024-09-15T08:31:00",
    "temperature_f": 158,
    "vibration_in_s": 0.12,
    "rpm": 1755
  }
]
```

O segundo exemplo usa nomes de coluna diferentes (`asset_tag`, `ts`) e unidades imperiais (°F, in/s). A camada de transformação resolve sozinha.

## Documentação técnica

- [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md) — componentes e como se comunicam
- [`docs/FLUXO_DADOS.md`](docs/FLUXO_DADOS.md) — fluxo entrada → processamento → saída
- [`docs/TECNOLOGIAS.md`](docs/TECNOLOGIAS.md) — stack utilizada
- [`docs/DECISOES_TECNICAS.md`](docs/DECISOES_TECNICAS.md) — justificativa de cada escolha
- [`docs/ESCALABILIDADE.md`](docs/ESCALABILIDADE.md) — caminho de evolução

## Mapeamento dos requisitos

| Requisito | Onde está atendido |
|-----------|---------------------|
| Coleta automatizada de dados brutos | `simulator.py` + `watcher.py` + pasta `data/inbox/` |
| Padronização e conversão de unidades | `transformation.py` |
| Registro automático em base estruturada | `models.py` + `persistence.py` + SQLite |
| Atualização periódica (batch) | `scheduler.py` (APScheduler) |
| Histórico das atualizações | tabela `ingestion_logs` + arquivos em `data/processed/` |
| Validação e integridade | `schemas.py` (Pydantic) + tabela `data_quality_events` |
| Logs com rastreabilidade | `logger.py` (loguru) + `logs/rpa.log` + `ingestion_logs` |
| Versionamento (GitHub) | este repositório |
| Organização modular | pacote `src/` com responsabilidade única por módulo |
| Documentação | `README.md` + `docs/` |
| Execução reprodutível (containers) | `Dockerfile` + `docker-compose.yml` |
| Estrutura para escalabilidade | `docs/ESCALABILIDADE.md` |
