# Placement publication audit

The original development ancestry included an earlier technical ZIP, deployment-specific broker configuration, academic PDFs, and unrelated serialized estimators. They were excluded using a new standalone root commit. No previous branch or commit was rewritten. The public inputs are synthetic and preserve their original sequence and session IDs.

- All 24 original placement artifacts were compared byte-for-byte to the measured commit. The requirements matrix and its live-evidence note were compared the same way.
- Read-only validation checked the input and log digests in summary.json, 240 unique inputs, 720 matched placement rows, complete host and UART returns, frozen model digest and the R2 PARTIAL entry.
- Source/data/log screening included decompression of the synthetic CSV, private configuration and key material, literal credential indicators, URL credentials, tenant endpoints, email/contact and personal-path indicators, and executable/file-type screening. PNGs were decoded and checked for metadata and visible text. The certificate in the ESP32 source is a public CA trust anchor. Required serialized model parameters are data, not executable firmware.
- Evidence classification: all elapsed acquisition-to-return and post-acquisition values in the placement tables and graphs are [I], including S1 and S2 because the common endpoint clock is the emulated meter. S3 inference is [I]. Host-only Cloud HTTP and Fog function observations are [M] with different boundaries. Reconstructed body-byte counts and energy/cost projections are [E].
- SHA256SUMS lists the published files except itself. This audit covers the new branch's reachable contents; it does not certify unrelated branches or external services.
