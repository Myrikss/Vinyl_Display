import asyncio
import pygame
from src.audio import is_audio_playing, list_audio_devices, record_clip
from src.display import NowPlayingDisplay
from src.recognizer import MusicRecognizer

AUDIO_DEVICE_ID = None
SILENCE_THRESHOLD = 0.01
POLL_INTERVAL = 12


async def recognition_worker(display: NowPlayingDisplay, recognizer: MusicRecognizer):
    last_track_key = None

    while True:
        playing = await asyncio.to_thread(
            is_audio_playing, SILENCE_THRESHOLD, 1.0, AUDIO_DEVICE_ID
        )

        if not playing:
            display.set_spinning(False)
            await asyncio.sleep(2)
            continue

        display.set_spinning(True)
        wav_bytes = await asyncio.to_thread(record_clip, 6, AUDIO_DEVICE_ID)

        try:
            track = await recognizer.identify(wav_bytes)
            if track and track["key"] != last_track_key:
                last_track_key = track["key"]
                cover = await recognizer.fetch_cover_image(track["cover_url"])
                display.update_track(track["title"], track["artist"], cover)
        except Exception as e:
            print(f"Recognition error: {e}")

        await asyncio.sleep(POLL_INTERVAL)


async def main():
    list_audio_devices()
    display = NowPlayingDisplay(width=720, height=720, fullscreen=False)
    recognizer = MusicRecognizer()
    clock = pygame.time.Clock()

    worker_task = asyncio.create_task(recognition_worker(display, recognizer))

    running = True
    while running:
        dt = clock.tick(30) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        display.update(dt)
        display.render()
        await asyncio.sleep(0)

    worker_task.cancel()
    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())