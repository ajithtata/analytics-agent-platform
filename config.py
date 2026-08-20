from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    openai_api_key: str | None = None
    gemini_api_key: str | None = None
    gemini_agent_url: str | None = None

    qwen_api_key: str
    qwen_base_url: str
    qwen_model: str

    client_id: str | None = None
    client_secret: str | None = None
    tenant_id: str | None = None
    dataset_id: str | None = None

    data_model_schema: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()