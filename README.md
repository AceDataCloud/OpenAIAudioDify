# Audio Transcription for Dify

> **Archived standalone plugin.** For new transcription workflows, configure [Ace Data Cloud](https://github.com/AceDataCloud/ModelProviderDify) as your Dify model provider and use its speech-to-text models. Keep an existing workflow on its current installation if it uses the `srt` or `segments` outputs. When moving such a workflow, add and validate its subtitle and timing outputs before switching. The source and examples below remain available.

Transcribe a WAV or MP3 clip in a Dify Workflow. One invocation returns plain transcript text, SRT captions, and structured cues with integer start and end milliseconds. Use the same result for a downstream language model, a caption editor, or a timed media workflow.

## Setup

1. Use a local package in Dify 1.17.1 or later. The example workflows have been tested with sample responses.
2. Add an [Ace Data Cloud General application key](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen) that supports OpenAI audio and the read-only model catalog. On the **General Application** card, if no key is shown, select **Create API Key**, then copy the key shown. For a separate key, use **Manage Keys → Create**. Paste the key without an authorization header or Bearer prefix.
3. Add **Transcribe Clip and Make Captions** to your Workflow. Bind standard base64 bytes from an upstream workflow or webhook variable and select WAV or MP3. Optionally select the spoken language by two-letter ISO 639-1 code. The source repository includes two importable [example workflows](https://github.com/AceDataCloud/OpenAIAudioDify/tree/main/examples).

Pass inline base64 bytes up to 8 MiB decoded. The output variables are transcript, srt and segments. Each segment contains start_ms, end_ms and text. A response without speech returns empty outputs. Each valid invocation makes one call to [Ace OpenAI Audio Transcriptions](https://docs.acedata.cloud/openapi/openai.json) in the Whisper SRT format. Real invocations can be billed according to clip duration. Credential validation reads the model catalog.

For data handling see [Privacy](PRIVACY.md). Source and issues are on [GitHub](https://github.com/AceDataCloud/OpenAIAudioDify).
