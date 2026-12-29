import httpx

from ...config import settings

class BaseAgent:
    def __init__(self, model_name: str | None = None, base_url: str | None = None):
        raw_url = base_url or settings.llm_base_url

        self.base_url = f"{raw_url.rstrip('/')}/chat/completions"
        self.model_name = model_name or settings.llm_model

    # Send a chat request to the LLM backend and return the response content string
    async def chat(
            self,
            messages: list[dict],
            format: str | None = 'json',
            temperature: float = 0.1,
            timeout: float = 90.0
    ) -> str:
        payload = {
            'model': self.model_name,
            'messages': messages,
            'temperature': temperature,
            'stream': False
        }

        if format == 'json':
            payload['response_format'] = {'type': 'json_object'}

        headers = {'Content-Type': 'application/json'}

        if settings.llm_api_key:
            headers['Authorization'] = f'Bearer {settings.llm_api_key}'

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.base_url,
                headers=headers,
                json=payload,
                timeout=timeout
            )

            if response.status_code != 200:
                raise RuntimeError(
                    f'LLM backend returned status {response.status_code}: {response.text}'
                )

            data = response.json()

            return data['choices'][0]['message']['content']  # Unpack the format the backend returns
