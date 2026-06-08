from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    sync_database_url: str
    secret_key: str = "dev-secret-key"
    anthropic_api_key: str = ""
    youtube_api_key: str = ""
    youtube_whitelist_channels: str = ""
    retire_threshold: float = 0.40
    min_sample_for_retire: int = 20

    @property
    def whitelist_channels(self) -> list[str]:
        return [c.strip() for c in self.youtube_whitelist_channels.split(",") if c.strip()]

    class Config:
        env_file = ".env"


settings = Settings()
