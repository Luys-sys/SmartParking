# Smart Parking S5

- Develop S5 on `feature/s5-privacy-parking`. Do not push to main or merge without explicit approval.
- Review [PROJECT_PLAN.md](docs/PROJECT_PLAN.md) and [PROJECT_STATUS.md](docs/PROJECT_STATUS.md) before changing S5 behavior.
- Keep existing lot, slot, vehicle and reservation contracts compatible. Physical observations use existing lot and slot IDs and never update reservation or slot status.
- Keep camera credentials and images inside the edge process. Use private input mounts or a local environment variable. Public outputs may contain only the fields in the occupancy contract and schematic geometry.
- Use local or explicitly authorized video for integration checks. Record actual results and infrastructure limitations in [TEST_REPORT.md](docs/TEST_REPORT.md).
- Keep benchmark images and annotation filenames under ignored `work/`. Record per-condition privacy metrics and limits in [PRIVACY_EVALUATION.md](docs/PRIVACY_EVALUATION.md).
