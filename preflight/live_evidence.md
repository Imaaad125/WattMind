# Live evidence and provenance

Team-supplied results from the PC, classified [I] for the Wokwi firmware scenarios. The counts below were supplied for this freeze; the corresponding original PC captures, database export and serial logs were unavailable in the cloud workspace.

- MQTT interruption: 1,843 of 1,843 records recovered; zero loss and zero duplicates.
- Buffer overflow: all 400 retained records recovered. The device discarded 308 incoming records. The Fog stored the reported interval 2284–2591 (308 inclusive); normal transmission resumed at sequence 2592.
- R6 PASS applies to the tested outage and bounded-buffer behavior. Overflow is explicitly lossy. Genuine Wi-Fi interruption and restart durability are outside this finding.
- Browser restart persistence failed in the team's test. An internal device reset was unavailable, leaving that path unverified in Wokwi. Earlier QEMU NVS reboot evidence remains scoped to QEMU.

[M] host measurements/build results; [I] simulator observations; [E] documented estimates. Prior technical handovers, matrices and screenshots in historical_evidence/, phase1/ and exp007/ describe earlier freezes. The current requirements matrix is preflight/requirements.csv. Historical screenshots do not establish these new PC results.
