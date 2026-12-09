import pygame
from PIL import Image, ImageFilter


class NowPlayingDisplay:
    def __init__(self, width: int = 720, height: int = 720, fullscreen: bool = False):
        pygame.init()
        flags = pygame.FULLSCREEN if fullscreen else 0
        self.screen = pygame.display.set_mode((width, height), flags)
        pygame.display.set_caption("Vinyl Now Playing")
        self.width = width
        self.height = height

        self.font_title = pygame.font.SysFont("sans", 34, bold=True)
        self.font_artist = pygame.font.SysFont("sans", 24)
        self.font_status = pygame.font.SysFont("sans", 18)

        self.bg_surface = None
        self.art_surface = None
        self.title = "Waiting for Vinyl..."
        self.artist = "Play a record on the Dual 731 Q"
        self.status = "IDLE"

    def update_track(self, title: str, artist: str, pil_image: Image.Image | None):
        self.title = title
        self.artist = artist

        if pil_image:
            # 1. Create blurred full-bleed background
            bg_pil = pil_image.resize((self.width, self.height)).filter(ImageFilter.GaussianBlur(25))
            # Darken background slightly for text readability
            bg_pil = Image.eval(bg_pil, lambda px: int(px * 0.45))
            self.bg_surface = pygame.image.fromstring(bg_pil.tobytes(), bg_pil.size, "RGB")

            # 2. Create crisp center album art
            art_size = int(self.width * 0.62)
            art_pil = pil_image.resize((art_size, art_size), Image.Resampling.LANCZOS)
            self.art_surface = pygame.image.fromstring(art_pil.tobytes(), art_pil.size, "RGB")

    def set_status(self, status: str):
        self.status = status

    def render(self):
        if self.bg_surface:
            self.screen.blit(self.bg_surface, (0, 0))
        else:
            self.screen.fill((18, 18, 22))

        # Draw Album Art centered in upper portion
        if self.art_surface:
            art_rect = self.art_surface.get_rect(center=(self.width // 2, int(self.height * 0.42)))
            self.screen.blit(self.art_surface, art_rect)

        # Draw Title & Artist
        title_surf = self.font_title.render(self.title[:35], True, (255, 255, 255))
        artist_surf = self.font_artist.render(self.artist[:45], True, (200, 200, 210))
        status_surf = self.font_status.render(f"● {self.status}", True, (130, 220, 150))

        self.screen.blit(title_surf, title_surf.get_rect(center=(self.width // 2, int(self.height * 0.81))))
        self.screen.blit(artist_surf, artist_surf.get_rect(center=(self.width // 2, int(self.height * 0.87))))
        self.screen.blit(status_surf, (20, 20))

        pygame.display.flip()