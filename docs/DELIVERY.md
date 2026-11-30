# Review and transfer

## Generate a source-only ZIP

Run from the completed feature checkout. Python 3.12 and Git are required on the machine creating the ZIP.

```bash
git status --short --branch
git log -1 --oneline
python3 scripts/create-source-archive.py work/s5/release/SmartParking-S5-source.zip
```

The command uses the committed tree, verifies archive paths and CRCs, refuses credential configuration and excluded file types, and prints a SHA-256 digest. Preserve the digest separately. The ZIP includes source, setup scripts and documentation. The asset downloader fetches the model and recorded demo video separately and compares their pinned checksums.

Copy the ZIP to Windows using a trusted private channel. Verify the SHA-256 with the value from the creation step, then extract and follow the Windows walkthrough.

```powershell
Get-FileHash .\SmartParking-S5-source.zip -Algorithm SHA256
Expand-Archive -LiteralPath .\SmartParking-S5-source.zip -DestinationPath .\SmartParking-Release
Set-Location .\SmartParking-Release\SmartParking-S5
```

[Windows installation and demonstration](WINDOWS_DEMO.md)

## Review in the existing GitHub repository

The project changes are prepared as local commits on the feature branch. A maintainer with write access can review and publish that branch to the existing origin. Confirm that the selected origin is the original repository before publishing. An existing origin already holding the historical commits can receive the feature branch normally. Use the source-only transfer below when the recipient does not already have that history.

```bash
git switch feature/s5-privacy-parking
git status --short --branch
git remote get-url origin
git fetch origin
git log --oneline origin/main..HEAD
git push --set-upstream origin feature/s5-privacy-parking
```

Open a pull request with `main` as the base and `feature/s5-privacy-parking` as the head. Include the final test report and explicitly note that Windows-host execution and physical-camera validation require their respective environments. Leave merging to the maintainer after review. If the remote default branch is named differently, use the actual default branch for the comparison and pull-request base.

## Start a new private review repository

For a new recipient, create an empty, private GitHub repository and extract the source-only ZIP. Initialize a new Git history in the extracted project. Replace the URL with the repository you control.

```bash
git init -b feature/s5-privacy-parking
git add --all
git commit -m "Import SmartParking S5 source-only review snapshot"
git remote add origin https://github.com/YOUR-ACCOUNT/YOUR-PRIVATE-REPOSITORY.git
git push --set-upstream origin feature/s5-privacy-parking
```

The historical JWT value should be treated as compromised. If any deployment used it, its owner must replace the key, invalidate tokens issued under the old key and remove any trust in it. Review the historical seeded data and rotate any other external credential that was actually used. The source-only ZIP keeps that history out of transfers.

[Security review and credential handling](SECURITY_REVIEW.md)
