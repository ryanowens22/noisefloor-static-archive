#!/usr/bin/env python3
"""Create a conservative static mirror of noisefloorpost.com.

This script:
- Crawls same-site HTML pages
- Downloads required page assets
- Allows Squarespace CDN assets
- Rewrites downloaded URLs to local paths
- Avoids forms, login endpoints, and administrative URLs

The live site remains untouched.
"""

from __future__ import annotations

import hashlib
import mimetypes
import re
import sys
import time
from collections import deque
from pathlib import Path
from urllib.robotparser import RobotFileParser
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

START_URL = "https://www.noisefloorpost.com/"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "site"
USER_AGENT = "NoiseFloorStaticArchive/1.0 (+site owner migration)"
ALLOWED_SITE_HOSTS = {"noisefloorpost.com", "www.noisefloorpost.com"}
ALLOWED_ASSET_HOST_SUFFIXES = (
    "squarespace-cdn.com",
    "static1.squarespace.com",
    "assets.squarespace.com",
    "definitions.sqspcdn.com",
)
SKIP_PATH_PARTS = (
    "/config",
    "/account",
    "/login",
    "/commerce",
    "/api/",
)
ASSET_ATTRS = {
    "img": ("src", "srcset", "data-src", "data-image"),
    "link": ("href",),
    "source": ("src", "srcset"),
    "video": ("src", "poster"),
    "audio": ("src",),
}
TRACKING_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "fbclid", "gclid",
}
RUNTIME_STYLESHEETS = (
    "https://assets.squarespace.com/universal/styles-compressed/35ebb88013744865-min.en-US.css",
    "https://assets.squarespace.com/universal/styles-compressed/8308d1793f387442-min.en-US.css",
)
STATIC_PRESENTATION_OVERRIDES = """
/* Replaces the small visual adjustments normally made by Squarespace JavaScript. */
body, .sqs-block-content, .header, .header-title, .header-nav {
  font-family: Futura, "Trebuchet MS", Arial, sans-serif;
}
#block-67f7fc6a209c1947d382a681 p {
  font-size: 39.6px;
  line-height: 39.6px;
}
#block-67f7fc6a209c1947d382a682 p {
  font-size: 27.3px;
  line-height: 27.3px;
}
#block-67f7fc6a209c1947d382a681 .sqsrte-scaled-text,
#block-67f7fc6a209c1947d382a682 .sqsrte-scaled-text {
  position: static !important;
  left: auto !important;
  display: block !important;
}
#block-67f7fc6a209c1947d382a681 .sqsrte-scaled-text-container,
#block-67f7fc6a209c1947d382a682 .sqsrte-scaled-text-container {
  height: auto !important;
}
@media screen and (max-width: 767px) {
  #page .content-wrapper .content {
    width: 100% !important;
    max-width: 100%;
  }
  #page .content-wrapper {
    padding-left: 24px;
    padding-right: 24px;
  }
  #block-67f7fc6a209c1947d382a681 p {
    font-size: clamp(28px, 8vw, 39.6px);
    line-height: 1.1;
  }
  #block-67f7fc6a209c1947d382a682 p {
    font-size: clamp(20px, 5.6vw, 27.3px);
    line-height: 1.2;
  }
}
"""

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT})


def robots_allow_crawl(url: str) -> bool:
    """Return whether the site's public robots policy permits this crawl."""
    robots_url = urljoin(url, "/robots.txt")
    try:
        response = session.get(robots_url, timeout=30)
    except requests.RequestException as exc:
        print(f"[robots warning] Could not read {robots_url}: {exc}", file=sys.stderr)
        return False

    # A missing robots.txt permits crawling. Any other unsuccessful response is
    # treated conservatively as a refusal to crawl.
    if response.status_code == 404:
        return True
    if not response.ok:
        print(
            f"[robots warning] {robots_url} returned {response.status_code}; stopping.",
            file=sys.stderr,
        )
        return False

    parser = RobotFileParser()
    parser.set_url(robots_url)
    parser.parse(response.text.splitlines())
    return parser.can_fetch(USER_AGENT.split("/", 1)[0], url)


def normalize_url(url: str) -> str:
    parsed = urlparse(url)
    query = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True)
             if k.lower() not in TRACKING_PARAMS]
    return urlunparse((
        parsed.scheme or "https",
        parsed.netloc.lower(),
        re.sub(r"/{2,}", "/", parsed.path or "/"),
        "",
        urlencode(query),
        "",
    ))


def is_site_page(url: str) -> bool:
    parsed = urlparse(url)
    return (
        parsed.scheme in {"http", "https"}
        and parsed.hostname in ALLOWED_SITE_HOSTS
        and not any(part in parsed.path.lower() for part in SKIP_PATH_PARTS)
    )


def is_allowed_asset(url: str) -> bool:
    parsed = urlparse(url)
    host = parsed.hostname or ""
    return (
        host in ALLOWED_SITE_HOSTS
        or any(host == suffix or host.endswith("." + suffix)
               for suffix in ALLOWED_ASSET_HOST_SUFFIXES)
    )


def page_output_path(url: str) -> Path:
    parsed = urlparse(url)
    path = parsed.path.strip("/")
    if not path:
        return OUTPUT_DIR / "index.html"
    suffix = Path(path).suffix.lower()
    if suffix in {".html", ".htm"}:
        return OUTPUT_DIR / path
    return OUTPUT_DIR / path / "index.html"


def safe_asset_path(url: str, content_type: str | None = None) -> Path:
    parsed = urlparse(url)
    raw_path = parsed.path
    filename = Path(raw_path).name or "asset"
    filename = re.sub(r"[^A-Za-z0-9._-]+", "-", filename).strip("-") or "asset"

    if "." not in filename and content_type:
        ext = mimetypes.guess_extension(content_type.split(";")[0].strip()) or ""
        filename += ext

    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:12]
    host = re.sub(r"[^A-Za-z0-9.-]+", "-", parsed.hostname or "unknown")
    return OUTPUT_DIR / "assets" / host / f"{digest}-{filename}"


def relative_url(from_file: Path, to_file: Path) -> str:
    import os
    return Path(os.path.relpath(to_file, from_file.parent)).as_posix()


def write_redirect_stubs(redirects: dict[Path, Path]) -> None:
    """Preserve public paths that the live site redirects to another page."""
    for source, destination in redirects.items():
        if source == destination:
            continue
        source.parent.mkdir(parents=True, exist_ok=True)
        href = relative_url(source, destination)
        source.write_text(
            "<!doctype html>\n"
            "<html lang=\"en\"><head>\n"
            "<meta charset=\"utf-8\">\n"
            f"<meta http-equiv=\"refresh\" content=\"0; url={href}\">\n"
            f"<link rel=\"canonical\" href=\"{href}\">\n"
            "<title>Redirecting</title>\n"
            "</head><body>\n"
            f"<p>Redirecting to <a href=\"{href}\">the requested page</a>.</p>\n"
            "</body></html>\n",
            encoding="utf-8",
        )


def fetch(url: str) -> requests.Response:
    response = session.get(url, timeout=30, allow_redirects=True)
    response.raise_for_status()
    return response


def is_downloadable_link(tag) -> bool:
    """Keep resources needed by the page, not navigation/metadata documents."""
    rel = {value.lower() for value in tag.get("rel", [])}
    return bool(rel & {"stylesheet", "icon", "apple-touch-icon", "mask-icon", "manifest", "image_src"})


def rewrite_css(css: str, css_url: str, css_file: Path, cache: dict[str, Path]) -> str:
    """Localize URL references used by downloaded stylesheets."""
    def replace_url(match: re.Match[str]) -> str:
        raw = match.group(1).strip().strip('"\'')
        if not raw or raw.startswith(("data:", "#")):
            return match.group(0)
        local = download_asset(urljoin(css_url, raw), css_file, cache)
        return f'url("{local}")'

    return re.sub(r"url\\(\\s*([^)]*?)\\s*\\)", replace_url, css, flags=re.IGNORECASE)


def download_asset(url: str, from_file: Path, cache: dict[str, Path]) -> str:
    url = normalize_url(url)
    if url in cache:
        return relative_url(from_file, cache[url])

    if not is_allowed_asset(url):
        return url

    try:
        response = fetch(url)
    except requests.RequestException as exc:
        print(f"[asset warning] {url}: {exc}", file=sys.stderr)
        return url

    path = safe_asset_path(url, response.headers.get("content-type"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(response.content)
    cache[url] = path

    content_type = response.headers.get("content-type", "").lower()
    if "text/css" in content_type or path.suffix.lower() == ".css":
        css = response.text
        path.write_text(rewrite_css(css, url, path, cache), encoding="utf-8")

    print(f"[asset] {url} -> {path.relative_to(OUTPUT_DIR)}")
    return relative_url(from_file, path)


def rewrite_srcset(value: str, base_url: str, output_file: Path,
                   asset_cache: dict[str, Path]) -> str:
    rewritten = []
    for candidate in value.split(","):
        bits = candidate.strip().split()
        if not bits:
            continue
        absolute = urljoin(base_url, bits[0])
        bits[0] = download_asset(absolute, output_file, asset_cache)
        rewritten.append(" ".join(bits))
    return ", ".join(rewritten)


def rewrite_page(html: str, page_url: str, output_file: Path,
                 queue: deque[str], queued: set[str],
                 asset_cache: dict[str, Path]) -> str:
    soup = BeautifulSoup(html, "html.parser")

    # Squarespace's application runtime is not portable: it injects remote
    # chunks and creates console errors in an archive. The static HTML and
    # downloaded CSS preserve the public presentation without that runtime.
    for script in soup.find_all("script"):
        script.decompose()

    for link in soup.find_all("link"):
        rel = {value.lower() for value in link.get("rel", [])}
        if rel & {"preconnect", "dns-prefetch", "preload", "modulepreload"}:
            link.decompose()

    for tag_name, attrs in ASSET_ATTRS.items():
        for tag in soup.find_all(tag_name):
            if tag_name == "link" and not is_downloadable_link(tag):
                continue
            for attr in attrs:
                value = tag.get(attr)
                if not value or value.startswith(("data:", "blob:", "javascript:")):
                    continue
                if attr == "srcset":
                    tag[attr] = rewrite_srcset(value, page_url, output_file, asset_cache)
                else:
                    absolute = urljoin(page_url, value)
                    tag[attr] = download_asset(absolute, output_file, asset_cache)

    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue

        absolute = normalize_url(urljoin(page_url, href))
        if is_site_page(absolute):
            target = page_output_path(absolute)
            fragment = urlparse(urljoin(page_url, href)).fragment
            tag["href"] = relative_url(output_file, target) + (
                f"#{fragment}" if fragment else ""
            )
            if absolute not in queued:
                queue.append(absolute)
                queued.add(absolute)

    for form in soup.find_all("form"):
        form["data-archived-form"] = "true"
        form["onsubmit"] = "return false;"

    # These visual base styles are injected by Squarespace's runtime on the
    # live site. Include local copies so the archive retains its presentation
    # without loading that runtime.
    if soup.head:
        for stylesheet_url in RUNTIME_STYLESHEETS:
            stylesheet = soup.new_tag("link")
            stylesheet["rel"] = "stylesheet"
            stylesheet["href"] = download_asset(stylesheet_url, output_file, asset_cache)
            soup.head.append(stylesheet)

        overrides = soup.new_tag("style", id="archive-static-overrides")
        overrides.string = STATIC_PRESENTATION_OVERRIDES
        soup.head.append(overrides)

    canonical = soup.find("link", rel=lambda values: values and "canonical" in values)
    if canonical:
        canonical["href"] = page_url

    marker = soup.new_tag("meta")
    marker["name"] = "generator"
    marker["content"] = "Noise Floor static archive"
    if soup.head:
        soup.head.append(marker)

    return str(soup)


def main() -> int:
    if not robots_allow_crawl(START_URL):
        print("The site's robots.txt does not permit this archive crawl.", file=sys.stderr)
        return 2

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    queue: deque[str] = deque([normalize_url(START_URL)])
    queued = {normalize_url(START_URL)}
    visited: set[str] = set()
    asset_cache: dict[str, Path] = {}
    redirects: dict[Path, Path] = {}

    while queue:
        url = queue.popleft()
        if url in visited:
            continue
        visited.add(url)

        try:
            response = fetch(url)
        except requests.RequestException as exc:
            print(f"[page error] {url}: {exc}", file=sys.stderr)
            continue

        content_type = response.headers.get("content-type", "")
        if "text/html" not in content_type:
            print(f"[skip non-html] {url} ({content_type})")
            continue

        final_url = normalize_url(response.url)
        requested_output = page_output_path(url)
        output_file = page_output_path(final_url)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        if requested_output != output_file:
            redirects[requested_output] = output_file

        rewritten = rewrite_page(
            response.text,
            final_url,
            output_file,
            queue,
            queued,
            asset_cache,
        )
        output_file.write_text(rewritten, encoding="utf-8")
        print(f"[page] {final_url} -> {output_file.relative_to(OUTPUT_DIR)}")
        time.sleep(0.25)

    write_redirect_stubs(redirects)
    (OUTPUT_DIR / ".nojekyll").touch()
    (OUTPUT_DIR / "CNAME").write_text("www.noisefloorpost.com\n", encoding="utf-8")
    print(f"\nMirrored {len(visited)} page URL(s) and {len(asset_cache)} asset(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
