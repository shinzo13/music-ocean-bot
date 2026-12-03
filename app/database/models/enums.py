from enum import Enum


class ServedFrom(str, Enum):
    FRESH = "FRESH"
    CACHE = "CACHE"


class MatchMethod(str, Enum):
    # the catalog row was built from this provider's own data
    DIRECT = "DIRECT"
    ISRC = "ISRC"
    UPC = "UPC"
    # spotify resolved to deezer/youtube at download time
    SOURCE = "SOURCE"
    NAME = "NAME"


class ArtistRole(str, Enum):
    MAIN = "MAIN"
    FEAT = "FEAT"


class AlbumKind(str, Enum):
    ALBUM = "ALBUM"
    EP = "EP"
    SINGLE = "SINGLE"
    COMPILATION = "COMPILATION"
