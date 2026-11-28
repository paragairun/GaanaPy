import asyncio
import logging
from urllib.parse import urlsplit

import aiohttp
from api.songs.songs import Songs
from api.albums.albums import Albums
from api.artists.artists import Artists
from api.trending.trending import Trending
from api.newreleases.newreleases import NewReleases
from api.charts.charts import Charts
from api.playlists.playlists import Playlists
from api import endpoints
from api.functions import Functions
from api.errors import Errors
from api.discovery.discovery import Discovery

logger = logging.getLogger(__name__)


class GaanaPy(Songs, Albums, Artists, Trending, NewReleases, Charts, Playlists, Discovery):
    def __init__(self):
        # Gaana's public web API rejects bare server-to-server requests with
        # HTTP 403. Send the same basic navigation headers as a normal web
        # client; this does not bypass authentication or access controls.
        self.aiohttp = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                ),
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
                "Origin": "https://gaana.com",
                "Referer": "https://gaana.com/",
            },
        )
        self.api_endpoints = endpoints
        self.functions = Functions()
        self.errors = Errors()

    async def _safe_request(self, method: str, url: str, **kwargs) -> dict:
        # Log only the host and path: query parameters can contain search terms
        # or Gaana identifiers and are intentionally excluded.
        parsed_url = urlsplit(url)
        endpoint = f"{parsed_url.netloc}{parsed_url.path}"
        try:
            if method == "GET":
                response = await self.aiohttp.get(url, **kwargs)
            else:
                response = await self.aiohttp.post(url, **kwargs)

            if response.status != 200:
                logger.warning(
                    "Gaana upstream returned non-200 response: method=%s endpoint=%s status=%s content_type=%s",
                    method,
                    endpoint,
                    response.status,
                    response.headers.get("Content-Type", "unknown"),
                )
                return await self.errors.no_results()

            try:
                result = await response.json()
            except (ValueError, aiohttp.ContentTypeError):
                logger.exception(
                    "Gaana upstream returned an unreadable JSON response: method=%s endpoint=%s status=%s content_type=%s",
                    method,
                    endpoint,
                    response.status,
                    response.headers.get("Content-Type", "unknown"),
                )
                return await self.errors.no_results()

            if not isinstance(result, dict):
                logger.warning(
                    "Gaana upstream returned unexpected JSON type: method=%s endpoint=%s response_type=%s",
                    method,
                    endpoint,
                    type(result).__name__,
                )
                return await self.errors.no_results()
            return result
        except asyncio.TimeoutError:
            logger.exception(
                "Gaana upstream request timed out: method=%s endpoint=%s",
                method,
                endpoint,
            )
            return await self.errors.no_results()
        except aiohttp.ClientError:
            logger.exception(
                "Gaana upstream network/client error: method=%s endpoint=%s",
                method,
                endpoint,
            )
            return await self.errors.no_results()
        except (ValueError, TypeError):
            logger.exception(
                "Gaana upstream request/response parsing error: method=%s endpoint=%s",
                method,
                endpoint,
            )
            return await self.errors.no_results()
