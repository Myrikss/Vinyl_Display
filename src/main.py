import asyncio
import pygame
from src.audio import is_audio_playing, list_audio_devices, record_clip
from src.display import NowPlayingDisplay
from src.recognizer import MusicRecognizer

# Set to None to use default PC mic, or an integer ID from list_audio_devices()
AUDIO_DEVICE_ID = None
SILENCE_THRESHOLD = 0.01  # Lower if quiet; raise if room noise triggers false positives
POLL_INTERVAL = 12        # Seconds between recognition checks while music is playing


async def recognition_worker(display: NowPlayingDisplay, recognizer: MusicRecognizer):
    last_track_key = None

    while True:
        display.set_status("LISTENING FOR AUDIO...")
        # Run blocking audio check in a background thread
        playing = await asyncio.to_thread(
            is_audio_playing, SILENCE_THRESHOLD, 1.0, AUDIO_DEVICE_ID
        )

        if not playing:
            display.set_status("STANDBY (SILENCE)")
            await asyncio.sleep(2)
            continue

        display.set_status("SAMPLING TRACK (6s)...")
        wav_bytes = await asyncio.to_thread(record_clip, 6, AUDIO_DEVICE_ID)

        display.set_status("IDENTIFYING...")
        try:
            track = await recognizer.identify(wav_bytes)
            if track and track["key"] != last_track_key:
                last_track_key = track["key"]
                cover = await recognizer.fetch_cover_image(track["cover_url"])
                display.update_track(track["title"], track["artist"], cover)
                display.set_status("NOW PLAYING")
            elif track:
                display.set_status("NOW PLAYING")
            else:
                display.set_status("NO MATCH - RETRYING SOON")
        except Exception as e:
            print(f"Recognition error: {e}")
            display.set_status("API ERROR")

        await asyncio.sleep(POLL_INTERVAL)


async def main():
    list_audio_devices()
    display = NowPlayingDisplay(width=720, height=720, fullscreen=True)
    recognizer = MusicRecognizer()

    # Start background recognition loop
    worker_task = asyncio.create_task(recognition_worker(display, recognizer))

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        display.render()
        await asyncio.sleep(1 / 30)  # Maintain 30 FPS UI loop

    worker_task.cancel()
    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())