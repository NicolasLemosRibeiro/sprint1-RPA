# Fluxo de Dados

Entrada → Processamento → Saída.

## Diagrama

```
                       [ FONTES DE DADOS ]
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
   Simulador IoT        Drop manual            Sistemas legados
   (gera CSV/JSON)     (usuario copia          (futuro: API,
                        arquivo)               SFTP, MQTT, etc)
        │                     │                     │
        └─────────────────────┴─────────────────────┘
                              │
                              ▼
                     ┌────────────────┐
                     │  data/inbox/   │  ◀── pasta monitorada
                     └───────┬────────┘
                             │
              ┌──────────────┴───────────────┐
              │                              │
       ┌──────▼──────┐                ┌──────▼──────┐
       │  Watchdog   │                │  Scheduler  │
       │ (on_create) │                │ (a cada Ns) │
       └──────┬──────┘                └──────┬──────┘
              └──────────────┬───────────────┘
                             │
                             ▼
                  ┌────────────────────┐
                  │ ingestion.process_ │
                  │       file()       │
                  └─────────┬──────────┘
                            │
        ┌───────────────────┼─────────────────────┐
        ▼                   ▼                     ▼
   1. Read raw        2. Normalize          3. Validate
   pandas.read_*    transformation.py      schemas.py (Pydantic)
                                                   │
                                ┌──────────────────┴──────────────────┐
                                │                                      │
                          [linha OK]                            [linha INVALIDA]
                                │                                      │
                                ▼                                      ▼
                  4. Persist (persistence)                  5. Log do erro
                  - upsert asset (se novo)                 (data_quality_events)
                  - insert sensor_reading
                  - classifica status
                                │
                                ▼
                  6. Finalize ingestion_log
                  (status, duracao, contagens)
                                │
                                ▼
                  7. Move arquivo p/ destino
                  ─────────────────────────────
                  ok>0, err==0  → data/processed/
                  ok>0, err>0   → data/processed/  (PARTIAL)
                  ok==0         → data/error/
```

## Estágios em detalhe

### 1. Coleta — `data/inbox/`
Aceita `.csv` e `.json`. O watcher detecta `on_created` em milissegundos. O scheduler também varre a pasta a cada `BATCH_INTERVAL_SECONDS` (default 30s) como rede de segurança.

### 2. Leitura — `ingestion._read_raw()`
- CSV: `pandas.read_csv(path)`
- JSON: aceita lista (`[{...}, {...}]`) ou objeto único (`{...}`), convertido pra DataFrame

### 3. Normalização — `transformation.py`

Renomeação de colunas (alguns exemplos):

| Vem como… | Vira |
|-----------|------|
| `tag`, `asset_tag`, `motor_tag`, `id_ativo` | `tag` |
| `timestamp`, `ts`, `datetime`, `data_hora` | `timestamp_leitura` |
| `temperature`, `temp`, `temp_c` | `temperatura_c` |
| `temp_f`, `temperature_f` | `temperatura_f` (depois convertido) |
| `vibration`, `vib`, `vib_mm_s` | `vibracao_mm_s` |
| `vib_in_s`, `vibration_in_s` | `vibracao_in_s` (depois convertido) |
| `current`, `amp` | `corrente_a` |
| `voltage`, `volt` | `tensao_v` |
| `pf`, `power_factor` | `fator_potencia` |

Conversões de unidade:
- °F → °C: `(F − 32) × 5/9`
- in/s → mm/s: `× 25.4`

Timestamps aceitos:
- ISO 8601 (`2024-09-15T08:30:00`, com ou sem `Z`)
- BR (`15/09/2024 08:30:00`)
- Epoch em segundos (`1726388400`) ou milissegundos (`1726388400000`)
- Qualquer coisa que `pandas.to_datetime` reconheça (fallback)

### 4. Validação — `schemas.SensorReadingSchema`

Cada linha vira um schema Pydantic. As regras:

- `tag`: 1–32 chars, obrigatório
- `timestamp_leitura`: datetime válido, obrigatório
- `temperatura_c`: dentro de `[TEMP_MIN_C, TEMP_MAX_C]` (default −10 a 150)
- `vibracao_mm_s`: dentro de `[0, VIBRACAO_MAX_MM_S]` (default 0 a 20)
- `rpm`: dentro de `[RPM_MIN, RPM_MAX]` (default 0 a 4000)
- `fator_potencia`: dentro de `[0, 1]`

### 5. Persistência — `persistence.py`

**Resolução do asset.** A tag é buscada na tabela `assets`. Se não existe, a linha é descartada e gera evento de qualidade. Não fazemos auto-create do asset porque arquivo sujo poderia inflar a base com tags erradas.

**Inserção da leitura.** Cria um `SensorReading` ligado ao `asset_id`, com `fonte_arquivo` preenchida (rastreabilidade reversa: dada uma leitura, a gente sabe de qual arquivo veio).

**Classificação do status.** Heurística baseada na ISO 10816 (vibração) e em práticas de monitoramento térmico:

| Faixa | Status |
|-------|--------|
| Temp ≥ 110 °C **ou** vibração ≥ 11.2 mm/s | `CRITICAL` |
| Temp ≥ 85 °C **ou** vibração ≥ 7.1 mm/s | `WARNING` |
| Caso contrário | `OK` |

Essa lógica é simples de propósito. Os modelos de IA das próximas sprints vão substituir/complementar isso.

### 6. Auditoria — `ingestion_logs`

Todo arquivo gera **uma** linha em `ingestion_logs`:

- `arquivo`, `formato`, `status` (`SUCCESS` / `PARTIAL` / `FAILED`)
- `registros_processados`, `registros_com_erro`
- `inicio`, `fim`, `duracao_ms`
- `mensagem` (texto livre, útil pra erros fatais)

Linhas com erro de validação geram registros adicionais em `data_quality_events`, vinculados ao `ingestion_log_id`. Isso permite responder coisas como:

- "Quais foram os 10 erros mais frequentes na última semana?"
- "Qual a taxa de sucesso de ingestão por dia?"
- "Houve falha de arquivo pro motor MOT-003 ontem?"

### 7. Saída

- Sucesso parcial ou total: arquivo vai pra `data/processed/`
- Falha total (zero linhas válidas ou erro fatal): vai pra `data/error/`
- Se já existir um arquivo com o mesmo nome no destino, adiciona timestamp como sufixo

## Garantias

| Garantia | Como é entregue |
|----------|-----------------|
| Não perde arquivo | Watcher + scheduler periódico (redundância) |
| Não duplica cadastro | `upsert_asset` é idempotente por `tag` |
| Erro em uma linha não derruba o lote | `try/except` por linha |
| Erro fatal não corrompe o banco | Transação por arquivo, `rollback` em exceção |
| Auditoria completa | `ingestion_logs` + `data_quality_events` + `rpa.log` |
