from .service import IntelligenceService
from .clients.accounts import AccountsClient

def get_intelligence_service() -> IntelligenceService:
    return IntelligenceService()

def get_accounts_client() -> AccountsClient:
    return AccountsClient()
