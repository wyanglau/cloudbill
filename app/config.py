"""Application settings, loaded from environment variables (and .env in dev)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

# The goal spec asked for claude-3-5-haiku, but that model was retired by Anthropic
# on 2026-02-19 (requests 404). claude-haiku-4-5 is its official cost-efficient
# replacement; override via ANTHROPIC_MODEL.
DEFAULT_ANTHROPIC_MODEL = "claude-haiku-4-5"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://cloudbill:cloudbill@localhost:5432/cloudbill"

    anthropic_api_key: str = ""
    anthropic_model: str = DEFAULT_ANTHROPIC_MODEL

    anomaly_threshold_pct: float = 20.0
    anomaly_min_spend_usd: float = 1.0

    aws_region: str = "us-east-1"
    cost_lookback_days: int = 30

    # GCP: full BigQuery billing-export table id, e.g.
    # my-project.billing.gcp_billing_export_v1_XXXXXX (auth via ADC)
    gcp_billing_table: str = ""
    # Azure: subscription to query; auth via DefaultAzureCredential
    # (AZURE_TENANT_ID / AZURE_CLIENT_ID / AZURE_CLIENT_SECRET or CLI login)
    azure_subscription_id: str = ""

    # Demo mode: all providers serve deterministic synthetic data (no cloud creds
    # needed) and the DB is auto-seeded on startup. For presentations/trials.
    demo_mode: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
