# Tecnologias

| Camada | Tecnologia | Versão |
|--------|------------|--------|
| Linguagem | Python | 3.11 |
| Banco de dados | SQLite (via SQLAlchemy ORM) | 3 / 2.0 |
| Validação de dados | Pydantic | 2.7 |
| Manipulação tabular | pandas | 2.2 |
| Agendamento | APScheduler | 3.10 |
| File watcher | watchdog | 4.0 |
| Logging | loguru | 0.7 |
| Configuração | python-dotenv | 1.0 |
| Testes | pytest | 8.2 |
| Containerização | Docker + Docker Compose | latest |
| Versionamento | Git + GitHub | — |

## Por que cada uma

**Python 3.11** — sintaxe expressiva, ecossistema dominante em automação, IoT e IA. É a mesma linguagem que vamos usar nas próximas sprints (modelos de manutenção preditiva), então faz sentido começar nela.

**SQLite + SQLAlchemy** — SQLite é zero config, banco em arquivo único, transacional e ACID. Perfeito pra MVP que precisa rodar em qualquer máquina sem ninguém configurar nada. SQLAlchemy é a abstração: trocar pra PostgreSQL na sprint 2 envolve uma string de conexão, nada mais.

**Pydantic 2** — validação declarativa (uma classe = um schema). Erros estruturados, fáceis de redirecionar pra tabela de qualidade. Performance boa (núcleo em Rust).

**pandas** — padrão de fato pra ler CSV/JSON. Lida com coerção de tipos, NaN e parsing de datas com pouco código.

**APScheduler** — agendador in-process, sem precisar instalar Cron, RabbitMQ ou Celery. Suporta `interval`, `cron` e `date`. Dá pra rodar junto com o file watcher no mesmo processo.

**watchdog** — eventos do sistema de arquivos nativos do SO (inotify no Linux, FSEvents no macOS). Latência muito baixa.

**loguru** — configuração em uma linha (com o logging padrão seriam dezenas). Rotação de arquivo, formato colorido, tudo built-in.

**python-dotenv** — separa configuração do código. `.env` no dev local, variáveis injetadas pelo orquestrador em produção.

**Docker + Compose** — reprodutibilidade total. Avaliador roda o projeto com dois comandos, em qualquer SO. Volumes garantem que banco e logs sobrevivem ao restart.

**pytest** — padrão Python. Sintaxe minimal, fixtures, parametrização.

## O que não usamos e por quê

| Tecnologia | Por que ficou de fora |
|------------|------------------------|
| UiPath / Automation Anywhere | RPA "GUI-first", difícil de versionar e rodar em CI/CD; exige Windows. Pra automação server-side como esta, scripts Python encaixam melhor |
| Apache Airflow | Excelente pra DAGs complexas com múltiplos workers, mas overkill pro escopo da Sprint 1 |
| Celery + Redis | Fila distribuída faz sentido com vários workers; aqui só temos um processo |
| PostgreSQL | Excelente, mas adiciona um container e configuração de credenciais. Como a próxima sprint vai migrar pra um TSDB de qualquer jeito, preferimos SQLite agora e fazer uma migração só, mais informada |
| MongoDB | NoSQL flexível, mas as leituras têm schema bem definido — relacional encaixa melhor |
| Apache Kafka | Streaming distribuído faz sentido em alto volume; aqui temos arquivos batch dropados em pasta |
