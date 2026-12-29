from fastapi import Response

from .config import settings

REFRESH_COOKIE_NAME = 'transit_refresh_token'
REFRESH_COOKIE_PATH = '/api/v1/auth'

def set_refresh_cookie(response: Response, raw_token: str) -> None:
    is_https = settings.frontend_url.startswith('https://')

    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=raw_token,
        httponly=True,  # JavaScript can't access the cookie.
        secure=is_https,  # *
        samesite='none' if is_https else 'lax',  # Prevents CSRF.
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path=REFRESH_COOKIE_PATH
    )

""" *Setting 'secure' True will resist the browser from sending this cookie over insecure http, but only over https.
That's why the secure attribute is provided with the 'settings.frontend_url.startswith('https://')' value,
because Python will infer the value as either True or False accordingly. In this way, we can set 'frontend_url' with proper
https in production (dynamically through env variables) so that in production, this cookie won't be sent over http. """

def clear_refresh_cookie(response: Response) -> None:
    is_https = settings.frontend_url.startswith('https://')

    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,  # A browser identifies a cookie by name + path ('/' by default) and also, domain.
        secure=is_https,
        samesite='none' if is_https else 'lax'
    )
