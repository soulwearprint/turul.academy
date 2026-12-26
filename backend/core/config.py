from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    environment: str = "development"
    # Child accounts (backend/core/child_codes.py). Without a pepper the child endpoints answer 503.
    child_code_pepper: str = ""
    # Domain of the throwaway addresses child Auth users get. Must not receive mail (see the spec).
    child_email_domain: str = "child.invalid"

    class Config:
        env_file = ".env"
        extra = "ignore"  # AI provider keys live in .env too; backend doesn't need them


settings = Settings()
