# User guide

## Driver

Sign in to the existing driver dashboard. **Live parking availability** lists the camera-observed spaces in the configured lot.

- **Free** indicates that the detector found no vehicle covering a significant portion of the mapped space in the last valid sample.
- **Occupied** indicates a matching vehicle detection.
- **Unknown** indicates a borderline overlap, heavy privacy masking or an unavailable, invalid or outdated observation.
- **Updated** is the last publication time. **Observed** is the frame receipt time at the edge. The status line reports the camera or recorded video connection.

The map shows numbered slot polygons over a plain background. It includes counts and per-slot labels. A **Recorded video** label identifies observations from a local file. Use the existing reservation form for a scheduled reservation.

## Operator

Use the provider dashboard to create a lot and its spaces. Associate the camera's independently maintained calibration with the actual lot and slot IDs. Follow the [live RTSP setup](INSTALLATION.md#live-rtsp-setup) for camera enrollment. Move or recalibrate the polygons if you change the camera position, crop or frame size.

For a reconnecting feed, check power, the stream path and authorized network access. If a source connects but stays unknown, verify its resolution, image quality and coverage. If the dashboard has no mapped spaces, confirm the lot and slot IDs in SQL. If it reports an unavailable feed, check the API's configured snapshot path and SQL connection.

The edge-only files support a demo without an account or database. Only the dedicated public output directory is intended for serving. Interactive consumers should apply the documented expiry rules.
