import os
import httpx

from pydantic import BaseModel

from services.scans.config import settings

class AuditResult(BaseModel):
    is_false_positive: bool
    agent_explanation: str
    suggested_explanation: str

class IntelligenceClient:
    def __init__(self, base_url: str | None = None):
        self.base_url = base_url or os.getenv('INTELLIGENCE_SERVICE_URL', 'http://intelligence:8004')

    async def audit_batch(self, findings: list[dict], chunk_size: int = 5) -> list[AuditResult]:
        all_results: list[AuditResult] = []

        async with httpx.AsyncClient() as client:
            for i in range(0, len(findings), chunk_size):
                chunk = findings[i:i + chunk_size]

                payload = {
                    'findings': [
                        {
                            'file_path': f['file'],
                            'line_number': f['line_number'],
                            'category': f['category'],
                            'algorithm': f['algorithm'],
                            'matched_line': f['line_content'],
                            'code_context': f.get('code_context', '')
                        }
                        for f in chunk
                    ]
                }

                try:
                    response = await client.post(
                        f'{self.base_url}/intelligence/audit/batch',
                        headers={'X-Internal-Token': settings.secret_key},
                        json=payload,
                        timeout=180.0
                    )

                    if response.status_code == 200:
                        data = response.json()
                        all_results.extend(AuditResult(**item) for item in data['results'])

                    else:
                        all_results.extend(
                            AuditResult(
                                is_false_positive=False,
                                agent_explanation=f'Intelligence service error (status {response.status_code})',
                                suggested_explanation='Review manually'
                            )
                            for _ in chunk
                        )

                except Exception as exc:
                    all_results.extend(
                        AuditResult(
                            is_false_positive=False,
                            agent_explanation=f'AI service unavailable: {type(exc).__name__}: {exc}',
                            suggested_explanation='Review manually.'
                        )
                        for _ in chunk
                    )

        return all_results
