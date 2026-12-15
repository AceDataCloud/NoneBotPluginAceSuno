# Suno · Ace Data Cloud for NoneBot 2

管理员可在机器人环境中设置 `ACE_SUNO_MODEL=chirp-v6.1` 或 `ACE_SUNO_MODEL=chirp-v6.1-wild`。未设置时，创作命令沿用 `chirp-v6`。

<img src="https://cdn.acedata.cloud/l3ffw7.jpg" height="64" width="64" alt="Suno" />

在 OneBot V11 的超级用户私聊中提交一次歌曲创作，并用原任务 ID 查询结果。创作会使用所选应用的 Credits。

从作者发行页安装独立插件：

```sh
python -m pip install https://github.com/AceDataCloud/NoneBotPluginAceSuno/releases/download/v0.1.1/nonebot_plugin_acesuno-0.1.1-py3-none-any.whl
```

在 NoneBot 项目中启用 OneBot V11 适配器并加载 `nonebot.load_plugin("nonebot_plugin_acesuno")`。在 [Ace 应用](https://platform.acedata.cloud/console/applications?utm_source=nonebot&utm_medium=referral&utm_campaign=evergreen) 中开通 Suno，再配置机器人环境：

```dotenv
SUPERUSERS='["12345"]'
ACE_SUNO_API_TOKEN=your-application-key
```

如果应用密钥限制了 API，请允许 `/suno/audios` 和 `/suno/tasks`。未配置密钥时插件可以加载，相关私聊命令会返回配置提示。

- `/suno创作 提示词` 提交一次歌曲创作并返回任务 ID。
- `/suno任务 原任务ID` 查询该任务。机器人以私聊文本返回终态中已交付的 HTTPS 音频链接。

可与 `nonebot-plugin-acemusic` 套件同时使用。独立入口使用自己的命令与令牌，套件原有的 `/创作音乐` 和 `/媒体创作` 可继续使用。请在调用前确认服务价格与权限。

[产品图标来源](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.AceDataCloud%2Fmcp-suno/versions/latest) · [原套件](https://github.com/AceDataCloud/NoneBotPluginAceMusic)
