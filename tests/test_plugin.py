import json
import unittest

import httpx
import nonebot


class PluginTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        nonebot.init(driver="~fastapi")
        cls.plugin = nonebot.load_plugin('nonebot_plugin_acesuno')

    async def test_empty_configuration_loads_with_the_expected_adapter(self):
        assert self.plugin is not None
        self.assertIn("site-packages", self.plugin.module.__file__)
        self.assertEqual(self.plugin.module.__plugin_meta__.supported_adapters, {"~onebot.v11"})
        self.assertEqual(self.plugin.module.application_token(), "")

    async def test_submit_once_and_query_the_same_id(self):
        from nonebot_plugin_acesuno.client import create_song, read_song

        observed = []

        def respond(req):
            body = json.loads(req.content)
            observed.append(req.url.path)
            if req.url.path == "/suno/audios":
                self.assertEqual(body, {"action": "generate", "custom": False, "model": "chirp-v6", "prompt": "fixture", "async": True})
                self.assertEqual(req.headers["Idempotency-Key"], "delivery-key")
                return httpx.Response(200, json={"task_id": "same-id"})
            self.assertEqual(body, {"action": "retrieve", "id": "same-id"})
            return httpx.Response(200, json={"id": "same-id", "finished_at": 1, "response": {"success": True, "data": [{"audio_url": "https://example.test/track.mp3"}]}})

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
            task = await create_song(http, "fixture", "fixture", "delivery-key")
            self.assertEqual(task, "same-id")
            result = await read_song(http, "fixture", task)
        self.assertIn("https://example.test/track.mp3", result)
        self.assertEqual(observed, ["/suno/audios", "/suno/tasks"])

    async def test_v61_models_reach_the_generation_request(self):
        from nonebot_plugin_acesuno.client import create_song

        for model in ("chirp-v6.1", "chirp-v6.1-wild"):
            with self.subTest(model=model):
                def respond(request):
                    self.assertEqual(json.loads(request.content)["model"], model)
                    return httpx.Response(200, json={"task_id": "same-id"})

                async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
                    self.assertEqual(await create_song(http, "fixture", "piano", "delivery-key", model=model), "same-id")

    async def test_pending_result_never_returns_preview_link(self):
        from nonebot_plugin_acesuno.client import read_song

        def respond(_req):
            return httpx.Response(200, json={"id": "same-id", "response": {"success": True, "status": "processing", "data": [{"audio_url": "https://example.test/preview.mp3"}]}})

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
            result = await read_song(http, "fixture", "same-id")
        self.assertEqual(result, "任务 same-id · processing")
