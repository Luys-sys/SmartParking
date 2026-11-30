# User guide

## Live Monitoring

Open the website home page or go to `/monitoring`. **Live Monitoring** is also available on the sign-in page and in the top navigation for both Provider and Driver accounts. The monitor is public. Use **Sign in** to manage parking or book a space.

The **Live availability map** and **Total**, **Free**, **Occupied** and **Unknown** counts cover the configured spaces. The view requests new observations every 15 seconds. **Feed status** shows the source, connection, processing result and the last publication time displayed in your browser's time zone. The university demo is labeled **Recorded demo video**. During its intentionally dark segment, the view shows **Invalid frame** and the affected spaces become **Unknown**.

**Privacy protection** reports the redaction outcome for the current observation and describes face and plate detection limits. Camera imagery stays at the edge. The public map uses schematic geometry. A scheduled **Reserved** slot and a physically **Occupied** slot are independent. An empty space can have a future booking.

## Driver

Sign in to the existing driver dashboard. **Live parking availability** lists the camera-observed spaces in the configured lot.

- **Free** indicates that the detector found no vehicle covering a significant portion of the mapped space in the last valid sample.
- **Occupied** indicates a matching vehicle detection.
- **Unknown** indicates a borderline overlap, heavy privacy masking or an unavailable, invalid or outdated observation.
- **Updated** is the last publication time. **Observed** is the frame receipt time at the edge. The status line reports the camera or recorded video connection.

The dashboard card shows numbered slot polygons, counts and per-slot labels. Add a vehicle with a synthetic plate, model and color. Select **Reserve** on a lot, enter a future start and end time, and select **Confirm Reservation**.

## Operator

Use the provider dashboard to create a lot and its spaces. Associate the camera's independently maintained calibration with the actual lot and slot IDs. Follow the [live RTSP setup](INSTALLATION.md#live-rtsp-setup) for camera enrollment. Move or recalibrate the polygons if you change the camera position, crop or frame size.

For a clean local demo, choose **Register** from sign-in, select **Parking Provider** and create the first lot with three spaces. The demonstration calibration targets lot 1 and spaces 1–3. Sign out and register a separate **Driver** account to try booking. Reuse the mapped lot if the demo environment already contains it. [Windows setup and demonstration steps](WINDOWS_DEMO.md)

For a reconnecting feed, check power, the stream path and authorized network access. If a source connects but stays unknown, verify its resolution, image quality and coverage. If the dashboard has no mapped spaces, confirm the lot and slot IDs in SQL. If it reports an unavailable feed, check the API's configured snapshot path and SQL connection.

The edge-only files support a demo without an account or database. Only the dedicated public output directory is intended for serving. Interactive consumers should apply the documented expiry rules.
