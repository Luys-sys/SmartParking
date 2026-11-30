# Privacy and data compliance taxonomy

| Class | Examples | Purpose and boundary | Retention rule |
| --- | --- | --- | --- |
| Restricted capture | Raw frames, unblurred faces and number plates, decoder buffers | Receive frames and locate areas to redact in the edge process. Access is confined to the edge runtime and authorized calibration process. | No application disk writes or exports. Frames are replaced as capture progresses. Decoder and in-flight buffers are short-lived and reclaimed by the process. |
| Restricted credentials | RTSP URL with embedded credentials, database login, signing key if configured | Provide through a private file or environment configuration on the process that needs it. Log only fixed status values. | Operator-managed secrets. Revoke or rotate at decommissioning, personnel changes or suspected disclosure. |
| Restricted derived image | Redacted image buffer, private bounding boxes | Supply vehicle inference and polygon mapping in memory. | Discard after each processed sample. No public image preview or image history is generated. |
| Public semantic output | Opaque camera/lot/slot IDs, configured polygon and approved point, physical state, timestamps and confidence | Inform users about monitored spaces. Use an allowlisted schema and a schematic drawn from geometry. | Overwrite one latest snapshot of each format. Client freshness is 30 seconds from observation and 45 seconds from publication at default settings. Delete generated files when retiring the feed. |
| Operational logs | Status transitions, output write failures | Diagnose the edge process using predefined messages. Configuration contents and stack traces are excluded for handled processing failures. | Configure the host logging driver for rotation. The project recommends a maximum of seven days for diagnostic logs unless a documented operational need requires otherwise. |
| Existing app records | User, vehicle and reservation records | Serve reservation workflows in the legacy SQL database. These are outside edge processing and omitted from the public occupancy API. | Govern with the application's own retention and access policy. |

Both privacy detectors run before vehicle inference. The edge blurs padded regions, covers the detection cores and can apply permanent private polygon masks. Inference receives a distinct redacted image buffer. A privacy processing or startup error yields unknown occupancy. The public preview uses only geometry and labels, so a missed detection cannot put a source image in a public output. Imperfect detector recall remains a material limitation inside the edge process. Limit camera views to the necessary area, secure the device and transport, administer access, and review installation-specific risk. Apply host policy to swap, core dumps, upstream recordings and backups.

The published points and camera IDs should be approved for display by the facility operator. Do not encode credentials or personal details in the opaque identifier. Example coordinates are illustrative.

## Relevant standards and principles

- GDPR Article 5 covers purpose limitation, data minimization, accuracy, storage limitation, and integrity and confidentiality. Article 25 addresses data protection by design and by default. Local capture, a small output schema and expiry rules support these design objectives. [GDPR official text](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- EDPB video-device guidance addresses necessity and proportionality, lawful basis, transparency, retention, security and disclosure for video processing. The controller of a real installation must make and document those assessments for its own context. [EDPB Guidelines 3/2019](https://www.edpb.europa.eu/our-work-tools/our-documents/guidelines/guidelines-32019-processing-personal-data-through-video_en)
- OECD privacy principles include collection limitation, data quality, purpose specification, use limitation, security safeguards, openness, individual participation and accountability. [OECD Privacy Guidelines](https://legalinstruments.oecd.org/en/instruments/OECD-LEGAL-0188)
- The NIST Privacy Framework provides a voluntary method for identifying, governing and managing privacy risk. [NIST Privacy Framework](https://www.nist.gov/privacy-framework)

A site deployment still needs a lawful basis, notices, documented retention, access and incident procedures, and impact assessment when applicable. The project makes no certification or legal compliance claim.
