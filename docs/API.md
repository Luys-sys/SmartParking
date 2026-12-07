# Occupancy API

The public occupancy routes are read-only and return `Cache-Control: no-store`. Both accept an optional positive integer `lotId`.

| Route | Successful response |
| --- | --- |
| `GET /api/occupancy` | Array of typed physical observations with matching lot and slot IDs in SQL Server. |
| `GET /api/occupancy/geojson` | RFC 7946 FeatureCollection of matching slots with geographic points, served as `application/geo+json`. Positions use longitude then latitude. |

A valid request with no matching inventory returns an empty array or FeatureCollection. An invalid lot ID returns HTTP 400. An unreadable, malformed or incompatible snapshot, or an unavailable inventory database, returns 503. The controller validates the snapshot before use, rejects unknown fields and filters out unregistered slot/lot combinations.

An initialized publisher that encounters an unsafe frame reports unknown with a processing status such as `privacy_error`. A failed privacy model startup can also produce unknown without `observedAt` or `expiresAt`.

The API recalculates freshness on every read. Expired observations become `unknown` with null confidence. If the publication itself passes `Occupancy__MaxAgeSeconds` (default 45 seconds), the API also sets the connection to `unknown`. It keeps the original timestamps so the caller can show when the feed stopped. Client applications should handle 503 as an unavailable feed.

The edge exports the same v1 [observation fields](../edge/occupancy.schema.json) as a raw JSON array to its output directory. `frameId` identifies a processed sample. Pair it with `publishedAt` to match a scheduled publication in the optional local viewer. GeoJSON follows a [separate strict schema](../edge/occupancy.geojson.schema.json) and labels point provenance with `coordinateKind`. [Semantic model](SEMANTIC_MODEL.md)

Existing application routes are listed in the [repository audit](REPOSITORY_AUDIT.md). The occupancy API reads inventory and never changes a reservation or SQL slot status.

## Local demonstration preview

`GET /api/local-preview/{lotId}/{frameId}` is available on the dedicated loopback listener only when the Windows launcher enables `-WebPreview`. It requires the exact local browser origin `http://localhost:5173`, the `X-Parking-Preview: 1` header and a Provider bearer token whose account owns the lot. The public API listener responds with 404 for this route.

The response is marked no-store. It carries one reduced-detail PNG, frame ID, capture and publication timestamps, expiry, mask and vehicle counts, and the matching SQL space names, IDs and physical states. It contains no source URL, customer information or booking fields. A frame ID mismatch returns 409. A stale, disconnected or otherwise unavailable image returns 503. Preview and map compare the same frame ID, timestamps and slot states. [Local launch](WINDOWS_DEMO.md) · [Privacy controls](PRIVACY.md)

## Accounts, inventory and reservations

The application issues signed bearer tokens on login. Send `Authorization: Bearer <accessToken>` for inventory and account operations. Login and registration are public and rate-limited. The application starts with an operator-supplied fresh Base64 signing key of at least 32 decoded bytes. The default lifetime is 120 minutes. See [installation](INSTALLATION.md).

| Route | Required identity and behavior |
| --- | --- |
| `POST /api/auth/register` | Public. Accepts an email, full name, password, optional phone and the driver or provider role. Registration does not create admin accounts. |
| `POST /api/auth/login` | Public. Valid credentials return `accessToken`, `expiresAt` and the existing user projection. Credential failures use a generic response. Tokens and credential responses are marked no-store. |
| `GET /api/parkinglots` | Any authenticated account. Lists inventory used by the application. |
| `GET /api/parkinglots/provider/{providerId}` | Provider with the same ID as the bearer. |
| `POST /api/parkinglots` | Provider. The server derives ownership from the bearer and creates slots with the lot. |
| `PUT /api/parkinglots/{id}` | Owning provider only. Changing `totalSpaces` adjusts the actual slot count. History on a slot that would be removed yields 409. |
| `DELETE /api/parkinglots/{id}` | Owning provider only. Deletion of a lot with reservation or session history yields 409. |
| `GET /api/parkinglots/{lotId}/slots` | Signed-in Driver or Provider. Returns inventory IDs, exact space names, floor, type and whether the space accepts bookings. |
| `POST /api/parkinglots/{lotId}/slots`, `PUT /api/parkinglots/{lotId}/slots/{slotId}` | Owning Provider. Add or edit `slotNumber`, `floorLevel`, `slotType` and `bookable`. Adding updates the lot count. Renaming preserves the ID. Duplicate names and disabling a space with an active or future booking yield 409. |
| `GET /api/vehicles/user/{userId}`, `POST /api/vehicles` | Driver or provider working with their own vehicle assignments. An existing plate cannot be newly claimed by a different account through this API. |
| `GET /api/reservations/user/{userId}`, `POST /api/reservations` | Driver or provider acting on their own account. Creating a reservation requires ownership of its vehicle assignment. Slot allocation is serialized with lot mutations. |
| `GET /api/reservations/map/{lotId}?startTime=…&endTime=…` | Driver or Provider. Send ISO 8601 timestamps with an offset. Intervals that overlap `[startTime, endTime)` count, excluding cancelled bookings. The window can be at most 31 days. Results contain only `slotId` and `reservedByYou` for reserved slots, once per slot. There is no booking time, account, vehicle or reservation detail. The response is marked no-store. |
| `GET /api/test/users-count` | Admin only. |

An absent or invalid protected-route token yields 401. An unsuitable role or mismatched account ID yields 403. A provider's request to mutate an unavailable or another provider's lot returns 404. The reservation endpoint also returns 404 for an unavailable vehicle assignment, including another account's assignment. Invalid inputs are 400; a credential request body above 8 KiB is 413. The credential endpoints share a fixed window of 30 requests per minute per direct peer IP and return 429 above it.

Request IDs for legacy clients may still be supplied where accepted. A supplied identity that conflicts with the bearer is rejected. Physical occupancy and scheduled reservations retain distinct contracts.

Supply optional `slotId` to `POST /api/reservations` to book that exact space. A space outside the requested lot returns 404. An overlapping reservation or out-of-service space returns 409. Omitting `slotId` retains automatic allocation. Both routes use the same per-lot transaction lock as inventory changes.
