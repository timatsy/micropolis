import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from httpx import ConnectTimeout, ReadTimeout

from app.agent.vision import analyze_photo


class VisionTest(unittest.TestCase):
    @patch.dict(os.environ, {"GIGACHAT_CREDENTIALS": "fixture", "GIGACHAT_VISION_MODEL": "fixture"})
    @patch("app.agent.vision.authorized_client")
    def test_classifies_product_and_cleans_up_provider_file(self, factory):
        client = factory.return_value
        client.upload_file.return_value.id_ = "provider-file"
        client.chat.return_value.choices = [
            SimpleNamespace(message=SimpleNamespace(content='{"product":"smartphone","description":"Виден скол."}'))
        ]
        self.assertEqual(analyze_photo(b"jpeg"),
                         {"source": "gigachat", "product": "smartphone", "description": "Виден скол."})
        client.chat.assert_called_once()
        self.assertEqual(client.chat.call_args.args[0]["messages"][0]["attachments"], ["provider-file"])
        client.delete_file.assert_called_once_with("provider-file")
        client.chat.return_value.choices[0].message.content = "Нет данных"
        self.assertIsNone(analyze_photo(b"jpeg"))
        self.assertEqual(client.delete_file.call_count, 2)

    @patch.dict(os.environ, {"GIGACHAT_CREDENTIALS": "fixture"})
    @patch("app.agent.giga_client.sleep")
    @patch("app.agent.giga_client.claim_client")
    def test_connection_retry_only_repeats_failed_step(self, factory, sleep):
        client = factory.return_value
        client.get_token.side_effect = [ConnectTimeout("offline"), None]
        client.upload_file.side_effect = [ConnectTimeout("offline"), SimpleNamespace(id_="photo")]
        message = SimpleNamespace(content='{"product":"concert","description":"Билет на концерт"}')
        response = SimpleNamespace(choices=[SimpleNamespace(message=message)])
        client.chat.side_effect = [ConnectTimeout("offline"), ConnectTimeout("offline"), response]
        self.assertEqual(analyze_photo(b"jpeg")["product"], "concert")
        self.assertEqual(client.get_token.call_count, 2)
        self.assertEqual(client.upload_file.call_count, 2)
        self.assertEqual(client.chat.call_count, 3)
        client.delete_file.assert_called_once_with("photo")

    @patch.dict(os.environ, {"GIGACHAT_CREDENTIALS": "fixture"})
    @patch("app.agent.vision.authorized_client")
    def test_read_timeout_does_not_repeat_generation(self, factory):
        client = factory.return_value
        client.upload_file.return_value.id_ = "photo"
        client.chat.side_effect = ReadTimeout("no response")
        with self.assertRaises(ReadTimeout):
            analyze_photo(b"jpeg")
        client.chat.assert_called_once()
        client.delete_file.assert_called_once_with("photo")
