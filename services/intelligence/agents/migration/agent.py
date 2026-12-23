from .schemas import MigrationPlanRequest, MigrationPlanResponse
from ..core.base import BaseAgent
from ...rag.vector_store import VectorStore

class MigrationPlannerAgent(BaseAgent):
    def __init__(self, model_name: str | None = None, base_url: str | None = None, vector_store: VectorStore | None = None):
        super().__init__(model_name=model_name, base_url=base_url)

        self.vector_store = vector_store or VectorStore()

    def _build_prompt(self, request: MigrationPlanRequest, rag_guidance: str) -> str:
        return f"""
            You are an expert cryptographic software engineer performing an automated Post-Quantum Cryptography (PQC) migration.

            Vulnerability Details:
            - File Path: {request.file_path}
            - Line Number: {request.line_number}
            - Flagged Algorithm: {request.algorithm} ({request.category})

            Original File Content:
            ```
            {request.code_content}
            ```

            Authoritative Migration Guidance (from Knowledge Base):
            \"\"\"
            {rag_guidance}
            \"\"\"

            Task:
            Rewrite the file ONLY to migrate the flagged legacy algorithm to its approved standard replacement.
            1. Add all necessary new imports at the top of the file.
            2. Remove obsolete/unused imports that are no longer referenced (e.g. rsa, ec, dsa).
            3. Use ONLY real, valid APIs:
               - Broken hashes (MD5, SHA-1) -> hashlib.sha256(...) or hashlib.sha512(...) (do NOT use oqs for hashing).
               - Key exchange / encryption (RSA-KEM, DH, ECDH, X25519) -> import oqs; with oqs.KeyEncapsulation('ML-KEM-768') as kem: ...
               - Digital signatures (RSA signing, ECDSA, Ed25519) -> import oqs; with oqs.Signature('ML-DSA-65') as sig: ...
               - NEVER use fake APIs like OQS.KeyPair, OQS.KeyAlg, or broken algorithms like SIKE or Rainbow.
            4. Do NOT alter unrelated lines or unflagged cryptography unless strictly required.
            5. Preserve overall logic and return types so other files do not break.

            Output ONLY a valid JSON object matching this exact format:
            {{
              "migrated_file_content": "<escaped string of the full updated python file>",
              "explanation": "<brief explanation of the changes>",
              "library_required": "<'stdlib hashlib' or 'liboqs-python'>",
              "complexity": "LOW"
            }}
        """

    async def plan_migration(self, request: MigrationPlanRequest) -> MigrationPlanResponse:
        rag_guidance = 'Migrate to modern approved standard.'

        try:
            query = f'Migration guidance replacing {request.algorithm} in {request.category}'
            docs = await self.vector_store.search(query, limit=3)

            if docs:
                rag_guidance = '\n\n'.join([f"[{d.get('title')}]: {d.get('content')}" for d in docs])

        except Exception as e:
            print(f'Warning: Qdrant lookup failed during migration planning: {e}')

        messages = [
            {
                'role': 'system',
                'content': (
                    'You are a migration planning agent. You MUST reply ONLY with a valid JSON object matching this schema: '
                    '{"migrated_file_content": "string", "explanation": "string", "library_required": "string", "complexity": "string"}'
                )
            },
            {
                'role': 'user',
                'content': self._build_prompt(request, rag_guidance)
            }
        ]

        response_text = await self.chat(messages, temperature=0.0, timeout=300.0)

        return MigrationPlanResponse.model_validate_json(response_text)
