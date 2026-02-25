"""
Módulo de Análise de Sentimento - Bot Maria Helena v2
Autor: Marcos - Engenheiro de Software & AI

Fontes de sentimento:
- NewsAPI (notícias globais sobre Bitcoin)
- Twitter/X (influenciadores cripto)
- Fear & Greed Index (sentimento geral do mercado)

Melhorias sobre v1:
- Cache de resultados para evitar chamadas excessivas
- Fallback se uma API falhar
- Sistema de pontuação numérica (-100 a +100)
"""
import logging
import time
import requests
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from config.settings import APIConfig

logger = logging.getLogger('MariaHelena.Sentiment')


class SentimentAnalyzer:
    """Analisador de sentimento multi-fonte com cache e fallback."""

    def __init__(self):
        self.vader = SentimentIntensityAnalyzer()
        self._cache = {}
        self._cache_ttl = 300  # 5 minutos de cache

    def analyze(self) -> dict:
        """
        Executa análise de sentimento de todas as fontes disponíveis.
        Retorna um score consolidado de -100 a +100.
        """
        scores = []
        details = []

        # 1. Sentimento de Notícias
        news_score = self._get_news_sentiment()
        if news_score is not None:
            scores.append(('news', news_score, 0.40))  # peso 40%
            details.append(f"Notícias: {news_score:+.0f}")

        # 2. Sentimento do Twitter
        twitter_score = self._get_twitter_sentiment()
        if twitter_score is not None:
            scores.append(('twitter', twitter_score, 0.30))  # peso 30%
            details.append(f"Twitter: {twitter_score:+.0f}")

        # 3. Fear & Greed Index
        fg_score = self._get_fear_greed_index()
        if fg_score is not None:
            scores.append(('fear_greed', fg_score, 0.30))  # peso 30%
            details.append(f"Fear&Greed: {fg_score:+.0f}")

        if not scores:
            logger.warning("Nenhuma fonte de sentimento disponível")
            return {
                'signal': 'NEUTRO',
                'score': 0,
                'details': 'Nenhuma fonte disponível',
            }

        # Calcular score ponderado
        total_weight = sum(w for _, _, w in scores)
        weighted_score = sum(s * w for _, s, w in scores) / total_weight

        # Determinar sinal
        if weighted_score >= 20:
            signal = "POSITIVO"
        elif weighted_score <= -20:
            signal = "NEGATIVO"
        else:
            signal = "NEUTRO"

        result = {
            'signal': signal,
            'score': round(weighted_score),
            'details': ' | '.join(details),
        }

        logger.info(
            f"Sentimento: {signal} (score={weighted_score:+.0f}) | "
            f"{' | '.join(details)}"
        )
        return result

    def _get_news_sentiment(self) -> float | None:
        """Analisa sentimento de notícias via NewsAPI."""
        cache_key = 'news_sentiment'
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        try:
            if not APIConfig.NEWS_API_KEY:
                logger.warning("NEWS_API_KEY não configurada")
                return None

            url = (
                f'https://newsapi.org/v2/everything?'
                f'q=Bitcoin+OR+crypto&language=en&sortBy=publishedAt&pageSize=15&'
                f'apiKey={APIConfig.NEWS_API_KEY}'
            )
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            articles = response.json().get('articles', [])

            if not articles:
                return 0.0

            total_score = sum(
                self.vader.polarity_scores(
                    f"{a.get('title', '')} {a.get('description', '')}"
                )['compound']
                for a in articles[:15]
            )
            avg = total_score / min(len(articles), 15)

            # Converter para escala -100 a +100
            score = avg * 100
            self._set_cache(cache_key, score)
            return score

        except Exception as e:
            logger.error(f"Erro ao buscar notícias: {e}")
            return None

    def _get_twitter_sentiment(self) -> float | None:
        """Analisa sentimento do Twitter/X."""
        cache_key = 'twitter_sentiment'
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        try:
            if not APIConfig.TWITTER_BEARER_TOKEN:
                logger.warning("TWITTER_BEARER_TOKEN não configurado")
                return None

            headers = {"Authorization": f"Bearer {APIConfig.TWITTER_BEARER_TOKEN}"}
            all_tweets = []

            for user_id in APIConfig.TWITTER_USER_IDS:
                url = f"https://api.twitter.com/2/users/{user_id}/tweets?max_results=5"
                response = requests.get(url, headers=headers, timeout=10)
                if response.status_code == 200:
                    tweet_data = response.json().get('data', [])
                    if tweet_data:
                        all_tweets.extend(tweet_data)

            if not all_tweets:
                return 0.0

            total_score = sum(
                self.vader.polarity_scores(tweet['text'])['compound']
                for tweet in all_tweets
            )
            avg = total_score / len(all_tweets)

            score = avg * 100
            self._set_cache(cache_key, score)
            return score

        except Exception as e:
            logger.error(f"Erro ao buscar Twitter: {e}")
            return None

    def _get_fear_greed_index(self) -> float | None:
        """Obtém o Fear & Greed Index do mercado cripto."""
        cache_key = 'fear_greed'
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        try:
            url = "https://api.alternative.me/fng/?limit=1"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json().get('data', [])

            if not data:
                return None

            # Fear & Greed vai de 0 (medo extremo) a 100 (ganância extrema)
            fg_value = int(data[0]['value'])

            # Converter para escala -100 a +100
            # 0 (medo extremo) -> -100, 50 (neutro) -> 0, 100 (ganância) -> +100
            score = (fg_value - 50) * 2
            self._set_cache(cache_key, score)
            return score

        except Exception as e:
            logger.error(f"Erro ao buscar Fear & Greed Index: {e}")
            return None

    # ================================================================
    # CACHE
    # ================================================================

    def _get_cached(self, key: str):
        """Retorna valor do cache se ainda válido."""
        if key in self._cache:
            value, timestamp = self._cache[key]
            if time.time() - timestamp < self._cache_ttl:
                return value
        return None

    def _set_cache(self, key: str, value):
        """Armazena valor no cache."""
        self._cache[key] = (value, time.time())
