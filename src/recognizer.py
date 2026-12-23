import io
import aiohttp
from PIL import Image
from shazamio import Shazam


class MusicRecognizer:
    def __init__(self):
        self.shazam = Shazam()

    async def identify(self, wav_bytes: bytes) -> dict | None:
        result = await self.shazam.recognize(wav_bytes)
        track = result.get("track")
        if not track:
            return None

        images = track.get("images", {})
        cover_url = images.get("coverarthq") or images.get("coverart")

        album = None
        for section in track.get("sections", []):
            if section.get("type") == "SONG":
                for meta in section.get("metadata", []):
                    if meta.get("title") == "Album":
                        album = meta.get("text")
                        break

        return {
            "key": track.get("key"),
            "title": track.get("title", "Unknown Track"),
            "artist": track.get("subtitle", "Unknown Artist"),
            "album": album,
            "cover_url": cover_url,
        }

    @staticmethod
    async def fetch_cover_image(url: str | None) -> Image.Image | None:
        if not url:
            return None
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.read()
                    return Image.open(io.BytesIO(data)).convert("RGB")
        return None