# Repository audit

This is the baseline audit. See the [final security review](SECURITY_REVIEW.md) for the current authorization and reservation changes.

Baseline: commit `db8bb36`. The original export is described here for audit provenance. The current tree uses the schema-only `database/bootstrap.sql`; legacy SQL seed records are absent from the current tree.

| Area | Source evidence and baseline |
| --- | --- |
| ASP.NET and EF | .NET 8 Web API, EF Core SQL Server 8, Swagger in development. Existing API builds with zero warnings. |
| Authentication | `POST /api/Auth/register` hashes passwords with BCrypt and accepts driver/provider accounts. `POST /api/Auth/login` verifies the hash and returns a user DTO. A JWT helper exists, but login never calls it and bearer authentication is not registered. React route guards depend on local storage. |
| Parking inventory | `GET/POST /api/ParkingLots`, `GET /api/ParkingLots/provider/{id}`, `PUT/DELETE /api/ParkingLots/{id}`. Creation transactionally inserts standard slots. No slot management controller. Existing lot and slot primary keys are reusable. |
| Vehicles | `GET /api/Vehicles/user/{id}` and `POST /api/Vehicles` use `VehicleAssignment` for the user/vehicle association. |
| Reservations | `GET /api/Reservations/user/{id}` and `POST /api/Reservations`. Creation picks a slot with no overlapping active reservation. No cancellation endpoint. |
| SQL Server | Original UTF-16 Windows export uses absolute paths, compatibility level 170, sample records, and legacy views and procedures that refer to removed columns. Six business/inventory tables plus payments and parking sessions are described in the export, including foreign keys and status checks. |
| React | Vite, Material UI, Axios and React Router. Provider UI handles lot CRUD. Driver UI lists lots, manages vehicle registration and creates and displays reservations. Admin route is a placeholder. Production build passed with a chunk-size warning. |
| ESLint | Two `react-hooks/set-state-in-effect` errors and two `react-hooks/exhaustive-deps` warnings, at the initial load in each dashboard. |
| Runtime | .NET 8 SDK and NuGet packages exist in the workspace cache. Node and frontend dependencies are available. Docker daemon responds. No bare-metal SQL Server or sqlcmd found. |

Source-level defects include unsupported `maintenance` slot-status filtering versus the SQL schema's `out_of_service` value, no serialization of concurrent reservation allocation, FK restrictions on deletion of lots with slots, and no slot-count reconciliation on lot update. The SQL export requires a phone although registration models make it nullable. API caller identity/ownership is unverified, and the original Axios interceptor logs request bodies. Treat the legacy application as local development software. See [TEST_REPORT.md](TEST_REPORT.md) for runtime results beyond this baseline.

S5 adds the previously missing camera input, privacy processing, physical occupancy, semantic mapping, freshness, geospatial publication, edge containers and live map.
