# University defense guide

## Explain the problem

The existing SmartParking application allocates reservations for a requested time. The camera extension estimates whether a vehicle physically occupies a marked space. A reserved slot may still look empty before a driver arrives. The project keeps these facts separate.

## Explain the pipeline in your own words

1. **Capture.** OpenCV reads RTSP or a video. A capture thread retains the latest frame and reconnects after interruption. The deployment calibration says where each space lies in the image.
2. **Redact.** SCRFD and YOLOv9-t look for faces and plates in overlapping views. Dark or flat views get an extra contrast pass. Detected regions are padded and blurred, their cores are covered, and the vehicle model receives a separate image buffer.
3. **Detect vehicles.** The YOLOX-S model returns a box and score per candidate. The service retains vehicles and suppresses overlapping duplicate detections within the same class.
4. **Map to a space.** Compare the intersection of a vehicle box and a slot to the slot area. For example, 35% coverage marks it occupied, 15% is uncertain and no qualifying overlap in a valid inference gives free.
5. **Publish.** The 15-second scheduler writes a small JSON array plus geographic points and a diagram. SQL Server verifies that the lot and slot IDs exist. React shows state and time, including unavailable readings.
6. **Protect privacy.** Footage stays in process memory. The diagram contains polygon geometry. Expiration and minimal output limit exposure. A real site must still assess local privacy obligations and test detector performance.

## Walk through a demonstration

- Start the Docker edge service and show a healthy container and successive publication times. Show the schema and open the schematic.
- Show where a pixel polygon is defined and where a WGS84 point is independently configured. Open the GeoJSON and identify its coordinate order.
- Sign in as a driver and show the counts and timestamps in the React app. Create a reservation and explain which database record changed.
- Stop the edge and show that old counts become unknown once their validity expires. Restart it to demonstrate recovery.
- Explain that the local clip demonstrates actual vehicle inference in illustrative regions. Show how a real parking camera would be calibrated and field-tested.

## Likely questions

| Question | Answer |
| --- | --- |
| Why an in-process scheduler? | Traditional cron is minute-granular. A monotonic fixed-rate loop reaches 15 seconds while the same process holds the decoder, models and recent results in memory. It also skips missed deadlines rather than emitting a backlog. |
| Why process images on the edge? | Images stay at the camera-side computer and only observations leave it. Network loss does not require forwarding frames to a central worker. |
| Does a score of 0.8 mean an 80% chance a space is occupied? | It is the model's score for the qualifying vehicle detection. The project has no site calibration that converts it into an occupancy probability. |
| What causes unknown? | Ambiguous overlap, heavy privacy masking, missing frames, invalid dimensions or image quality, a processing error, disconnection or stale data. |
| What would you improve? | Collect consented ground truth for several sites and lighting conditions, validate more robust privacy detectors, measure false-free rates, and support fusion across multiple cameras. The legacy app also needs server-side authentication and reservation concurrency work. |
