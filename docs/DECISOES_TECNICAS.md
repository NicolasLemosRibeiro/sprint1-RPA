# Decisões Técnicas

Este documento responde diretamente ao item "Justificativas das decisões" do enunciado.

Cada decisão segue o formato: contexto → opções consideradas → o que escolhemos → por quê → consequências.

---

## 1. Fonte de dados: arquivos CSV/JSON em pasta monitorada

**Contexto.** O enunciado lista várias possibilidades — sensores IoT, arquivos, entradas manuais simuladas, sistemas legados.

**Opções que consideramos:**
- API REST simulada (FastAPI rodando localmente)
- Mensageria (MQTT ou Kafka)
- Pasta monitorada (drop de CSV/JSON)
- Banco de origem em outro container

**Escolhemos pasta monitorada**, complementada por um simulador embarcado que dropa arquivos automaticamente.

**Por quê.** É o padrão clássico de RPA: "monitorar uma pasta de rede onde sistemas legados despejam arquivos" é exatamente o tipo de tarefa que os RPAs substituem em fábricas reais. Cobre dois cenários ao mesmo tempo: o operador pode dropar manualmente um arquivo (entrada manual simulada) e o simulador embarca o cenário "sensor IoT". Também facilita demonstração — o avaliador pode arrastar um CSV pra pasta e ver acontecer. E ainda dá pra misturar formatos (CSV + JSON) e unidades (°C/°F, mm/s/in/s) pra mostrar a robustez da camada de transformação.

**Consequências.** Não cobrimos o cenário de streaming puro (MQTT). Mitigado: a camada de ingestão é desacoplada o suficiente pra que um futuro consumidor MQTT chame a mesma `process_file()` (ou um `process_record()`) sem reescrever o pipeline.

---

## 2. Banco: SQLite (via SQLAlchemy)

**Contexto.** Precisamos persistir cadastro de motores + histórico de leituras + logs de ingestão + eventos de qualidade.

**Opções:**
- SQLite
- PostgreSQL em container
- MongoDB
- Arquivos Parquet/CSV estruturados

**Escolhemos SQLite**, com SQLAlchemy ORM por cima.

**Por quê.** Zero configuração — arquivo único em `db/motor_monitor.db`. O avaliador não precisa subir um servidor de banco. É ACID e transacional, o que dá garantias suficientes pra fase atual. SQLAlchemy abstrai: trocar pra Postgres na sprint 2 é literalmente mudar `DATABASE_URL` no `.env`. E a reprodutibilidade fica garantida porque o banco vive como volume Docker.

**Consequências.** SQLite não suporta múltiplos writers concorrentes em alto volume — não é problema agora (1 escritor: o serviço RPA). Quando a sprint de produção chegar, a migração pra PostgreSQL/TimescaleDB já está pavimentada pelo ORM.

---

## 3. Linguagem e ferramenta: Python puro (sem ferramenta de RPA "visual")

**Contexto.** RPA é um conceito, não uma tecnologia única. UiPath, Automation Anywhere e Power Automate são RPAs visuais; scripts orquestrados também são RPA (server-side automation).

**Opções:**
- UiPath Community
- n8n (workflow visual open-source em Docker)
- Python puro

**Escolhemos Python puro.**

**Por quê.**
- O enunciado pede repositório versionado. Código Python diff-a perfeitamente em PR; workflows visuais viram blobs JSON difíceis de revisar.
- Containerização: ferramentas RPA visuais tradicionalmente exigem Windows e licenciamento. Python roda em qualquer Linux Slim.
- Continuidade com IA: as próximas sprints vão fazer modelos de manutenção preditiva. Em Python, esses modelos vão importar diretamente os módulos `models.py`/`database.py` deste projeto. Em UiPath, seria preciso uma ponte HTTP.
- Curva de aprendizado: o curso é de IA, todo mundo já programa Python.

**Consequências.** Perdemos a parte "GUI screen-scraping" do RPA tradicional. Não é crítico aqui porque nossas fontes são arquivos, não telas legadas.

---

## 4. Orquestração: APScheduler + watchdog (in-process)

**Contexto.** Precisamos de "atualização periódica ou em tempo quase real".

**Opções:**
- APScheduler (in-process)
- Cron do sistema operacional
- Apache Airflow
- Celery + Redis

**Escolhemos APScheduler** pra batch periódico + **watchdog** pra tempo quase real.

**Por quê.** APScheduler roda dentro do mesmo processo Python, sem fila externa, sem broker. Pra granularidade que precisamos (segundos/minutos), é ideal. Watchdog dá latência sub-segundo pra arquivos novos, atendendo "tempo quase real". A combinação dos dois é uma boa prática de RPA: se o watcher falhar (e às vezes falha em volumes Docker no macOS, por exemplo), o batch periódico recupera os arquivos perdidos.

**Consequências.** Single-process: se o container cair, ninguém processa. Mitigado por `restart: unless-stopped` no Compose. Pra escala maior, ver `ESCALABILIDADE.md`.

---

## 5. Validação: Pydantic 2 + tabela de qualidade

**Contexto.** O enunciado pede "mecanismos básicos de validação e integridade dos dados".

**Decisão.** Validação em duas camadas:

1. Pydantic valida tipo e faixa por linha
2. Tabela `data_quality_events` registra cada erro por linha/campo, vinculado ao arquivo de origem

**Por quê.** Erros nunca somem em silêncio — viram dado consultável. A linha errada não derruba o arquivo inteiro: o lote continua e gera status `PARTIAL`. O modelo de dados de qualidade prepara dashboards de Data Quality Score na sprint seguinte.

---

## 6. Logs: loguru → arquivo rotativo + console + tabela

**Contexto.** "Criar logs automatizados que permitam rastreabilidade das execuções."

**Decisão.** Três caminhos paralelos:

- Console (cores) — feedback ao vivo
- `logs/rpa.log` rotativo — histórico permanente
- Tabela `ingestion_logs` — visão analítica e estruturada

**Por quê.** Cada caminho serve a um público diferente:

- Console: dev/operador acompanhando ao vivo
- Arquivo: auditoria, debugging tardio, encaminhamento pra um agregador (ELK, Loki)
- Tabela: análise (qual o tempo médio de ingestão? quais arquivos falham mais?). Esse caminho escala pra um dashboard.

---

## 7. Modelagem do banco: separação cadastro × leituras × auditoria

**Contexto.** Tudo em uma tabela vs. normalização?

**Decisão.** Quatro tabelas: `assets`, `sensor_readings`, `ingestion_logs`, `data_quality_events`.

**Por quê.** Cadastro e leituras têm ciclos de vida totalmente diferentes — cadastro muda devagar, leituras chegam aos milhares por dia. Separar permite, no futuro, mover `sensor_readings` pra um TSDB (InfluxDB / TimescaleDB) sem tocar no cadastro. Auditoria separada de dados de negócio é boa prática de governança (dá pra apagar logs antigos sem afetar o resto).

---

## 8. Containerização: Docker + Compose com volumes

**Contexto.** "Execução reprodutível (uso de containers é desejável, usem e abusem)."

**Decisão.** Imagem `python:3.11-slim`, usuário não-root, volumes em `data/`, `db/`, `logs/`.

**Por quê.** `python:3.11-slim` tem o melhor custo/benefício (tamanho × velocidade de build × compatibilidade). Usuário não-root é boa prática de segurança. Volumes garantem persistência entre `docker compose down/up` — fundamental pra preservar o histórico. Healthcheck básico no Compose ajuda em orquestradores tipo Swarm/Kubernetes.

---

## 9. Idempotência do seed

**Contexto.** Cada subida do container roda o seed.

**Decisão.** `upsert_asset()` por `tag` (chave de negócio).

**Por quê.** Permite atualizar o cadastro adicionando linhas novas no `assets.csv` sem nunca duplicar registros existentes. Eliminamos o "passo manual" de truncar tabela em deploys.

---

## 10. Heurística de status (não IA, ainda)

**Contexto.** Status `OK` / `WARNING` / `CRITICAL` por leitura.

**Decisão.** Limiares fixos baseados na ISO 10816 (vibração) e em práticas de monitoramento térmico de motores industriais.

**Por quê.** Dá um sinal útil já na Sprint 1 sem entrar em ML, e cria a coluna alvo (`status`) que a sprint de IA vai usar pra treinar modelos supervisionados. É labeling fraco automático.

**Consequências.** Esses limiares são genéricos. Na próxima sprint, modelos por motor (ou aprendidos dos dados) vão substituí-los. A coluna `status` vai poder conviver com uma `status_predicted` da IA pra fazer A/B testing.
