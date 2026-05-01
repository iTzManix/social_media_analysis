# API Documentation

Base URL local: `http://localhost:5000`

Redis backend local: `127.0.0.1:6381`.
Redis desde Redis Insight Docker: `redis:6379`.

Todas las respuestas de listados usan esta forma cuando aplica:

```json
{
  "data": [],
  "total": 0,
  "has_more": false
}
```

## Endpoints REST

| Metodo | URL | Descripcion |
|---|---|---|
| GET | `/` | Metadata basica del servicio |
| GET | `/api/health` | Estado de API, Redis y Cassandra |
| GET | `/api/posts` | Posts recientes, opcionalmente por plataforma |
| GET | `/api/posts/<post_id>` | Detalle de post por UUID |
| GET | `/api/posts/by-sentiment` | Posts por sentimiento, plataforma y rango de fechas |
| GET | `/api/trends` | Tendencias persistidas en Cassandra |
| GET | `/api/trends/hashtags` | Top hashtags desde Redis |
| GET | `/api/rankings/engagement` | Top posts por engagement desde Redis |
| GET | `/api/rankings/sentiment` | Top posts positivos o negativos desde Redis |
| GET | `/api/analytics/sentiment` | Distribucion de sentimiento |
| GET | `/api/analytics/engagement` | Resumen de engagement |
| GET | `/api/analytics/sentiment-timeline` | Serie diaria de sentimiento |
| GET | `/api/analytics/engagement-timeline` | Serie diaria de engagement |
| GET | `/api/analytics/dashboard` | Datos compactos para dashboard |
| GET | `/api/users/<user_id>` | Usuario por UUID |

No hay endpoints POST publicos por ahora. La escritura entra por el pipeline Kappa:
CSV -> Redis Stream -> Processor -> Cassandra/Redis.

## Health

```http
GET /api/health
```

Respuesta:

```json
{
  "api": "ok",
  "redis": "ok",
  "cassandra": "ok"
}
```

## Posts

```http
GET /api/posts?platform=reddit&limit=20
```

Parametros:

- `platform`: opcional, `twitter` o `reddit`
- `limit`: opcional, default `50`, maximo `500`

```http
GET /api/posts/<post_id>
```

```http
GET /api/posts/by-sentiment?sentiment=negative&platform=twitter&from=2020-03-01&to=2020-04-01&limit=50
```

Parametros:

- `sentiment`: requerido, `positive`, `negative` o `neutral`
- `platform`: requerido, `twitter` o `reddit`
- `from`: requerido, `YYYY-MM-DD`
- `to`: requerido, `YYYY-MM-DD`
- `limit`: opcional, default `50`, maximo `500`

Este endpoint usa Cassandra `posts_by_sentiment_date`, no hace scan completo.

## Rankings

```http
GET /api/rankings/engagement?platform=twitter&limit=20
```

Lee Redis sorted sets:

- `ranking:engagement`
- `ranking:engagement:twitter`
- `ranking:engagement:reddit`

Luego obtiene el detalle del post en Cassandra `posts_by_id`.

```http
GET /api/rankings/sentiment?type=negative&platform=reddit&limit=20
```

Parametros:

- `type`: `positive` o `negative`
- `platform`: opcional, `twitter` o `reddit`
- `limit`: opcional, default `20`, maximo `500`

## Trends

```http
GET /api/trends?limit=20
```

```http
GET /api/trends/hashtags?platform=twitter&limit=10
```

`/api/trends/hashtags` lee Redis sorted sets:

- `trends:hashtags`
- `trends:hashtags:twitter`
- `trends:hashtags:reddit`

## Analytics

```http
GET /api/analytics/sentiment
```

```http
GET /api/analytics/engagement
```

```http
GET /api/analytics/sentiment-timeline?platform=twitter&from=2020-01-01&to=2020-12-31
```

Respuesta:

```json
{
  "data": [
    {
      "date": "2020-03-01",
      "positive": 150,
      "negative": 80,
      "neutral": 200,
      "total_posts": 430,
      "avg_sentiment": 0.18
    }
  ]
}
```

```http
GET /api/analytics/engagement-timeline?platform=reddit&from=2020-01-01&to=2020-12-31
```

Respuesta:

```json
{
  "data": [
    {
      "date": "2020-03-01",
      "likes": 1000,
      "comments": 250,
      "shares": 40,
      "total_engagement": 1620,
      "avg_engagement": 12.4
    }
  ]
}
```

```http
GET /api/analytics/dashboard
```

```http
GET /api/analytics/dashboard?from=2020-03-01&to=2020-03-31
```

Sin rango usa datos calientes de Redis. Con rango agrega timelines desde Cassandra y cachea
la consulta en Redis durante 5 minutos.

## Users

```http
GET /api/users/<user_id>
```

Nota: Reddit no trae usuarios reales en el dataset, por lo que se usa un usuario tecnico
normalizado para esos posts.

## SocketIO

Cliente -> servidor:

- `subscribe_posts`

Servidor -> cliente:

- `connected`
- `subscribed`
- `new_post`
- `ranking_update`
- `metrics_update`

Payload `new_post`:

```json
{
  "event": "new_post",
  "post": {
    "post_id": "...",
    "platform": "twitter",
    "content": "...",
    "sentiment_label": "positive",
    "hashtags": ["covid_19"]
  }
}
```

## Pipeline Commands

Inicializar:

```powershell
.\venv\Scripts\activate
docker compose up -d
python manage.py init-schema
```

Limpiar datos:

```powershell
python manage.py reset-data
```

Cargar todo:

```powershell
python -m application.ingesta.dataset_ingester --source all --limit 0 --delay 0
python -m application.procesamiento.stream_processor --until-empty --count 500
```

Demo rapida:

```powershell
python -m application.ingesta.dataset_ingester --source mixed --limit 1000 --delay 0
python -m application.procesamiento.stream_processor --until-empty --count 500
```
