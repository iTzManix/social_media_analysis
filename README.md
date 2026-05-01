# Social Analytics Backend

Backend Flask para una plataforma de analisis de redes sociales con arquitectura Kappa.
Los datasets historicos se publican como eventos en Redis Streams para simular flujo en
tiempo real; un processor consume el stream, calcula sentimiento/tendencias y persiste
resultados en Cassandra.

## Stack

- Flask REST API y SocketIO
- Redis 7.2 para Streams, Pub/Sub, contadores y rankings calientes
- Cassandra 5.0 para historico consultable
- Redis Insight en `http://localhost:5540`
- Datasets CSV locales de Twitter/COVID y Reddit

## Puertos

- API Flask: `http://localhost:5000`
- Redis Insight: `http://localhost:5540`
- Cassandra CQL: `localhost:9042`
- Redis Docker desde Windows: `127.0.0.1:6381`
- Redis desde Redis Insight Docker: `redis:6379`

El puerto Redis local usa `6381` para evitar conflictos con Redis/Memurai instalado en
Windows.

## Primer Arranque

```powershell
.\venv\Scripts\activate
python -m pip install -r requirements.txt
docker compose up -d
python manage.py init-schema
```

## Limpiar Datos

Usa esto antes de una carga completa si hiciste pruebas previas:

```powershell
python manage.py reset-data
```

Esto hace:

- `FLUSHDB` en Redis DB 0
- `TRUNCATE` en tablas Cassandra del proyecto

## Carga Completa

El proyecto ya soporta leer todos los CSV de:

- `datasets/covid kaggle/*.csv`
- `datasets/reddit kaggle/*.csv`

Terminal 1, publicar todos los eventos al stream:

```powershell
python -m application.ingesta.dataset_ingester --source all --limit 0 --delay 0
```

Terminal 2, procesar el stream hasta vaciarlo:

```powershell
python -m application.procesamiento.stream_processor --until-empty --count 500
```

`--limit 0` significa procesar todo. La carga completa puede tardar bastante porque son
mas de 600 mil filas.

## Demo Mas Rapida

```powershell
python manage.py reset-data
python -m application.ingesta.dataset_ingester --source mixed --limit 1000 --delay 0
python -m application.procesamiento.stream_processor --until-empty --count 500
python app.py
```

## Verificacion Redis

```powershell
docker exec -it social-redis redis-cli
```

Comandos utiles:

```redis
KEYS *
XLEN social-events
XINFO GROUPS social-events
HGETALL metrics:platform_posts
HGETALL metrics:sentiment:twitter
HGETALL metrics:sentiment:reddit
ZREVRANGE trends:hashtags 0 10 WITHSCORES
ZREVRANGE ranking:engagement 0 10 WITHSCORES
ZREVRANGE ranking:positive 0 10 WITHSCORES
ZREVRANGE ranking:negative 0 10 WITHSCORES
```

## Verificacion Cassandra

```powershell
docker exec -it social-cassandra cqlsh
```

Comandos utiles:

```sql
USE social_analytics;
DESCRIBE TABLES;
SELECT COUNT(*) FROM posts_by_platform_date;
SELECT platform, created_at, post_id, sentiment_label
FROM posts_by_platform_date
WHERE platform = 'reddit'
LIMIT 10;
SELECT platform, created_at, post_id, sentiment_label
FROM posts_by_platform_date
WHERE platform = 'twitter'
LIMIT 10;
SELECT sentiment_label, platform, created_at, post_id
FROM posts_by_sentiment_date
WHERE sentiment_label = 'negative' AND platform = 'twitter'
LIMIT 10;
SELECT * FROM daily_metrics
WHERE metric_date = '2020-04-19' AND platform = 'twitter';
```

## Ejecutar API

```powershell
python app.py
```

Endpoints principales:

- `GET /api/health`
- `GET /api/posts?platform=twitter&limit=50`
- `GET /api/posts/<post_id>`
- `GET /api/posts/by-sentiment?sentiment=negative&platform=twitter&from=2020-03-01&to=2020-04-01&limit=50`
- `GET /api/trends`
- `GET /api/trends/hashtags?platform=reddit&limit=10`
- `GET /api/rankings/engagement?platform=twitter&limit=20`
- `GET /api/rankings/sentiment?type=negative&platform=reddit&limit=20`
- `GET /api/analytics/sentiment`
- `GET /api/analytics/engagement`
- `GET /api/analytics/sentiment-timeline?platform=twitter&from=2020-01-01&to=2020-12-31`
- `GET /api/analytics/engagement-timeline?platform=reddit&from=2020-01-01&to=2020-12-31`
- `GET /api/analytics/dashboard`
- `GET /api/analytics/dashboard?from=2020-03-01&to=2020-03-31`
- `GET /api/users/<user_id>`

## Flujo Kappa

```text
CSV historicos
  -> DatasetIngester
  -> Redis Stream social-events
  -> StreamProcessor
  -> Cassandra historico + Redis rankings/counters
  -> Flask REST API + SocketIO
  -> Frontend Next.js
```

## WebSocket

SocketIO emite:

- `connected`
- `subscribed`
- `new_post`

El frontend puede emitir `subscribe_posts` para confirmar suscripcion logica a posts.
