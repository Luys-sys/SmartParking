# Semantic parking model

One camera calibration maps multiple existing physical spaces in a lot. The semantic unit is one observation row per configured `slotId`, grouped by a common `cameraId`, `lotId`, publication time and frame size. The edge exporter supports up to 500 slots per camera. The API verifies slots against the lot inventory. See the [JSON Schema](../edge/occupancy.schema.json).

| Field | Meaning |
| --- | --- |
| `schemaVersion` | Integer, currently 1. |
| `cameraId` | Short opaque identifier assigned for publication. |
| `lotId`, `slotId` | Positive IDs corresponding to `ParkingLot.lot_id` and `ParkingSlot.slot_id`. |
| `frameSize`, `pixelPolygon` | Native calibrated frame dimensions and ordered convex vertices. The pixel origin is top-left. X increases right and Y increases down. |
| `vehicleSpace` | Space width and length in meters, plus the inventory type, such as standard, disabled, electric or vip. |
| `location` | Optional explicitly configured WGS84 longitude and latitude, in degrees. GeoJSON omits slots without a point. RFC 7946 orders coordinates longitude, latitude. |
| `occupancy` | `free`, `occupied` or `unknown`, derived from the anonymized frame and slot polygon. |
| `confidence` | YOLOX objectness multiplied by class probability for the strongest qualifying overlapping vehicle. This score is populated only for occupied slots. |
| `observedAt` | UTC receipt time of the sampled frame at the edge. May be null until an observation exists. |
| `publishedAt` | UTC time the edge generated the snapshot. |
| `expiresAt` | UTC expiry calculated from observation time and configured age. Null if the current connection has no observation. |
| `freshness` | `fresh` before the observation deadline, `stale` after expiry, or `unavailable` when there is no current observation. A fresh processing error still has unknown occupancy. |
| `processingStatus` | `waiting`, `ok`, `invalid_frame`, `privacy_error`, `inference_error`, `disconnected` or `stale`. |
| `connectionStatus` | `connecting`, `connected` or `reconnecting`. The API also emits `unknown` when publication expires. |
| `sourceMode` | `rtsp` for a live camera, `rtsp_replay` for the explicitly configured recorded RTSP replay or `video` for a local recording. |
| `frameId` | Optional opaque identifier assigned to a processed sample. Viewer and public rows share it where there is a sample. `publishedAt` distinguishes publications if an observation is reused. |

When a location is supplied, its optional `kind` may be `illustrative` or `surveyed`. GeoJSON carries it as `coordinateKind` and displays `unspecified` for legacy configurations. Pixels in the schematic have no geographic meaning. Stock traffic points are illustrative. Garage and Campus omit points. A surveyed value represents operator-supplied coordinates. The app validates range and shape. It cannot establish that a survey occurred.

## Mapping rules

1. Calibrate vertices on the source's native resolution. Plot each slot in boundary order without repeated or collinear vertices. The process rejects frames with incompatible dimensions.
2. Use survey data or explicitly chosen geographic points for the public index. Pixel vertices provide image-space geometry and cannot supply latitude or longitude without a separate georeferencing process.
3. Calculate the area of each vehicle box intersecting a convex slot polygon. Divide by the slot polygon area. At 30% or more, classify the slot as occupied. From 10% to below 30%, return unknown unless another qualifying vehicle marks the slot occupied. Below 10%, a valid inference reports free unless its slot intersects privacy masks by a combined area of at least 35%. That condition yields unknown. The service measures the union of actual mask regions, so overlapping masks do not count the same pixels twice.
4. Apply the freshness deadline before using a result. Static clients should also compare current time with `publishedAt` and treat a publication older than 45 seconds at the default update rate as unavailable. The API applies both deadlines automatically.

Detector boxes are approximations. The static demo uses illustrative geographic points and drawn regions on a traffic clip. Ground truth in a deployment depends on its own calibration and validation.

GeoJSON reference. [RFC 7946](https://www.rfc-editor.org/rfc/rfc7946)
