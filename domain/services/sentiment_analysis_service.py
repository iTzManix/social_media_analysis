from domain.entities.post import Post


class SentimentAnalysisService:
    def __init__(self) -> None:
        self._analyzer = None
        try:
            from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

            self._analyzer = SentimentIntensityAnalyzer()
        except Exception:
            self._analyzer = None

    def analyze(self, post: Post) -> Post:
        if post.sentiment_label and post.sentiment_compound is not None:
            return post

        if self._analyzer:
            scores = self._analyzer.polarity_scores(post.content)
            post.sentiment_compound = float(scores["compound"])
            post.sentiment_negative = float(scores["neg"])
            post.sentiment_neutral = float(scores["neu"])
            post.sentiment_positive = float(scores["pos"])
            post.sentiment_label = self._label_from_compound(post.sentiment_compound)
            return post

        post.sentiment_compound = post.sentiment_compound or 0.0
        post.sentiment_negative = post.sentiment_negative or 0.0
        post.sentiment_neutral = post.sentiment_neutral or 1.0
        post.sentiment_positive = post.sentiment_positive or 0.0
        post.sentiment_label = post.sentiment_label or "neutral"
        return post

    def _label_from_compound(self, compound: float) -> str:
        if compound >= 0.05:
            return "positive"
        if compound <= -0.05:
            return "negative"
        return "neutral"
