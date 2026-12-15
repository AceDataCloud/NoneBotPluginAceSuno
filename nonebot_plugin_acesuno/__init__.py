import hashlib
from typing import Literal

import httpx
from nonebot import get_plugin_config, on_command
from nonebot.adapters.onebot.v11 import Message, MessageSegment, PrivateMessageEvent
from nonebot.params import CommandArg
from nonebot.permission import SUPERUSER
from nonebot.plugin import PluginMetadata
from pydantic import BaseModel, SecretStr

from .client import create_song, read_song


APPLICATIONS_URL = "https://platform.acedata.cloud/console/applications?utm_source=nonebot&utm_medium=referral&utm_campaign=evergreen"


class Config(BaseModel):
    ace_suno_api_token: SecretStr | None = None
    ace_suno_model: Literal["chirp-v6", "chirp-v6.1", "chirp-v6.1-wild", "chirp-v6-wild", "chirp-v6-mini"] = "chirp-v6"


__plugin_meta__ = PluginMetadata(
    name="Suno · Ace Data Cloud",
    description="管理员在 OneBot V11 私聊中创作歌曲并查询原任务",
    usage="/suno创作 提示词（消耗 Credits）；/suno任务 原任务ID。",
    type="application",
    homepage="https://github.com/AceDataCloud/NoneBotPluginAceSuno",
    config=Config,
    supported_adapters={"~onebot.v11"},
)


async def private_chat(event: PrivateMessageEvent) -> bool:
    return True


generate = on_command("suno创作", rule=private_chat, permission=SUPERUSER, block=True)
lookup = on_command("suno任务", rule=private_chat, permission=SUPERUSER, block=True)


def application_token() -> str:
    token = get_plugin_config(Config).ace_suno_api_token
    return token.get_secret_value().strip() if token else ""


@generate.handle()
async def submit(event: PrivateMessageEvent, args: Message = CommandArg()):
    prompt = args.extract_plain_text().strip()
    if not prompt:
        await generate.finish("用法：/suno创作 提示词（消耗 Credits）。")
    token = application_token()
    if not token:
        await generate.finish("请在机器人环境中配置 ACE_SUNO_API_TOKEN。\n申请令牌：" + APPLICATIONS_URL)
    event_id = f"nonebot-plugin-acesuno:{event.self_id}:{event.user_id}:{event.message_id}:{event.time}"
    idempotency_key = hashlib.sha256(event_id.encode()).hexdigest()
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            task_id = await create_song(client, token, prompt, idempotency_key, model=get_plugin_config(Config).ace_suno_model)
    except httpx.HTTPStatusError as exc:
        await generate.finish(f"提交返回 HTTP {exc.response.status_code}。请先核对任务历史，再决定是否重试。")
    except (httpx.RequestError, ValueError):
        await generate.finish("未确认提交结果，请先到 Ace 控制台查看任务历史。")
    await generate.finish(MessageSegment.text(f"已受理。查询命令：/suno任务 {task_id}"))


@lookup.handle()
async def retrieve(args: Message = CommandArg()):
    task_id = args.extract_plain_text().strip()
    if not task_id:
        await lookup.finish("用法：/suno任务 原任务ID。")
    token = application_token()
    if not token:
        await lookup.finish("请在机器人环境中配置 ACE_SUNO_API_TOKEN。\n申请令牌：" + APPLICATIONS_URL)
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            text = await read_song(client, token, task_id)
    except httpx.HTTPStatusError as exc:
        await lookup.finish(f"查询返回 HTTP {exc.response.status_code}，请核对应用权限和任务 ID。")
    except (httpx.RequestError, ValueError):
        await lookup.finish("暂时无法确认结果，请稍后使用同一任务 ID 查询。")
    await lookup.finish(MessageSegment.text(text))
