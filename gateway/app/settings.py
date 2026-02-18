from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    vllm_base_url: str = "http://localhost:8000/v1"
    vllm_api_key: str = "EMPTY"
    default_model: str = "Qwen/Qwen2.5-0.5B-Instruct"
    request_timeout_seconds: float = 120.0

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)


settings = Settings()
