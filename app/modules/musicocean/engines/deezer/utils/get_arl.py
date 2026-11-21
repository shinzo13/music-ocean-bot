import hashlib

from aiohttp import ClientSession

from app.modules.musicocean.engines.deezer.constants import USERAGENT

# deezer's own oauth app for hisense tvs: unlike the web login it takes the
# password without a captcha, and its token can be traded for an arl
OAUTH_APP_ID = "447462"
OAUTH_SALT = "a83bf7f38ad2f137e444727cfc3775cf"
OAUTH_SID_URL = "https://connect.deezer.com/oauth/auth.php"
OAUTH_LOGIN_URL = "https://connect.deezer.com/oauth/user_auth.php"
GET_ARL_URL = "https://www.deezer.com/ajax/gw-light.php"


def _md5(value: str) -> str:
    return hashlib.md5(value.encode()).hexdigest()


async def get_arl(email: str, password: str) -> str:
    password = _md5(password)
    async with ClientSession(headers={"User-Agent": USERAGENT}, raise_for_status=True) as session:
        # only for the session cookie the login checks
        async with session.get(OAUTH_SID_URL):
            pass
        async with session.get(OAUTH_LOGIN_URL, params={
            "app_id": OAUTH_APP_ID,
            "login": email,
            "password": password,
            "hash": _md5(OAUTH_APP_ID + email + password + OAUTH_SALT),
        }) as resp:
            access_token = (await resp.json(content_type=None)).get("access_token")
        if not access_token:
            raise ValueError("deezer did not accept the login and password")

        async with session.post(
                GET_ARL_URL,
                params={"method": "user.getArl", "input": "3", "api_version": "1.0", "api_token": ""},
                json={},
                headers={"Authorization": f"Bearer {access_token}"}
        ) as resp:
            results = (await resp.json(content_type=None)).get("results")
    arl = results.get("arl") if isinstance(results, dict) else results
    if not arl:
        raise ValueError("deezer gave a token but no arl for it")
    return arl
