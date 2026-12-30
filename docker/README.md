# Docker deployment

From the repository root:

```sh
docker compose -f docker/compose.yaml up --build -d
curl http://127.0.0.1:8877/health
docker compose -f docker/compose.yaml logs inference
docker compose -f docker/compose.yaml down
```

This Compose file uses the same [Dockerfile](../jalon3/Dockerfile), [.dockerignore](../jalon3/.dockerignore), and [Python requirements](../jalon3/requirements.txt) as the integrated Jalon 3 runtime. It does not duplicate the model or application source. Port 8877 is bound to localhost. Do not run both Compose entry points at the same time.

See [Cloud service](../cloud/) and [reproduction guide](../02_Code_Source/README_FINAL.md).
