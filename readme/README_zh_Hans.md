# Ainestra Cloud — Dify 模型供应商插件

面向 **[Ainestra Cloud](https://ainestracloud.com/zh-hans/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra)**（`https://api.ainestracloud.com/v1`）的官方规范 Dify 模型供应商插件（已正式上架 **[Dify 官方插件市场](https://marketplace.dify.ai/plugins/athrunchen/ainestra)**，[`langgenius/dify-plugins#4512`](https://github.com/langgenius/dify-plugins/pull/4512)），单 Key 预置 **20 款前沿热门模型**（Claude Opus/Sonnet 5.6、GPT-6.3/6.2、Gemini 4/3.8/3.1、DeepSeek V4/V4.1、GLM 5.3、Kimi K3/K2.7-Code、Qwen 3.8 Max、MiniMax M3）。

- **Dify 官方市场一键安装**：https://marketplace.dify.ai/plugins/athrunchen/ainestra
- **配套多模态工作流工具插件（视频 / 生图 / 音乐 / 3D）**：https://github.com/AthrunChen/dify-plugin-ainestra-multimodal
- **官网与获取 API Key**：https://ainestracloud.com/zh-hans/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra
- **开发文档中心**：https://docs.ainestracloud.com/
- **实时状态观测台**：https://ainestracloud.com/zh-hans/status/

## 核心增强特性

1. **多分组 `route_slug/model` 自动路由**：同时兼容单分组 Key 与多分组聚合 Key，支持配置默认路由前缀且防重复拼接。
2. **遵循 `Retry-After` 的幂等重试**：可选 `retries`（`0–3`，默认 `0`），仅在流式输出开始前对连接失败或 `429/500/502/503` 执行重试（总等待上限 30 秒），绝不流中重复扣费。
3. **主备模型自动故障转移**：可选 `fallback_model`，主模型重试后仍失败时自动将请求清洗参数后切换至备用模型执行一次兜底。
4. **推理历史自动清理**：多轮对话前自动剥离历史助手消息开头的 `<think>...</think>` 块。
5. **零成本鉴权与隐私保护**：保存凭据时调用免计费 `GET /v1/models` 校验，不向外部透传 Dify 终端用户 ID。

## 开源协议

Apache-2.0
