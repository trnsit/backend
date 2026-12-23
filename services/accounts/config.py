from app.core.config import BaseServiceSettings

class AccountsSettings(BaseServiceSettings):
    accounts_database_url: str

    refresh_token_expire_days: int = 30

    password_reset_expire_minutes: int = 30

    # GOOGLE OAUTH
    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str

    # GITHUB OAUTH
    github_client_id: str
    github_client_secret: str
    github_redirect_uri: str

    # EMAIL PROVIDER CONFIG
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None    

settings = AccountsSettings()
