from __future__ import annotations

import curl_cffi
from scrapy.core.downloader.handlers.base import BaseDownloadHandler
from scrapy.utils.reactor import is_asyncio_reactor_installed
from scrapy_curl_cffi.adapters import to_curl_cffi_request_kwargs, to_scrapy_response

from .config import IMPERSONATE_TARGET


class CurlCffiHandler(BaseDownloadHandler):
    def __init__(self, crawler):
        super().__init__(crawler)
        if not is_asyncio_reactor_installed():
            raise ValueError(
                "CurlCffiHandler requires the asyncio Twisted reactor. "
                "Set TWISTED_REACTOR = 'twisted.internet.asyncioreactor.AsyncioSelectorReactor'."
            )

    async def download_request(self, request):
        kwargs = to_curl_cffi_request_kwargs(request)
        kwargs.setdefault("impersonate", IMPERSONATE_TARGET)
        async with curl_cffi.AsyncSession(max_clients=1, verify=True, trust_env=False) as session:
            response = await session.request(**kwargs)
        return to_scrapy_response(response, request)