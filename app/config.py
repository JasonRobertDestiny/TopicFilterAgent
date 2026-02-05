"""Application configuration."""

import os
from pathlib import Path

basedir = Path(__file__).parent.parent


class Config:
    """Base configuration."""

    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key')

    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f'sqlite:///{basedir}/topic_filter.db'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # LLM
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
    OPENAI_BASE_URL = os.environ.get('OPENAI_BASE_URL', 'https://api.openai.com/v1')
    OPENAI_MODEL = os.environ.get('OPENAI_MODEL', 'gpt-4o')

    # Proxy
    HTTP_PROXY = os.environ.get('HTTP_PROXY')
    HTTPS_PROXY = os.environ.get('HTTPS_PROXY')

    # Topic settings
    TOPIC_MIN_SCORE = int(os.environ.get('TOPIC_MIN_SCORE', '50'))
    TOPIC_FRESHNESS_HOURS = int(os.environ.get('TOPIC_FRESHNESS_HOURS', '72'))

    # Scheduler settings
    COLLECTION_ENABLE_SCHEDULE = os.environ.get('COLLECTION_ENABLE_SCHEDULE', 'false').lower() == 'true'
    COLLECTION_INTERVAL_MINUTES = int(os.environ.get('COLLECTION_INTERVAL_MINUTES', '60'))

    # LLM matching settings
    USE_LLM_MATCHING = os.environ.get('USE_LLM_MATCHING', 'false').lower() == 'true'
    LLM_MATCH_THRESHOLD = float(os.environ.get('LLM_MATCH_THRESHOLD', '0.3'))


class DevelopmentConfig(Config):
    """Development configuration."""

    DEBUG = True


class ProductionConfig(Config):
    """Production configuration."""

    DEBUG = False


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
