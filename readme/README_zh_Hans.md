# Ainestra Cloud — Dify 模型供应商插件

面向 **[Ainestra Cloud](https://ainestracloud.com/zh-hans/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra)**（`https://api.ainestracloud.com/v1`）的官方规范 Dify 模型供应商插件（已正式上架 **[Dify 官方插件市场](https://marketplace.dify.ai/plugins/athrunchen/ainestra)** `v1.2.0`，[`langgenius/dify-plugins#4512`](https://github.com/langgenius/dify-plugins/pull/4512) & [`#4521`](https://github.com/langgenius/dify-plugins/pull/4521)），单 Key 预置 **20 款前沿热门模型**（Claude Opus/Sonnet 5.6、GPT-6.3/6.2、Gemini 4/3.8/3.1、DeepSeek V4/V4.1、GLM 5.3、Kimi K3/K2.7-Code、Qwen 3.8 Max、MiniMax M3）。

- **Dify 官方市场一键安装（`v1.2.0`）**：https://marketplace.dify.ai/plugins/athrunchen/ainestra
- **配套多模态工作流工具插件（已正式上架 Dify 官方市场 — 视频 / 生图 / 音乐 / 3D）**：https://marketplace.dify.ai/plugins/athrunchen/ainestra_multimodal（[源码](https://github.com/AthrunChen/dify-plugin-ainestra-multimodal) · [`langgenius/dify-plugins#4518`](https://github.com/langgenius/dify-plugins/pull/4518)）
- **官网与获取 API Key**：https://ainestracloud.com/zh-hans/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra
- **开发文档中心**：https://docs.ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra&utm_content=docs-zh
- **实时状态观测台**：https://ainestracloud.com/zh-hans/status/

## 核心增强特性

1. **多分组 `route_slug/model` 自动路由**：同时兼容单分组 Key 与多分组聚合 Key，支持配置默认路由前缀且防重复拼接。
2. **遵循 `Retry-After` 的幂等重试**：可选 `retries`（`0–3`，默认 `0`），仅在流式输出开始前对连接失败或 `429/500/502/503` 执行重试（总等待上限 30 秒），绝不流中重复扣费。
3. **主备模型自动故障转移**：可选 `fallback_model`，主模型重试后仍失败时自动将请求清洗参数后切换至备用模型执行一次兜底。
4. **推理历史自动清理**：多轮对话前自动剥离历史助手消息开头的 `<think>...</think>` 块。
5. **零成本鉴权与隐私保护**：保存凭据时调用免计费 `GET /v1/models` 校验，不向外部透传 Dify 终端用户 ID。

## 一键导入即跑 Dify 工作流模板（DSL）

在 Dify **工作室 → 导入 DSL 文件** 中直接导入下方模板，在 `设置 → 模型供应商 → Ainestra Cloud` 填入 [Ainestra Cloud API Key](https://ainestracloud.com/zh-hans/?utm_source=github&utm_medium=oss&utm_campaign=dify-dsl-templates) 即可直接运行：

- **[多模型 429 自动降级省钱路由流](../workflows/multi-model-429-failover-cost-saver.yml)**：先由 `deepseek-v4.1-flash` 自动判定任务复杂度，复杂架构/排障走 `claude-opus-5-6`（失败自动切换 `gpt-6.3-astra`），日常任务走 `deepseek-v4.1-flash`（失败切换 `gemini-3.8-flash`），综合节省 60%–85% Token 费用。
- **[AI 短剧分镜与多模态提示词流水线](../workflows/short-drama-storyboard-pipeline.yml)**：`claude-sonnet-5-6` 锁定角色与画风设定 → `deepseek-v4-pro` 输出面向 `gpt-image-2.6-sunburst`、`kling-v3-pro`、`seedance-2.0-mini-720p` 与 `suno-v6`/`flowmusic-v1` 的结构化分镜 JSON。

## 开源协议

Apache-2.0
