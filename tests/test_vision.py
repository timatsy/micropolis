import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.agent.vision import analyze_photo


class VisionTest(unittest.TestCase):
    @patch.dict(os.environ, {"GIGACHAT_CREDENTIALS": "fixture", "GIGACHAT_VISION_MODEL": "fixture"})
    @patch("gigachat.GigaChat")
    def test_analysis_requires_consent_and_cleans_up_provider_file(self, factory):
        client = factory.return_value.__enter__.return_value
        client.upload_file.return_value.id_ = "provider-file"
        client.chat.return_value.choices = [
            SimpleNamespace(message=SimpleNamespace(content="Виден скол."))
        ]
        self.assertEqual(analyze_photo(b"jpeg", False)["source"], "demo")
        factory.assert_not_called()
        self.assertEqual(analyze_photo(b"jpeg", True),
                         {"source": "gigachat", "description": "Виден скол."})
        client.chat.assert_called_once()
        self.assertEqual(client.chat.call_args.args[0]["messages"][0]["attachments"], ["provider-file"])
        client.delete_file.assert_called_once_with("provider-file")
