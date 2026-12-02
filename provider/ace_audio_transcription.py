from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from tools.client import AudioTranscription


class AudioTranscriptionProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict) -> None:
        try:
            AudioTranscription(credentials.get("acedata_bearer_token")).validate()
        except RuntimeError as error:
            raise ToolProviderCredentialValidationError(str(error)) from None
