# Plan de Implementación: Analytics, Rankings y Métricas de Tiempo

## Contexto y Filosofía de Arquitectura

### Redis → Rankings en tiempo real, datos calientes
- Sorted sets por métrica (engagement, sentimiento)
- Contadores agregados por plataforma/sentimiento
- Top-N que se actualizan durante la ingesta (O(log N) por ZADD)
- TTL opcional para ranking por ventanas de tiempo

### Cassandra → Datos persistentes, consultas analíticas
- Histórico completo de posts
- Consultas por rangos de fecha + filtro de sentimiento
- Datos crudos para gráficas detalladas (time-series)
- Particionado inteligente para evitar scans de toda la tabla

### Capa de API → Orquestación + paginación + caché
- Endpoints que combinan Redis (ranking) + Cassandra (detalle)
- Paginación obligatoria (limit por defecto 50, max 500)
- Caché en Redis para queries pesadas repetidas

---

## Fase 1: Rankings Redis en Tiempo Real (Durante Ingesta)

### Qué cambia
Se modifican los sorted sets de Redis durante el procesamiento del stream para incluir **ranking por post individual**, no solo contadores agregados.

### Sorted sets nuevos

| Key | Score | Member | Descripción |
|---|---|---|---|
| `ranking:engagement` | `likes + comments*2 + shares*3` | `post_id` | Ranking global de posts por engagement |
| `ranking:engagement:twitter` | misma fórmula | `post_id` | Ranking por plataforma |
| `ranking:engagement:reddit` | misma fórmula | `post_id` | Ranking por plataforma |
| `ranking:positive` | `sentiment_compound` (0 a 1) | `post_id` | Posts más positivos |
| `ranking:negative` | `sentiment_compound` (-1 a 0) | `post_id` | Posts más negativos |
| `ranking:positive:twitter` | idem | `post_id` | Por plataforma |
| `ranking:negative:twitter` | idem | `post_id` | Por plataforma |
| `ranking:positive:reddit` | idem | `post_id` | Por plataforma |
| `ranking:negative:reddit` | idem | `post_id` | Por plataforma |

### Dónde se agrega
En `RedisCacheRepository.update_post_counters()`:

```python
# Engagement score
engagement_score = post.likes_count + post.comments_count * 2 + post.shares_count * 3
pipe.zadd("ranking:engagement", {str(post.post_id): engagement_score})
pipe.zadd(f"ranking:engagement:{post.platform}", {str(post.post_id): engagement_score})

# Sentiment ranking
compound = post.sentiment_compound or 0
if compound >= 0:
    pipe.zadd("ranking:positive", {str(post.post_id): compound})
    pipe.zadd(f"ranking:positive:{post.platform}", {str(post.post_id): compound})
else:
    pipe.zadd("ranking:negative", {str(post.post_id): abs(compound)})
    pipe.zadd(f"ranking:negative:{post.platform}", {str(post.post_id): abs(compound)})
```

### Performance
- Cada ZADD es O(log N) → con 600k posts es rápido
- Se ejecuta dentro del pipeline existente (sin round-trip extra)
- No afecta velocidad de ingesta significativamente

### Limpieza (opcional)
Para evitar que el ranking crezca indefinidamente:
- `ZREMRANGEBYRANK ranking:engagement 0 -100001` → mantener solo top 100k
- O usar expiración por fecha para rankings temporales

---

## Fase 2: Nueva Tabla Cassandra para Queries por Fecha + Sentimiento

### Problema actual
`posts_by_platform_date` tiene PK `((platform), created_at, post_id)`. Sirve para:
- Posts por plataforma ordenados por fecha ✓
- No sirve para filtrar por sentimiento + rango de fecha ✗

### Nueva tabla

```cql
CREATE TABLE IF NOT EXISTS posts_by_sentiment_date (
  sentiment_label text,
  platform text,
  created_at timestamp,
  post_id uuid,
  username text,
  content text,
  hashtags list<text>,
  likes_count int,
  comments_count int,
  shares_count int,
  sentiment_compound double,
  source_url text,
  PRIMARY KEY ((sentiment_label, platform), created_at, post_id)
) WITH CLUSTERING ORDER BY (created_at DESC, post_id ASC);
```

### Qué permite
- `SELECT * FROM posts_by_sentiment_date WHERE sentiment_label = 'negative' AND platform = 'twitter' AND created_at >= X AND created_at <= Y`
- Posts negativos de twitter entre 2 fechas → directo, sin scan

### Tabla adicional para timeline de métricas
Para gráficas de evolución temporal (sentimiento día a día):

```cql
CREATE TABLE IF NOT EXISTS daily_metrics (
  date date,
  platform text,
  metric text,
  value double,
  PRIMARY KEY ((date, platform), metric)
);
```

Métricas a almacenar: `total_posts`, `positive_count`, `negative_count`, `neutral_count`, `avg_sentiment`, `total_engagement`, `avg_engagement`

### Dónde se escribe
En `PostRepository.save()`:
- INSERT adicional en `posts_by_sentiment_date`
- UPDATE/UPSERT en `daily_metrics` (agregando al día correspondiente)

---

## Fase 3: Nuevos Endpoints API

### 3.1 Rankings Redis (rápidos, sin rango de fecha)

```
GET /api/rankings/engagement?platform=twitter&limit=20
```
Respuesta: Lista de posts con engagement score, content, sentiment, created_at.
Lee `ZRANGE ranking:engagement:twitter 0 -20 WITHSCORES` (reverso = mayor primero).
Luego hace lookup en Cassandra para obtener detalles de cada post_id.

```
GET /api/rankings/sentiment?type=negative&platform=reddit&limit=20
```
`type`: `positive` o `negative`
Lee `ZRANGE ranking:{type}:{platform} 0 -{limit} WITHSCORES`.

**Performance**: O(log N + K*M) donde K=posts en ranking, M=lookup en Cassandra.
Con K=20 es instantáneo.

### 3.2 Posts por Fecha + Sentimiento (Cassandra)

```
GET /api/posts/by-sentiment?sentiment=negative&platform=twitter&from=2020-03-01&to=2020-04-01&limit=50
```
Query directa a `posts_by_sentiment_date` con rango de fechas.
`from` y `to` son requeridos para evitar full scan.

### 3.3 Timeline para Gráficas

```
GET /api/analytics/sentiment-timeline?platform=twitter&from=2020-01-01&to=2020-12-31
```
Lee `daily_metrics` y devuelve array:
```json
{
  "data": [
    {"date": "2020-03-01", "positive": 150, "negative": 80, "neutral": 200},
    {"date": "2020-03-02", "positive": 120, "negative": 95, "neutral": 180}
  ]
}
```
Ideal para gráficas de línea.

```
GET /api/analytics/engagement-timeline?platform=reddit&from=...&to=...
```
Mismo formato: likes, comments, shares, total por día.

### 3.4 Dashboard Extendido

```
GET /api/analytics/dashboard?from=2020-03-01&to=2020-03-31
```
Incluir parámetros opcionales `from`/`to`. Si no se pasan, usa datos totales actuales (Redis).
Si se pasan, consulta Cassandra para el período.

---

## Fase 4: Optimización para Frontend

### Paginación
Todos los endpoints aceptan `limit` (default 50, max 500) y devuelven:
```json
{
  "data": [...],
  "total": 15420,
  "has_more": true
}
```

### Caché para queries pesadas
Queries de timeline con `from/to` se cachean en Redis:
- Key: `cache:timeline:sentiment:twitter:2020-01-01:2020-12-31`
- TTL: 5 minutos (los datos históricos no cambian)
- Solo se recalcula si el cache no existe

### WebSocket para actualizaciones en vivo
El frontend puede suscribirse a:
- `ranking_update` → cuando un nuevo post entra al top 10
- `metrics_update` → cuando se actualizan los contadores diarios

---

## Archivos a Crear/Modificar

### Nuevos archivos
```
api/routes/rankings.py          → Endpoints de rankings Redis
infrastructure/repositories/ranking_repository.py → Acceso a sorted sets
domain/entities/daily_metric.py → Entidad para métricas diarias
```

### Archivos a modificar
```
infrastructure/cassandra/schema.cql
  → Agregar posts_by_sentiment_date y daily_metrics

infrastructure/repositories/post_repository.py
  → INSERT en posts_by_sentiment_date
  → Métodos: list_by_sentiment_date, get_sentiment_timeline, get_engagement_timeline

infrastructure/repositories/redis_cache_repository.py
  → Métodos: update_post_rankings, top_engagement, top_by_sentiment

application/visualizacion/analytics_service.py
  → Métodos: sentiment_timeline, engagement_timeline

application/visualizacion/dashboard_service.py
  → Parámetros from/to en summary()

manage.py
  → Comando para migrar schema (init-schema debe ser idempotente)
```

---

## Flujo de Ingesta Actualizado

```
CSV → DatasetIngester → Redis Stream → StreamProcessor
                                              ↓
                                    1. Sentiment Analysis
                                    2. User save
                                    3. Post save → Cassandra (3 tablas)
                                    4. Cache update → Redis (contadores + rankings)
                                    5. Trend detection → Cassandra
                                    6. WebSocket publish
```

---

## Resumen de Responsabilidades

| Capa | Qué hace | Ejemplo |
|---|---|---|
| **Redis Rankings** | Top-N en tiempo real, acceso O(log N) | "Top 20 posts más engagement" |
| **Redis Counters** | Métricas agregadas actuales | "Total posts: 650k, positivos: 300k" |
| **Cassandra Posts** | Histórico completo, queries por fecha+sentimiento | "Posts negativos entre marzo y abril" |
| **Cassandra Metrics** | Time-series para gráficas | "Evolución diaria de sentimiento" |
| **API + Caché** | Orquestación, paginación, cache | Combinar ranking + detalles |

---

## Criterios de Éxito

1. Rankings Redis se actualizan durante ingesta sin degradar performance
2. Queries por fecha + sentimiento no hacen full scan de Cassandra
3. Timeline devuelve datos en formato listo para gráficas (Chart.js, Recharts, etc.)
4. Todos los endpoints tienen límites y paginación
5. Cache evita queries redundantes al frontend
