import httpx

from ..config import settings

async def get_embedding(text: str) -> list[float]:
    url = f"{settings.embedding_base_url.rstrip('/')}/embeddings"

    payload = {
        'model': settings.embedding_model,
        'input': text,
        'dimensions': settings.embedding_dimensions
    }

    headers = {'Content-Type': 'application/json'}

    if settings.embedding_api_key:
        headers['Authorization'] = f'Bearer {settings.embedding_api_key}'

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, headers=headers, json=payload)

        if response.status_code != 200:
            raise RuntimeError(
                f'Failed to generate embedding: {response.status_code} - {response.text}'
            )

        data = response.json()

        return data['data'][0]['embedding']
