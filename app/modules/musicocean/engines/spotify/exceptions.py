from app.modules.musicocean.exceptions import ProviderException, ProviderDataException, ProviderAuthException, \
    ProviderAPIException, ProviderRateLimitException


class SpotifyException(ProviderException):
    pass

class SpotifyAPIException(ProviderAPIException):
    pass

class SpotifyRateLimitException(SpotifyAPIException, ProviderRateLimitException):
    def __init__(self, retry_after: int):
        ProviderRateLimitException.__init__(
            self, f"Spotify rate limit, retry after {retry_after}s", retry_after
        )

class SpotifyAuthException(ProviderAuthException):
    pass

class SpotifyDataException(ProviderDataException):
    pass