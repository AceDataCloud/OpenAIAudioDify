from collections.abc import Generator

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools.client import AudioTranscription


class TranscribeClip(Tool):
    def _invoke(
        self, tool_parameters: dict
    ) -> Generator[ToolInvokeMessage, None, None]:
        result = AudioTranscription(
            self.runtime.credentials.get("acedata_bearer_token")
        ).transcribe(
            tool_parameters.get("audio_base64"),
            tool_parameters.get("audio_format", "wav"),
            tool_parameters.get("language", ""),
        )
        for field, value in result.items():
            yield self.create_variable_message(field, value)
