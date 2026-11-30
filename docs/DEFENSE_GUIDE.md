# University defense guide

## Explain the problem

A reservation answers **who may use a space during a future period**. Camera occupancy answers **whether a vehicle appears in that space now**. Smart Parking S5 shows both because a reserved space can currently look empty and an unreserved space can physically contain a vehicle.

## Explain the system

1. **Capture and calibrate.** OpenCV reads RTSP or a video file. The edge keeps a recent frame in memory. The calibration maps pixel polygons to SQL slot IDs, optional geographic points, and physical space dimensions.
2. **Find faces and plates first.** SCRFD finds faces at an aspect-preserving scale. The pipeline can examine a locally enhanced image or bounded overlapping windows as needed. YOLOv9-t finds plates in the full frame. The edge blurs padding, places opaque cores over detections, and applies configured static privacy masks. It hands the vehicle model an independent redacted pixel buffer.
3. **Measure occupancy.** YOLOX detects vehicles. The area where a vehicle box intersects a slot polygon supports an occupied, free, or unknown result. The pipeline measures the union of privacy masks. A heavily obscured slot without positive vehicle evidence becomes unknown.
4. **Publish a semantic index.** Every 15 seconds the edge writes an array of slot observations, a GeoJSON FeatureCollection, and an SVG diagram. The application filters IDs through SQL inventory and expires old data. Footage and image detections stay in the edge process.
5. **Secure the application.** ASP.NET verifies a signed JWT and the caller's role. The protected endpoints check lot ownership or account and vehicle assignment ownership. Reservation creation and lot modifications share a per-lot SQL lock. The public index is an anonymous, read-only projection.
6. **Show the result.** React plots polygons and counts states with the source and observation time. It handles stale publication separately from the reservation workflow.

## Run the defense

Follow the [demonstration](DEMONSTRATION.md) in order. Show Docker and application startup, provider setup, driver login and booking, the three observed states, successive 15-second timestamps, the root JSON array and GeoJSON, then outage and recovery. A deliberately dark interval in the prepared input tests invalid-frame handling. The occupied and free states use recorded inference. The RTSP loopback test separately verifies a real stream connection and recovery with a local replay.

Use the [privacy evaluation](PRIVACY_EVALUATION.md) to explain the benchmark. Compare before and after on the same 45 disjoint images. The published data design helps protect against missed detections because the exported map is only geometry. A target camera needs separate field validation.

## Likely professor questions

| Question | Answer |
| --- | --- |
| Why run computer vision on the edge? | The machine beside the camera processes pixels in memory. Only small slot observations travel to the rest of the application. |
| When is the image anonymized? | Face and plate localization, blur, opaque cores and fixed masks run before YOLOX receives the separate redacted buffer. |
| How can you demonstrate that order? | The unit tests inject a vehicle-stage observer and check pure redaction results, independent memory and fail-closed behavior. |
| Why report unknown? | Uncertain overlap, inadequate input, disconnection, expired data or heavy masking yield insufficient evidence for free. |
| What does a score of 0.8 mean? | It is the vehicle detector's confidence used for a qualifying occupied observation. It is not a calibrated probability that this space is occupied. |
| Where do physical coordinates come from? | The polygons use camera pixels. Longitude and latitude are separately entered only for intended public locations. |
| Why does the assignment mention cron? | An optional Supercronic mode literally triggers at seconds 00, 15, 30 and 45. The monotonic default avoids wall-clock changes. Both reuse one resident decoder and publish the same outputs. |
| How do you prevent concurrent double booking? | Reservation allocation runs under the transaction-scoped lock for that lot. It checks overlapping bookings and chooses a compatible slot while the lock is held. |
| Does the face benchmark prove full anonymization? | It reports detection precision and recall on defined annotations. Some faces remain difficult, especially small, occluded or rotated faces. The service limits public outputs to semantic state, and a real pilot needs a separate assessment. |
| What would you test next? | A physical authorized RTSP camera, Windows-host execution, night and unusual viewpoints, and inference latency on the selected edge hardware. |
