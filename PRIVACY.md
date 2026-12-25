# Privacy Policy — Ainestra Cloud Dify Plugin

## Data Transmitted to External Services

When a Dify application invokes a model through this plugin, the plugin transmits the target model identifier, conversation messages (including any attached images), tool schemas, tool call results, and inference parameters over HTTPS to `https://api.ainestracloud.com/v1/chat/completions` (or a user-configured compatible base URL), authenticated with the user's Ainestra Cloud API key.

If a user configures a `fallback_model` and the primary request fails before any response is streamed, the same request payload is sent once to the configured fallback model on the same endpoint. Dify's end-user identifier (`user`) is intentionally omitted and is not transmitted.

When saving credentials, the plugin calls `GET /v1/models` with the API key solely to verify authentication and discover authorized models.

## Data Storage & Retention

This plugin does not collect, store, persist, or log conversation contents, prompts, responses, or API keys outside Dify's built-in secret credential storage. No third-party analytics or telemetry SDKs are bundled.

When a pre-commit retry or fallback failover occurs, the plugin emits only a minimal non-PII diagnostic log entry containing the model name and HTTP status code.

## Gateway Privacy & Support

- **Platform Website**: https://ainestracloud.com/
- **Documentation**: https://docs.ainestracloud.com/
- **Source Code**: https://github.com/AthrunChen/dify-plugin-ainestra
- **Contact**: support@ainestracloud.com
