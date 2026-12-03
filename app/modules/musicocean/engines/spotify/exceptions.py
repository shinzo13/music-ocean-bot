from app.modules.musicocean.exceptions import ProviderException, ProviderDataException, ProviderAuthException, \
    ProviderAPIException


class SpotifyException(ProviderException):
    pass

class SpotifyAPIException(ProviderAPIException):
    pass

class SpotifyRateLimitException(SpotifyAPIException):
    """Spotify wants us gone for retry_after seconds, which can be hours."""

    def __init__(self, retry_after: int):
        super().__init__(f"Spotify rate limit, retry after {retry_after}s")
        self.retry_after = retry_after

class SpotifyAuthException(ProviderAuthException):
    pass

class SpotifyDataException(ProviderDataException):
    pass