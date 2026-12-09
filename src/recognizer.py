import io
import aiohttp
from PIL import Image
from shazamio import Shazam


class MusicRecognizer:
    def __init__(self):
        self.shazam = Shazam()

    async def identify(self, wav_bytes: bytes) -> dict | None:
        """Sends WAV bytes to Shazam and returns normalized metadata."""
        result = await self.shazam.recognize(wav_bytes)
        track = result.get("track")
        if not track:
            return None

        images = track.get("images", {})
        cover_url = images.get("coverarthq") or images.get("coverart")

        return {
            "key": track.get("key"),
            "title": track.get("title", "Unknown Track"),
            "artist": track.get("subtitle", "Unknown Artist"),
            "cover_url": cover_url,
        }

    @staticmethod
    async def fetch_cover_image(url: str) -> Image.Image | None:
        """Downloads album artwork asynchronously."""
        if not url:
            return None
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.read()
                    return Image.open(io.BytesIO(data)).convert("RGB")
        return None