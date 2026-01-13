from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    app_name: str = Field(default="Acuity-Auction API", alias="APP_NAME")
    env: str = Field(default="dev", alias="ENV")

    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")

    host: str = Field(default="127.0.0.1", alias="HOST")
    port: int = Field(default=8000, alias="PORT")

    cors_origins: str = Field(default="http://localhost:5173", alias="CORS_ORIGINS")

    database_url: str = Field(
        default="sqlite+aiosqlite:///./acuity.db", alias="DATABASE_URL"
    )

    # Auth / Keycloak
    auth_enabled: bool = Field(default=False, alias="AUTH_ENABLED")
    auth_dev_bypass: bool = Field(default=True, alias="AUTH_DEV_BYPASS")

    keycloak_issuer: str = Field(
        default="http://localhost:8080/realms/acuity", alias="KEYCLOAK_ISSUER"
    )
    keycloak_audience: str = Field(default="acuity-frontend", alias="KEYCLOAK_AUDIENCE")
    keycloak_jwks_url: str = Field(
        default="http://localhost:8080/realms/acuity/protocol/openid-connect/certs",
        alias="KEYCLOAK_JWKS_URL",
    )

    # Redis
    enable_redis: bool = Field(default=False, alias="ENABLE_REDIS")
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")

    # Kafka
    enable_kafka: bool = Field(default=False, alias="ENABLE_KAFKA")
    kafka_bootstrap_servers: str = Field(
        default="localhost:9092", alias="KAFKA_BOOTSTRAP_SERVERS"
    )
    kafka_client_id: str = Field(default="acuity-auction-api", alias="KAFKA_CLIENT_ID")

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
