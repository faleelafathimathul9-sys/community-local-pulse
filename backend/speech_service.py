import asyncio
import edge_tts


VOICE_MAP = {
    "en": "en-IN-NeerjaNeural",
    "kn": "kn-IN-SapnaNeural",
    "hi": "hi-IN-SwaraNeural",
    "ml": "ml-IN-SobhanaNeural"
}


async def synthesize_speech(
    text: str,
    language: str = "en"
) -> bytes:

    if not text or not text.strip():
        raise ValueError("Speech text is empty")

    voice = VOICE_MAP.get(
        language,
        VOICE_MAP["en"]
    )

    async def generate_audio():

        communicator = edge_tts.Communicate(
            text=text,
            voice=voice,
            rate="+0%",
            volume="+0%"
        )

        audio_chunks = []

        async for chunk in communicator.stream():

            if chunk["type"] == "audio":
                audio_chunks.append(chunk["data"])

        audio = b"".join(audio_chunks)

        if not audio:
            raise RuntimeError(
                "Speech generation returned no audio"
            )

        return audio

    return await asyncio.wait_for(
        generate_audio(),
        timeout=25
    )