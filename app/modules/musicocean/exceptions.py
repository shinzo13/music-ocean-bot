class MusicOceanException(Exception):
    def __init__(self, message: str = "", *args):
        self.message = message
        super().__init__(message, *args)

class ProviderException(MusicOceanException):
    pass

class EngineUnavailableException(ProviderException):
    pass

class ProviderAuthException(ProviderException):
    pass

class ProviderAPIException(ProviderException):
    pass

class ProviderRestrictionException(ProviderException):
    pass

class ProviderDataException(ProviderException):
    pass

class ProviderRateLimitException(ProviderException):
    """The provider wants us gone for retry_after seconds, which can be hours."""

    def __init__(self, message: str = "", retry_after: int = 60):
        super().__init__(message)
        self.retry_after = retry_after
