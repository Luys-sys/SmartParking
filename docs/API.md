# Occupancy API

The public occupancy routes are read-only and return `Cache-Control: no-store`. Both accept an optional positive integer `lotId`.

| Route | Successful response |
| --- | --- |
| `GET /api/occupancy` | Array of typed physical observations with matching lot and slot IDs in SQL Server. |
| `GET /api/occupancy/geojson` | RFC 7946 FeatureCollection of matching slots with geographic points, served as `application/geo+json`. Positions use longitude then latitude. |

A valid request with no matching inventory returns an empty array or FeatureCollection. An invalid lot ID returns HTTP 400. An unreadable, malformed or incompatible snapshot, or an unavailable inventory database, returns 503. The controller validates the snapshot before use, rejects unknown fields and filters out unregistered slot/lot combinations.

An initialized publisher that encounters an unsafe frame reports unknown with a processing status such as `privacy_error`. A failed privacy model startup can also produce unknown without `observedAt` or `expiresAt`.

The API recalculates freshness on every read. Expired observations become `unknown` with null confidence. If the publication itself passes `Occupancy__MaxAgeSeconds` (default 45 seconds), the API also sets the connection to `unknown`. It keeps the original timestamps so the caller can show when the feed stopped. Client applications should handle 503 as an unavailable feed.

The edge exports the same v1 [observation fields](../edge/occupancy.schema.json) as a raw JSON array to its output directory. [Semantic model](SEMANTIC_MODEL.md).

Existing application routes are listed in the [repository audit](REPOSITORY_AUDIT.md). The occupancy API reads inventory and never changes a reservation or SQL slot status.
