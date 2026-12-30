# Cloud inference

The Cloud layer provides REST inference and model parameter releases. It runs in a local Docker container; no external hosting service is required for the simulation.

## Source

- [FastAPI service](../jalon3/cloud.py)
- [EXP007 inference](../jalon3/exp007_inference.py)
- [Model registry](../jalon3/model_registry.py)
- [Fog-to-Cloud forwarding](../jalon3/fog_forward.py)
- [Parameter relay](../jalon3/relay_parameters.py)
- [Frozen model](../jalon3/edge/exp007.bin)
- [Docker deployment](../docker/)

Start the service using the instructions in docker/. The health endpoint is http://127.0.0.1:8877/health (legacy default EXP002). EXP007 inference uses POST /predict/EXP007/window. See the [OpenAPI documentation](http://127.0.0.1:8877/docs) after startup.
