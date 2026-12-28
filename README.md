# Ainestra Cloud — Model Provider Plugin for Dify

[![Dify Marketplace](https://img.shields.io/badge/Dify%20Marketplace-Live%20Plugin-155EEF)](https://marketplace.dify.ai/plugins/athrunchen/ainestra)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](./LICENSE)

Official-schema Dify model provider plugin (**live on [Official Dify Marketplace](https://marketplace.dify.ai/plugins/athrunchen/ainestra)** `v1.2.0` via [`langgenius/dify-plugins#4512`](https://github.com/langgenius/dify-plugins/pull/4512) & [`#4521`](https://github.com/langgenius/dify-plugins/pull/4521)) for **[Ainestra Cloud](https://ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra)** (`https://api.ainestracloud.com/v1`), providing unified access to frontier models (**Claude Opus/Sonnet 5.6, GPT-6.3/6.2, Gemini 4/3.8/3.1, DeepSeek V4/V4.1, GLM 5.3, Kimi K3/K2.7-Code, Qwen 3.8 Max, MiniMax M3**) on a single API key.

- **Install from Official Dify Marketplace (`v1.2.0`)**: https://marketplace.dify.ai/plugins/athrunchen/ainestra
- **Companion Multimodal Workflow Tool Plugin (Live on Official Dify Marketplace — Video / Image / Music / 3D)**: https://marketplace.dify.ai/plugins/athrunchen/ainestra_multimodal ([source](https://github.com/AthrunChen/dify-plugin-ainestra-multimodal) · [`langgenius/dify-plugins#4518`](https://github.com/langgenius/dify-plugins/pull/4518))
- **Official Website & Get API Key**: https://ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra
- **Source Repository**: https://github.com/AthrunChen/dify-plugin-ainestra
- **Documentation Hub**: https://docs.ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra&utm_content=docs-en
- **Live Status**: https://ainestracloud.com/status/
- **Chinese Documentation**: [readme/README_zh_Hans.md](readme/README_zh_Hans.md)

## Features Beyond a Plain Proxy

1. **Multi-Group `route_slug/model` Routing**: Supports both single-group keys (raw model names such as `deepseek-v4-pro`) and multi-group aggregated keys (`route_slug/model` such as `claude-max/claude-opus-5-6`) with an optional default `route_slug` setting that avoids double-prefixing.
2. **Idempotent Pre-Commit Retries with `Retry-After`**: Optional `retries` parameter (`0`–`3`, default `0`) retries only connection failures and HTTP `429`, `500`, `502`, or `503` responses before any tokens are streamed, honoring `Retry-After` headers with a hard 30-second total wait cap.
3. **Automatic `fallback_model` Failover**: Optional `fallback_model` parameter dispatches once to a secondary model on the same key if the primary model fails pre-commit after retries, automatically sanitizing plugin-only control parameters.
4. **Reasoning History Hygiene**: Automatically strips leading `<think>...</think>` blocks from prior assistant turns before forwarding follow-up requests.
5. **Privacy-Preserving Calls**: Dify end-user IDs (`user`) are intentionally omitted from outbound API requests; credentials are validated via zero-cost `GET /v1/models`.

## Predefined Frontier Models (20 Models Across 8 Families)

- **Anthropic Claude**: `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-fable-5`, `claude-opus-4-8`
- **OpenAI GPT**: `gpt-6.3-astra`, `gpt-6.2-sol`, `gpt-5.6-sol`, `gpt-5.6-terra`, `gpt-5.6-luna`
- **Google Gemini**: `gemini-4-carbon`, `gemini-3.8-flash`, `gemini-3.1-pro`
- **DeepSeek**: `deepseek-v4-pro`, `deepseek-v4.1-flash`
- **Zhipu GLM**: `glm-5.3-flash`, `glm-5.2`
- **Moonshot Kimi**: `kimi-k3`, `kimi-k2.7-code`
- **Alibaba Qwen & MiniMax**: `qwen-3.8-max`, `minimax-m3`

Any additional model authorized on your Ainestra Cloud key can be configured via **Customizable Model** (`model_credential_schema`).

## Configuration

1. Install the plugin in Dify (Marketplace or `.difypkg` upload).
2. Open **Settings -> Model Provider -> Ainestra Cloud**.
3. Enter your **API Key** (validated via `GET https://api.ainestracloud.com/v1/models` at zero cost).
4. Optionally configure **Default Multi-Group Route Slug** if using a multi-group aggregated key.

## 1-Click Importable Dify Workflow Templates (DSL)

Import these ready-to-run Dify workflow templates directly via **Studio -> Import DSL File**, enter your [Ainestra Cloud API Key](https://ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-dsl-templates), and run immediately:

| Template DSL | Use Case | Frontier Models & Built-In Safeguards |
| --- | --- | --- |
| [`workflows/multi-model-429-failover-cost-saver.yml`](./workflows/multi-model-429-failover-cost-saver.yml) | Two-tier Coding & Research Router (60%–85% savings) | `deepseek-v4.1-flash` classifier → `claude-opus-5-6` (`gpt-6.3-astra` failover) for deep tasks or `deepseek-v4.1-flash` (`gemini-3.8-flash` failover) for fast tasks, with `retries: 2` |
| [`workflows/short-drama-storyboard-pipeline.yml`](./workflows/short-drama-storyboard-pipeline.yml) | Short-Drama & AI Video Storyboard Generator | `claude-sonnet-5-6` character/style lock → `deepseek-v4-pro` JSON shot compiler targeting `gpt-image-2.6-sunburst`, `kling-v3-pro`, `seedance-2.0-mini-720p`, `suno-v6` & `flowmusic-v1` |

## Development & Offline Testing

```bash
python3 -m unittest discover -s tests -v
```

## License

Apache-2.0 — see [LICENSE](LICENSE).
