import os

DUMMY_ENV = {
    'DEBUG': 'true',
    'SECRET_KEY': 'test-secret-key-for-pytest-only-not-for-prod',
    'ACCOUNTS_DATABASE_URL': 'postgresql+psycopg://postgres:postgres@localhost:5432/transit_accounts_db',
    'REPOSITORIES_DATABASE_URL': 'postgresql+psycopg://postgres:postgres@localhost:5432/transit_repositories_db',
    'SCANS_DATABASE_URL': 'postgresql+psycopg://postgres:postgres@localhost:5432/transit_scans_db',
    'GOOGLE_CLIENT_ID': 'test-google-client-id',
    'GOOGLE_CLIENT_SECRET': 'test-google-client-secret',
    'GOOGLE_REDIRECT_URI': 'http://localhost:8000/api/v1/auth/google/callback',
    'GITHUB_CLIENT_ID': 'test-github-client-id',
    'GITHUB_CLIENT_SECRET': 'test-github-client-secret',
    'GITHUB_REDIRECT_URI': 'http://localhost:8000/api/v1/auth/github/callback',
}

for key, value in DUMMY_ENV.items():
    os.environ.setdefault(key, value)
