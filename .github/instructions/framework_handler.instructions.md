---
applyTo: "framework_handler/**"
---

# Framework Handler Instructions

These rules apply to code and configuration in `framework_handler/`.

## Responsibilities and runtime contract

- Keep this service focused on launching one `universal-worker` container for
  each entry in `FRAMEWORK_LIST` and passing worker configuration through its
  environment.
- Preserve the environment contract with the worker: `FRAMEWORK_TYPE`,
  `MODEL_CREDENTIALS`, `MODEL_PROVIDER`, `MODEL_NAME`, `USER_QUERY`,
  `REDIS_HOSTNAME`, and `MCP_URL`.
- Read runtime configuration from environment variables. Do not hardcode API
  keys, credentials, or other secrets.
- Keep provider-specific environment-file handling limited to explicitly
  configured providers. Do not log secret values.

## Docker and service communication

- Use the Docker SDK and the Docker socket provided by Compose to launch
  containers; do not introduce host-specific Docker assumptions.
- Connect worker containers to services by Compose service name, including
  `redis_storage` and `mcp_local`, rather than `localhost`.
- Keep worker networking consistent with the Compose network configuration.
- Keep Redis list names and task payload fields consistent with their producers
  and consumers. Do not silently substitute or invent payload values.

## Dependencies and validation

- Add handler dependencies only to `framework_handler/requirements.txt`.
- Keep the handler image setup in `framework_handler/Dockerfile`.
- For Python changes, run `python -m py_compile` on the changed module. For
  handler image or dependency changes, validate with
  `docker compose build framework_handler` when Docker is available.
