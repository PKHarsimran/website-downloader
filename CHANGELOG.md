# Changelog

## Unreleased

### Fixed

- Preserve section fragments such as `#steps` when rewriting page and asset links for offline use. Crawl URLs remain deduplicated without fragments, so links to multiple sections still fetch their page only once.

### Added

- `--static-html` saves static snapshots without page scripts, inline event handlers, or script preloads. Navigation lists are expanded and deferred stylesheets are applied so documentation mirrors remain browsable from disk or a local server. It can be combined with `--render-js` to render content before freezing it. Addresses the offline navigation problems reported for the NestJS documentation in [#64](https://github.com/PKHarsimran/website-downloader/issues/64).
- Update caches record the snapshot mode and refetch HTML when that mode changes, while retaining conditional requests for unchanged pages in the same mode.

### Documentation

- Added the approved 32-second walkthrough to the README's How It Works section, with a 720p video, a wiki chapter guide, and an expandable detailed flowchart.
- Added an animated coffee donation button and a small mirroring animation to the README, with local GIF assets and accessible labels.

## v2.7.0 - 2026-10-25

### Added

- `--manifest FILE` writes a versioned JSON crawl report containing pages, assets, actual HTTP status codes (or `null` when unknown), titles, heading levels and text, direct page-to-asset references, errors, timestamps, and crawl statistics. Reports include cached and skipped resources, support parallel crawling, and are written atomically. ([#60](https://github.com/PKHarsimran/website-downloader/issues/60))
- Gracefully interrupted crawls write a partial manifest marked `completed: false`; automatic resume is not yet supported.
- `--exclude` / `--exclude-file` skip pages whose URL matches a glob pattern (e.g. `*/forum/*`), so unwanted sections of a site (forums, drafts, etc.) are no longer crawled. ([#55](https://github.com/PKHarsimran/website-downloader/issues/55))
- `--url` can now be repeated, and `--url-file` seeds additional starting URLs from a text file, so one crawl can mirror several sections of a site instead of only a single starting page. ([#56](https://github.com/PKHarsimran/website-downloader/issues/56))
- `--max-depth` limits how many link-hops are followed from each starting URL, keeping crawls focused instead of relying solely on `--max-pages`. ([#56](https://github.com/PKHarsimran/website-downloader/issues/56))

### Fixed

- JavaScript-rendered pages now retain the navigation response status rather than always reporting HTTP 200; rendered HTTP errors are counted as failures.
- Assets skipped by a configured size limit are distinguished from download failures and no longer inflate the error count.
- Unexpected asset-processing exceptions are logged and counted without terminating the download worker.
- Page cache and export records use the actual saved path when a filesystem fallback is needed.
- Source distributions include the manifest documentation, CLI wrapper, changelog, and test fixtures.
- Links to excluded pages are now saved pointing at the live URL instead of a local path that was never downloaded, which previously left a broken link in the offline mirror. ([#55](https://github.com/PKHarsimran/website-downloader/issues/55))

### Documentation

- Documented the manifest schema, cache behavior, and limits in `docs/manifest.md`.
- Moved the donation link below Quick Start and added a light/dark star-history chart, preserving the README's existing structure.

## v2.6.1 - 2026-07-08

### Fixed

- Images and media referenced from extensionless URLs (e.g. OpenProject attachment `.../attachments/228/content` endpoints) are now downloaded as binary assets, and matching `srcset` candidates are rewritten to the local copy. Previously such references were skipped during discovery while still being rewritten to a local path, leaving a broken link — and older versions mis-classified them as HTML pages and corrupted the file during text decoding. ([#49](https://github.com/PKHarsimran/website-downloader/issues/49))

## v2.6.0 - 2026-07-06

### Added

- `--page-threads` fetches HTML pages concurrently (default 1 keeps the previous polite sequential behavior). Roughly 3-4x faster on multi-page sites with 4 workers. `--render-js` always uses a single page worker because Playwright's sync API is single-threaded.

### Fixed

- `--update` re-crawls no longer discover links from saved pages (whose links are already rewritten to local paths, producing bogus 404 URLs); known pages and assets are re-seeded from the update cache instead.
- A `304 Not Modified` response with a missing local copy now triggers a clean refetch instead of writing a zero-byte asset or skipping the page.
- Assets already present on disk are reported as cached instead of counted as errors when re-running into the same folder.
- CSS `@import url(...)` rules are mapped once; previously the rewritten local path was re-mapped and a garbage download URL was enqueued.
- The Rich progress dashboard's cached counter now tracks cached pages and assets correctly.

### Changed

- New optional `.[fast]` extra installs lxml for faster HTML parsing; it is auto-detected and used when available.
- Pages are parsed from raw bytes so BeautifulSoup honors `<meta charset>` declarations and BOMs when servers omit a charset header.
- `CrawlStats` gained an `errors` counter, and the end-of-crawl summary now reports pages, assets, cache hits, and errors.
- A page that fails mid-processing is now logged and counted as an error instead of aborting the whole crawl.
- Removed redundant URL re-parsing in the link discovery hot path and no longer pre-creates directories for queued assets (avoids empty folders for failed downloads).

## v2.5.0 - 2026-06-28

This release turns Website Downloader CLI into a more complete modern-site mirroring tool while keeping the default install lightweight and developer-friendly.

### Added

- Installable package layout with the `website-downloader` console command.
- Backward-compatible `website-downloader.py` wrapper.
- Optional Playwright rendering with `--render-js` and the `--headless` alias.
- Repeatable custom request headers with `--header "Name: Value"`.
- Incremental update mode with `--update`, using `ETag` and `Last-Modified` cache metadata.
- Sitemap-aware crawl seeding with `--sitemap`.
- Optional Rich terminal progress dashboard with `--progress` and the `.[ux]` extra.
- Portable archive export with `--zip-output`.
- Lightweight WARC response export with `--warc-output`.
- Local pytest coverage for URL normalization, path mapping, rewriting, CLI validation, sitemap crawling, update cache behavior, zip export, and WARC export.

### Changed

- Reworked the project into focused modules for CLI, crawling, HTTP, path mapping, rewriting, rendering, cache, sitemap, progress, and exports.
- Updated CI to run local tests and linting instead of relying on a live-site smoke test.
- Refreshed the README with clearer setup instructions, feature tables, workflow diagrams, and examples.
- Removed the unused `wget` dependency.

### Notes

- WARC export currently writes simple WARC 1.1 response records from saved resources. Future releases can improve replay compatibility and metadata depth.
- JavaScript rendering remains optional because Playwright is heavier than the default `requests` and BeautifulSoup path.

