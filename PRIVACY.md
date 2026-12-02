# Privacy

Workspace owners configure an Ace Data Cloud application key using Dify's secret credential field. The key goes to the fixed destination https://api.acedata.cloud in the Authorization header. Credential validation accesses the model catalog. A transcription sends inline audio as a multipart upload with the optional spoken language to the documented Ace OpenAI audio API for speech recognition.

A recording or subtitle can contain personal or sensitive information. Use recordings that you are authorized to process. Dify can retain audio inputs and outputs in its workflow execution history under the workspace's retention settings. Workspace administrators control credentials and access to those workflows.

The plugin processes bytes and outputs in memory and keeps no independent persistent store or telemetry. A Workflow provides inline bytes. The plugin does not fetch recording URLs. Fixed error messages omit credentials, audio contents and provider response bodies. See the [Ace Data Cloud privacy policy](https://acedata.cloud/privacy) for service-side handling.
