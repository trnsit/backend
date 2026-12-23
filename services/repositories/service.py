import httpx

from uuid import UUID

from fastapi import HTTPException

from .models import Repository
from .store import RepositoryStore
from .schemas import RepositoryCreate, RepositoryUpdate

class RepositoryService:
    def __init__(self, store: RepositoryStore):
        self.store = store

    async def get_by_id(self, user_id: UUID, repository_id: UUID) -> Repository:
        result = await self.store.get_by_id(user_id, repository_id)

        if not result:
            raise HTTPException(
                status_code=404,
                detail='Repository not found'
            )

        return result

    async def list_by_user(self, user_id: UUID) -> list[Repository]:
        return await self.store.list_by_user(user_id)

    async def create(self, user_id: UUID, data: RepositoryCreate) -> Repository:
        return await self.store.create(user_id, data)

    async def update(self, user_id: UUID, repository_id: UUID, data: RepositoryUpdate) -> Repository:
        result = await self.store.update(user_id, repository_id, data)

        if not result:
            raise HTTPException(
                status_code=404,
                detail='Repository not found'
            )

        return result

    async def delete(self, user_id: UUID, repository_id: UUID) -> bool:
        result = await self.store.delete(user_id, repository_id)

        if not result:
            raise HTTPException(
                status_code=404,
                detail='Repository not found'
            )

        return result

    async def list_github_repositories(self, token: str) -> list[dict]:
        async with httpx.AsyncClient() as client:
            headers = {
                'Authorization': f'token {token}',
                'Accept': 'application/vnd.github.v3+json',
                'User-Agent': 'Transit-App'
            }

            response = await client.get(
                'https://api.github.com/user/repos?per_page=100&sort=updated',
                headers=headers
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f'Failed to fetch repositories from GitHub: {response.text}'
                )

            repositories = response.json()

            return [
                {
                    'provider': 'github',
                    'external_repo_id': str(repo['id']),
                    'name': repo['name'],
                    'full_name': repo['full_name'],
                    'url': repo['html_url'],
                    'default_branch': repo['default_branch'],
                    'is_private': repo['private']
                }
                for repo in repositories
            ]

    async def get_github_file_content(self, repo: Repository, file_path: str, token: str | None) -> str:
        clean_path = file_path.replace('\\', '/').lstrip('/')

        async with httpx.AsyncClient() as client:
            headers = {
                'Accept': 'application/vnd.github.raw+json',
                'User-Agent': 'Transit-App',
            }

            if token:
                headers['Authorization'] = f'token {token}'

            res = await client.get(
                f'https://api.github.com/repos/{repo.full_name}/contents/{clean_path}?ref={repo.default_branch}',
                headers=headers
            )

            if res.status_code == 404:
                raise HTTPException(
                    status_code=404,
                    detail='File not found in repository'
                )

            if res.status_code != 200:
                raise HTTPException(
                    status_code=res.status_code,
                    detail=f'Failed to fetch file from Github: {res.text}'
                )

            return res.text
