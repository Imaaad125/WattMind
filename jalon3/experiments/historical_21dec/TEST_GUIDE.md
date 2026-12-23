# WattMind Jalon 3 - Independent testing guide (working draft)

Open PowerShell in C:\Users\imad\WattMind-J3\app.

## Local tests
Run `..\runtime\Scripts\python.exe test_fog.py`.
Expected: PASS ordering, restart, deduplication, gaps, boot isolation and invalid records.
Run `..\runtime\Scripts\python.exe test_mqtt.py`.
Expected: ACK 2,2,3 and exactly 3 unique readings. The test uses isolated topics and an ephemeral port.
Run `..\runtime\Scripts\python.exe broker_test.py` with Docker running.
Expected: anonymous rejected, Edge to Fog, forbidden Edge publish denied and Fog ACK received.

## AI
See evidence/ai-parity.txt for 3000/3000 matching compact predictions and evidence/dataset-audit.txt for disjoint home splits. This is not proof of real-world accuracy. EXP-003 fresh reproduction pending.

## Live system
Live EMQX, ESP32, dashboard and end-to-end tests are not yet signed off. Do not include passwords in the submission. This guide will need completion after those tests.
