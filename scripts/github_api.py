"""Minimal GitHub client: REST + GraphQL with pagination, retries, timeouts
and rate-limit handling. Read-only."""
from __future__ import annotations

import logging
import os
import re
import time

import requests

API = "https://api.github.com"
log = logging.getLogger("gh")


class GitHubError(RuntimeError):
    pass


class GitHub:
    def __init__(self, token: str | None = None, timeout: int = 25, retries: int = 4):
        self.s = requests.Session()
        self.s.headers.update({
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "profile-mission-control",
        })
        token = token or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if token:
            self.s.headers["Authorization"] = f"Bearer {token}"
        self.authed = bool(token)
        self.timeout, self.retries = timeout, retries
        self.offline = False  # set by build.py --offline (no network, for local previews)

    # -- core ---------------------------------------------------------------
    def _request(self, method: str, url: str, **kw) -> requests.Response:
        url = url if url.startswith("http") else API + url
        if self.offline:
            raise GitHubError(f"offline mode: skipped {url}")
        for attempt in range(1, self.retries + 1):
            try:
                r = self.s.request(method, url, timeout=self.timeout, **kw)
            except requests.RequestException as e:
                wait = 2 ** attempt
                log.warning("network error %s (%s); retry in %ss", url, e, wait)
                time.sleep(wait)
                continue
            if r.status_code in (403, 429) and (
                r.headers.get("X-RateLimit-Remaining") == "0" or "rate limit" in r.text.lower()
            ):
                reset = int(r.headers.get("X-RateLimit-Reset", time.time() + 60))
                retry_after = int(r.headers.get("Retry-After", 0))
                wait = max(retry_after, min(reset - int(time.time()) + 2, 300), 5)
                log.warning("rate limited on %s; sleeping %ss", url, wait)
                time.sleep(wait)
                continue
            if r.status_code >= 500 or r.status_code == 202:  # 202: stats being computed
                wait = 2 ** attempt
                log.warning("HTTP %s on %s; retry in %ss", r.status_code, url, wait)
                time.sleep(wait)
                continue
            return r
        raise GitHubError(f"giving up on {url} after {self.retries} attempts")

    def get(self, path: str, **params):
        r = self._request("GET", path, params=params or None)
        if r.status_code == 404:
            return None
        if r.status_code == 409:  # empty repository
            return []
        if not r.ok:
            raise GitHubError(f"GET {path}: HTTP {r.status_code} {r.text[:200]}")
        return r.json()

    def paginate(self, path: str, **params) -> list:
        params.setdefault("per_page", 100)
        out, url = [], path
        while url:
            r = self._request("GET", url, params=params)
            if not r.ok:
                raise GitHubError(f"GET {url}: HTTP {r.status_code} {r.text[:200]}")
            out.extend(r.json())
            url, params = r.links.get("next", {}).get("url"), None
        return out

    def count(self, path: str, **params) -> int | None:
        """Count list items cheaply using per_page=1 and the Link 'last' page."""
        params["per_page"] = 1
        try:
            r = self._request("GET", path, params=params)
        except GitHubError as e:
            log.warning("count %s failed: %s", path, e)
            return None
        if r.status_code == 409:
            return 0
        if not r.ok:
            log.warning("count %s failed: HTTP %s", path, r.status_code)
            return None
        last = r.links.get("last", {}).get("url")
        if last:
            m = re.search(r"[?&]page=(\d+)", last)
            return int(m.group(1)) if m else None
        return len(r.json())

    def search_total(self, kind: str, q: str) -> int | None:
        try:
            r = self._request("GET", f"/search/{kind}", params={"q": q, "per_page": 1})
        except GitHubError as e:
            log.warning("search %s '%s' failed: %s", kind, q, e)
            return None
        if not r.ok:
            log.warning("search %s '%s' failed: HTTP %s", kind, q, r.status_code)
            return None
        data = r.json()
        if data.get("incomplete_results"):
            log.warning("search %s '%s' returned incomplete results", kind, q)
        return data.get("total_count")

    def graphql(self, query: str, **variables) -> dict:
        if not self.authed:
            raise GitHubError("GraphQL needs a token (GH_TOKEN or GITHUB_TOKEN)")
        r = self._request("POST", "/graphql", json={"query": query, "variables": variables})
        if not r.ok:
            raise GitHubError(f"GraphQL HTTP {r.status_code}: {r.text[:200]}")
        body = r.json()
        if body.get("errors"):
            raise GitHubError(f"GraphQL errors: {body['errors']}")
        return body["data"]
