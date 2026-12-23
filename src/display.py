import pygame
from PIL import Image, ImageDraw, ImageFilter


class NowPlayingDisplay:
    def __init__(self, width: int = 720, height: int = 720, fullscreen: bool = False):
        pygame.init()
        flags = pygame.FULLSCREEN if fullscreen else 0
        self.screen = pygame.display.set_mode((width, height), flags)
        pygame.display.set_caption("Vinyl Now Playing")
        self.width = width
        self.height = height

        self.font_title = pygame.font.SysFont("georgia,timesnewroman,dejavuserif", 34, bold=True)
        self.font_artist = pygame.font.SysFont("helveticaneue,arial,dejavusans", 17, bold=True)

        self.bg_surface: pygame.Surface | None = None
        self.cover_surface: pygame.Surface | None = None

        self.artwork_size = int(min(width, height) * 0.62)
        self.vinyl_base_surface = self._build_vinyl_surface(None)
        self.sheen_surface = self._build_static_sheen(self.artwork_size)

        # Top-right pill toggle switch (simple circle knob, no checkmark/X)
        toggle_w, toggle_h = 64, 34
        self.toggle_rect = pygame.Rect(width - toggle_w - 18, 18, toggle_w, toggle_h)
        self.view_mode = "vinyl"  # "vinyl" (spinning disc) | "cover" (static album art)

        self.angle = 0.0
        self.is_spinning = False
        self.degrees_per_second = (33.333 * 360.0) / 60.0

        self.title = "Ready to Spin"
        self.artist = "DUAL CS 731 Q  •  YAMAHA A-400"

    def toggle_view_mode(self) -> str:
        self.view_mode = "cover" if self.view_mode == "vinyl" else "vinyl"
        return self.view_mode

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Returns True if the app should quit."""
        if event.type == pygame.QUIT:
            return True
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.toggle_rect.collidepoint(event.pos):
                self.toggle_view_mode()
        return False

    def _build_vinyl_surface(self, cover_pil: Image.Image | None) -> pygame.Surface:
        """Generates a vinyl disc with grooves, center label artwork, and spindle hole."""
        size = self.artwork_size
        center = size // 2
        outer_radius = center - 4
        label_radius = int(outer_radius * 0.38)
        spindle_radius = int(outer_radius * 0.035)

        disc = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(disc)

        draw.ellipse(
            (center - outer_radius, center - outer_radius, center + outer_radius, center + outer_radius),
            fill=(16, 16, 19, 255),
            outline=(38, 38, 44, 255),
            width=3,
        )

        for r in range(label_radius + 8, outer_radius - 6, 4):
            shade = 24 if (r // 4) % 2 == 0 else 19
            draw.ellipse(
                (center - r, center - r, center + r, center + r),
                outline=(shade, shade, shade + 3, 255),
                width=1,
            )

        runout_r = label_radius + 5
        draw.ellipse(
            (center - runout_r, center - runout_r, center + runout_r, center + runout_r),
            outline=(45, 45, 52, 255),
            width=2,
        )

        label_diameter = label_radius * 2
        if cover_pil:
            art = cover_pil.resize((label_diameter, label_diameter), Image.Resampling.LANCZOS).convert("RGBA")
        else:
            art = Image.new("RGBA", (label_diameter, label_diameter), (36, 38, 44, 255))

        mask = Image.new("L", (label_diameter, label_diameter), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, label_diameter, label_diameter), fill=255)
        disc.paste(art, (center - label_radius, center - label_radius), mask)

        draw.ellipse(
            (center - label_radius, center - label_radius, center + label_radius, center + label_radius),
            outline=(10, 10, 12, 255),
            width=2,
        )

        hole_mask = Image.new("L", (size, size), 255)
        ImageDraw.Draw(hole_mask).ellipse(
            (center - spindle_radius, center - spindle_radius, center + spindle_radius, center + spindle_radius),
            fill=0,
        )
        disc.putalpha(Image.composite(disc.split()[3], Image.new("L", (size, size), 0), hole_mask))

        return pygame.image.fromstring(disc.tobytes(), disc.size, "RGBA").convert_alpha()

    def _build_static_sheen(self, size: int) -> pygame.Surface:
        """Creates a stationary light-reflection overlay over the spinning grooves."""
        center = size // 2
        outer_radius = center - 4
        spindle_radius = int(outer_radius * 0.035)

        sheen = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(sheen)

        bbox = (center - outer_radius, center - outer_radius, center + outer_radius, center + outer_radius)
        draw.pieslice(bbox, start=25, end=55, fill=(255, 255, 255, 22))
        draw.pieslice(bbox, start=205, end=235, fill=(255, 255, 255, 22))

        sheen = sheen.filter(ImageFilter.GaussianBlur(8))

        mask = Image.new("L", (size, size), 255)
        ImageDraw.Draw(mask).ellipse(
            (center - spindle_radius, center - spindle_radius, center + spindle_radius, center + spindle_radius),
            fill=0,
        )
        sheen.putalpha(Image.composite(sheen.split()[3], Image.new("L", (size, size), 0), mask))

        return pygame.image.fromstring(sheen.tobytes(), sheen.size, "RGBA").convert_alpha()

    def update_track(self, title: str, artist: str, cover_pil: Image.Image | None):
        self.title = title
        self.artist = artist
        self.is_spinning = True

        if cover_pil:
            bg_pil = cover_pil.resize((self.width, self.height)).filter(ImageFilter.GaussianBlur(32))
            bg_pil = Image.eval(bg_pil, lambda px: int(px * 0.38))
            self.bg_surface = pygame.image.fromstring(bg_pil.tobytes(), bg_pil.size, "RGB").convert()

            cov = cover_pil.resize((self.artwork_size, self.artwork_size), Image.Resampling.LANCZOS).convert("RGB")
            self.cover_surface = pygame.image.fromstring(cov.tobytes(), cov.size, "RGB").convert()

            self.vinyl_base_surface = self._build_vinyl_surface(cover_pil)

    def set_spinning(self, spinning: bool):
        self.is_spinning = spinning

    def update(self, dt: float):
        if self.view_mode == "vinyl" and self.is_spinning:
            self.angle = (self.angle - self.degrees_per_second * dt) % 360.0

    @staticmethod
    def _truncate(text: str, max_len: int) -> str:
        return text if len(text) <= max_len else text[: max_len - 1].rstrip() + "…"

    @staticmethod
    def _wide_track(text: str) -> str:
        return " ".join(text.upper())

    def _draw_toggle_button(self):
        radius = self.toggle_rect.height // 2
        is_vinyl = self.view_mode == "vinyl"

        track_color = (215, 202, 178) if is_vinyl else (28, 28, 34)
        border_color = (248, 246, 240) if is_vinyl else (150, 142, 128)
        knob_color = (20, 20, 24) if is_vinyl else (248, 246, 240)

        pygame.draw.rect(self.screen, track_color, self.toggle_rect, border_radius=radius)
        pygame.draw.rect(self.screen, border_color, self.toggle_rect, width=1, border_radius=radius)

        knob_radius = radius - 4
        knob_x = (
            self.toggle_rect.right - radius if is_vinyl else self.toggle_rect.left + radius
        )
        pygame.draw.circle(self.screen, knob_color, (knob_x, self.toggle_rect.centery), knob_radius)

    def render(self):
        if self.bg_surface:
            self.screen.blit(self.bg_surface, (0, 0))
        else:
            self.screen.fill((14, 14, 17))

        center_pos = (self.width // 2, int(self.height * 0.40))

        if self.view_mode == "cover" and self.cover_surface:
            rect = self.cover_surface.get_rect(center=center_pos)
            self.screen.blit(self.cover_surface, rect)
        else:
            shadow_radius = self.artwork_size // 2
            pygame.draw.circle(self.screen, (8, 8, 10), (center_pos[0], center_pos[1] + 10), shadow_radius)

            rotated = pygame.transform.rotozoom(self.vinyl_base_surface, self.angle, 1.0)
            self.screen.blit(rotated, rotated.get_rect(center=center_pos))

            sheen_rect = self.sheen_surface.get_rect(center=center_pos)
            self.screen.blit(self.sheen_surface, sheen_rect)

        clean_title = self._truncate(self.title, 30)
        clean_artist = self._wide_track(self._truncate(self.artist, 28))

        title_surf = self.font_title.render(clean_title, True, (248, 246, 240))
        title_shadow = self.font_title.render(clean_title, True, (10, 10, 12))
        title_pos = (self.width // 2, int(self.height * 0.79))
        self.screen.blit(title_shadow, title_shadow.get_rect(center=(title_pos[0], title_pos[1] + 2)))
        self.screen.blit(title_surf, title_surf.get_rect(center=title_pos))

        line_y = int(self.height * 0.845)
        pygame.draw.line(self.screen, (185, 170, 140), (self.width // 2 - 36, line_y), (self.width // 2 + 36, line_y), 1)

        artist_surf = self.font_artist.render(clean_artist, True, (215, 202, 178))
        artist_shadow = self.font_artist.render(clean_artist, True, (10, 10, 12))
        artist_pos = (self.width // 2, int(self.height * 0.89))
        self.screen.blit(artist_shadow, artist_shadow.get_rect(center=(artist_pos[0], artist_pos[1] + 2)))
        self.screen.blit(artist_surf, artist_surf.get_rect(center=artist_pos))

        self._draw_toggle_button()
        pygame.display.flip()