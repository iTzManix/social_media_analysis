CREATE KEYSPACE IF NOT EXISTS social_analytics
WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

USE social_analytics;

CREATE TABLE IF NOT EXISTS posts_by_id (
  post_id uuid PRIMARY KEY,
  user_id uuid,
  username text,
  content text,
  created_at timestamp,
  platform text,
  hashtags list<text>,
  likes_count int,
  comments_count int,
  shares_count int,
  sentiment_label text,
  sentiment_compound double,
  sentiment_negative double,
  sentiment_neutral double,
  sentiment_positive double,
  source_url text,
  raw_source text
);

CREATE TABLE IF NOT EXISTS posts_by_platform_date (
  platform text,
  created_at timestamp,
  post_id uuid,
  user_id uuid,
  username text,
  content text,
  hashtags list<text>,
  likes_count int,
  comments_count int,
  shares_count int,
  sentiment_label text,
  sentiment_compound double,
  source_url text,
  PRIMARY KEY ((platform), created_at, post_id)
) WITH CLUSTERING ORDER BY (created_at DESC, post_id ASC);

CREATE TABLE IF NOT EXISTS posts_by_sentiment_date (
  sentiment_label text,
  platform text,
  created_at timestamp,
  post_id uuid,
  user_id uuid,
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

CREATE TABLE IF NOT EXISTS users (
  user_id uuid PRIMARY KEY,
  username text,
  display_name text,
  bio text,
  avatar_url text,
  followers_count int,
  verified boolean,
  region text,
  registered_at timestamp,
  platform text
);

CREATE TABLE IF NOT EXISTS hashtags (
  hashtag_text text PRIMARY KEY,
  primary_language text,
  category text
);

CREATE TABLE IF NOT EXISTS hashtag_usage_counts (
  hashtag_text text PRIMARY KEY,
  total_uses counter
);

CREATE TABLE IF NOT EXISTS trends (
  bucket_start timestamp,
  hashtag text,
  trend_id uuid,
  bucket_end timestamp,
  score double,
  growth_velocity double,
  category text,
  platform text,
  PRIMARY KEY ((bucket_start), score, hashtag, trend_id)
) WITH CLUSTERING ORDER BY (score DESC, hashtag ASC, trend_id ASC);

CREATE TABLE IF NOT EXISTS trends_by_platform (
  platform text,
  bucket_end timestamp,
  trend_id uuid,
  hashtag text,
  bucket_start timestamp,
  score double,
  growth_velocity double,
  category text,
  PRIMARY KEY ((platform), bucket_end, trend_id)
) WITH CLUSTERING ORDER BY (bucket_end DESC, trend_id ASC);

CREATE TABLE IF NOT EXISTS sentiment_metrics (
  bucket_date date,
  platform text,
  sentiment_label text,
  total_count counter,
  PRIMARY KEY ((bucket_date), platform, sentiment_label)
);

CREATE TABLE IF NOT EXISTS daily_metrics (
  metric_date date,
  platform text,
  metric text,
  value double,
  PRIMARY KEY ((metric_date, platform), metric)
);
