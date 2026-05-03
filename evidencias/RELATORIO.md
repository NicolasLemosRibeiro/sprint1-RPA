# Evidências de Execução

Execução realizada em: 03/05/2026 19:45

## Estatísticas finais

- Motores cadastrados: 5
- Leituras coletadas: 25
- Ingestões registradas: 5
- Status das leituras: 24 OK, 1 WARNING

## Arquivos processados

- sensor_20260503_224107_920556.json (1154 bytes)
- sensor_20260503_224122_920222.json (1157 bytes)
- sensor_20260503_224137_918989.csv (461 bytes)
- sensor_20260503_224152_918496.csv (463 bytes)
- sensor_20260503_224207_920373.csv (459 bytes)


## Conteúdo do log (últimas 30 linhas)

\\\
2026-05-03 19:40:52 | INFO     | persistence:upsert_asset:24 - Asset criado | tag=MOT-003
2026-05-03 19:40:52 | INFO     | persistence:upsert_asset:24 - Asset criado | tag=MOT-004
2026-05-03 19:40:52 | INFO     | persistence:upsert_asset:24 - Asset criado | tag=MOT-005
2026-05-03 19:40:52 | SUCCESS  | seed:seed_assets:45 - Seed concluido | 5 ativos processados.
2026-05-03 19:40:52 | INFO     | watcher:start_watcher:37 - Watcher iniciado em /app/data/inbox
2026-05-03 19:40:52 | INFO     | scheduler:build_scheduler:23 - Scheduler | job 'inbox_scan' a cada 30s
2026-05-03 19:40:52 | INFO     | scheduler:build_scheduler:38 - Scheduler | job 'simulator' a cada 15s
2026-05-03 19:40:52 | INFO     | main:main:24 - Scheduler iniciado.
2026-05-03 19:40:52 | SUCCESS  | main:main:43 - Automacao rodando. Pressione Ctrl+C para parar.
2026-05-03 19:41:07 | INFO     | simulator:generate_batch:91 - Simulator | gerado sensor_20260503_224107_920556.json (5 leituras)
2026-05-03 19:41:22 | INFO     | ingestion:scan_inbox:191 - scan_inbox | 1 arquivo(s) pendente(s)
2026-05-03 19:41:22 | INFO     | ingestion:process_file:48 - ===== Iniciando ingestao | arquivo=sensor_20260503_224107_920556.json =====
2026-05-03 19:41:22 | INFO     | simulator:generate_batch:91 - Simulator | gerado sensor_20260503_224122_920222.json (5 leituras)
2026-05-03 19:41:22 | SUCCESS  | ingestion:process_file:140 - Ingestao concluida | arquivo=sensor_20260503_224107_920556.json status=SUCCESS ok=5 erro=0
2026-05-03 19:41:37 | INFO     | simulator:generate_batch:91 - Simulator | gerado sensor_20260503_224137_918989.csv (5 leituras)
2026-05-03 19:41:52 | INFO     | simulator:generate_batch:91 - Simulator | gerado sensor_20260503_224152_918496.csv (5 leituras)
2026-05-03 19:41:52 | INFO     | ingestion:scan_inbox:191 - scan_inbox | 2 arquivo(s) pendente(s)
2026-05-03 19:41:52 | INFO     | ingestion:process_file:48 - ===== Iniciando ingestao | arquivo=sensor_20260503_224122_920222.json =====
2026-05-03 19:41:52 | SUCCESS  | ingestion:process_file:140 - Ingestao concluida | arquivo=sensor_20260503_224122_920222.json status=SUCCESS ok=5 erro=0
2026-05-03 19:41:52 | INFO     | ingestion:process_file:48 - ===== Iniciando ingestao | arquivo=sensor_20260503_224137_918989.csv =====
2026-05-03 19:41:52 | SUCCESS  | ingestion:process_file:140 - Ingestao concluida | arquivo=sensor_20260503_224137_918989.csv status=SUCCESS ok=5 erro=0
2026-05-03 19:42:07 | INFO     | simulator:generate_batch:91 - Simulator | gerado sensor_20260503_224207_920373.csv (5 leituras)
2026-05-03 19:42:22 | INFO     | simulator:generate_batch:91 - Simulator | gerado sensor_20260503_224222_918323.json (5 leituras)
2026-05-03 19:42:22 | INFO     | ingestion:scan_inbox:191 - scan_inbox | 2 arquivo(s) pendente(s)
2026-05-03 19:42:22 | INFO     | ingestion:process_file:48 - ===== Iniciando ingestao | arquivo=sensor_20260503_224152_918496.csv =====
2026-05-03 19:42:22 | SUCCESS  | ingestion:process_file:140 - Ingestao concluida | arquivo=sensor_20260503_224152_918496.csv status=SUCCESS ok=5 erro=0
2026-05-03 19:42:22 | INFO     | ingestion:process_file:48 - ===== Iniciando ingestao | arquivo=sensor_20260503_224207_920373.csv =====
2026-05-03 19:42:22 | SUCCESS  | ingestion:process_file:140 - Ingestao concluida | arquivo=sensor_20260503_224207_920373.csv status=SUCCESS ok=5 erro=0
2026-05-03 19:44:21 | WARNING  | main:_shutdown:27 - Sinal 15 recebido - encerrando...
2026-05-03 19:44:21 | INFO     | main:_shutdown:37 - =========== RPA Motor Monitor - FIM ===========

\\\

## Como reproduzir

\\\ash
docker compose up --build
\\\

Aguarde 2-3 minutos e consulte o banco SQLite em `db/motor_monitor.db`.
