import pytest
from unittest.mock import AsyncMock, patch
from src.recognizer import MusicRecognizer


@pytest.mark.asyncio
async def test_identify_track_success():
    recognizer = MusicRecognizer()
    mock_response = {
        "track": {
            "key": "12345",
            "title": "Money",
            "subtitle": "Pink Floyd",
            "images": {"coverarthq": "https://example.com/darkside.jpg"},
        }
    }

    with patch.object(recognizer.shazam, "recognize", new=AsyncMock(return_value=mock_response)):
        result = await recognizer.identify(b"fake_wav_bytes")

    assert result is not None
    assert result["title"] == "Money"
    assert result["artist"] == "Pink Floyd"
    assert result["cover_url"] == "https://example.com/darkside.jpg"