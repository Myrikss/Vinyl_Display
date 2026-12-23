import pygame
from PIL import Image, ImageDraw, ImageFilter, ImageStat


class NowPlayingDisplay:
    def __init__(self, width: int = 720, height: int = 720, fullscreen: bool = False):
        pygame.init()
        flags = pygame.FULLSCREEN if fullscreen else 0
        self.screen = pygame.display.set_mode((width, height), flags)
        pygame.display.set_caption("Vinyl Now Playing")
        self.width = width
        self.height = height

        self.font_title = pygame.font.SysFont("georgia,timesnewroman,dejavuserif", 24, bold=True)
        self.font_artist = pygame.font.SysFont("helveticaneue,arial,dejavusans", 12, bold=True)
        self.font_info_icon = pygame.font.SysFont("georgia,timesnewroman,dejavuserif", 13, bold=True)
        self.font_info_label = pygame.font.SysFont("helveticaneue,arial,dejavusans", 11, bold=True)
        self.font_info_value = pygame.font.SysFont("georgia,timesnewroman,dejavuserif", 16)

        self.bg_surface: pygame.Surface | None = None
        self.cover_surface: pygame.Surface | None = None

        self.artwork_size = int(min(width, height) * 0.80)
        self.vinyl_base_surface = self._build_vinyl_surface(None)
        self.sheen_surface = self._build_static_sheen(self.artwork_size)

        # Top-right pill toggle switch (~40% of 64x34 -> 26x14, simple circle knob)
        toggle_w, toggle_h = 26, 14
        margin = 14
        self.toggle_rect = pygame.Rect(width - toggle_w - margin, margin, toggle_w, toggle_h)
        self.view_mode = "vinyl"  # "vinyl" (spinning disc) | "cover" (static album art)

        # Bottom-right info button (matching toggle scale)
        self.info_radius = 10
        self.info_center = (width - margin - self.info_radius, height - margin - self.info_radius)
        self.info_rect = pygame.Rect(
            self.info_center[0] - self.info_radius,
            self.info_center[1] - self.info_radius,
            self.info_radius * 2,
            self.info_radius * 2,
        )
        self.show_info = False
        self.track_info: dict[str, str | None] = {}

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
            if self.show_info:
                self.show_info = False
                return False
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.toggle_rect.collidepoint(event.pos):
                self.toggle_view_mode()
                return False
            if self.info_rect.collidepoint(event.pos):
                self.show_info = not self.show_info
                return False
            if self.show_info:
                self.show_info = False
                return False
        return False

    def _cover_tint_rgb(self, cover_pil: Image.Image | None) -> tuple[int, int, int]:
        """Extracts a muted accent color from the cover so grooves hold subtle color."""
        if not cover_pil:
            return (28, 28, 34)
        small = cover_pil.resize((32, 32), Image.Resampling.BILINEAR).convert("RGB")
        mean = ImageStat.Stat(small).mean
        r = int(16 + mean[0] * 0.22)
        g = int(16 + mean[1] * 0.22)
        b = int(19 + mean[2] * 0.22)
        return (min(r, 95), min(g, 95), min(b, 95))

    def _build_vinyl_surface(self, cover_pil: Image.Image | None) -> pygame.Surface:
        """Generates a vinyl disc with grooves, a balanced center label, and spindle hole."""
        size = self.artwork_size
        center = size // 2
        outer_radius = center - 4
        label_radius = int(outer_radius * 0.44)
        spindle_radius = int(outer_radius * 0.032)
        tint_r, tint_g, tint_b = self._cover_tint_rgb(cover_pil)

        disc = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(disc)

        draw.ellipse(
            (center - outer_radius, center - outer_radius, center + outer_radius, center + outer_radius),
            fill=(15, 15, 18, 255),
            outline=(tint_r + 24, tint_g + 24, tint_b + 26, 255),
            width=3,
        )

        for r in range(label_radius + 8, outer_radius - 6, 4):
            even = (r // 4) % 2 == 0
            rr = tint_r + (10 if even else 3)
            gg = tint_g + (10 if even else 3)
            bb = tint_b + (12 if even else 4)
            draw.ellipse(
                (center - r, center - r, center + r, center + r),
                outline=(min(rr, 120), min(gg, 120), min(bb, 120), 255),
                width=1,
            )

        runout_r = label_radius + 5
        draw.ellipse(
            (center - runout_r, center - runout_r, center + runout_r, center + runout_r),
            outline=(tint_r + 32, tint_g + 32, tint_b + 34, 255),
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
        spindle_radius = int(outer_radius * 0.032)

        sheen = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(sheen)

        bbox = (center - outer_radius, center - outer_radius, center + outer_radius, center + outer_radius)
        draw.pieslice(bbox, start=25, end=55, fill=(255, 255, 255, 20))
        draw.pieslice(bbox, start=205, end=235, fill=(255, 255, 255, 20))

        sheen = sheen.filter(ImageFilter.GaussianBlur(8))

        mask = Image.new("L", (size, size), 255)
        ImageDraw.Draw(mask).ellipse(
            (center - spindle_radius, center - spindle_radius, center + spindle_radius, center + spindle_radius),
            fill=0,
        )
        sheen.putalpha(Image.composite(sheen.split()[3], Image.new("L", (size, size), 0), mask))

        return pygame.image.fromstring(sheen.tobytes(), sheen.size, "RGBA").convert_alpha()

    def update_track(
        self,
        title: str,
        artist: str,
        cover_pil: Image.Image | None,
        info: dict[str, str | None] | None = None,
    ):
        self.title = title
        self.artist = artist
        self.track_info = info or {}
        self.is_spinning = True

        if cover_pil:
            bg_pil = cover_pil.resize((self.width, self.height)).filter(ImageFilter.GaussianBlur(32))
            bg_pil = Image.eval(bg_pil, lambda px: int(px * 0.42))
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

        knob_radius = max(3, radius - 2)
        knob_x = (
            self.toggle_rect.right - radius if is_vinyl else self.toggle_rect.left + radius
        )
        pygame.draw.circle(self.screen, knob_color, (knob_x, self.toggle_rect.centery), knob_radius)

    def _draw_info_button(self):
        active = self.show_info
        fill = (215, 202, 178) if active else (24, 24, 28)
        border = (248, 246, 240) if active else (185, 170, 140)
        text_color = (20, 20, 24) if active else (248, 246, 240)

        pygame.draw.circle(self.screen, fill, self.info_center, self.info_radius)
        pygame.draw.circle(self.screen, border, self.info_center, self.info_radius, width=1)

        glyph = self.font_info_icon.render("i", True, text_color)
        self.screen.blit(glyph, glyph.get_rect(center=(self.info_center[0], self.info_center[1] - 1)))

    def _draw_info_overlay(self):
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((10, 10, 13, 195))
        self.screen.blit(overlay, (0, 0))

        card_w = int(self.width * 0.78)
        card_h = int(self.height * 0.46)
        card = pygame.Rect(
            (self.width - card_w) // 2,
            (self.height - card_h) // 2,
            card_w,
            card_h,
        )
        pygame.draw.rect(self.screen, (22, 22, 26), card, border_radius=12)
        pygame.draw.rect(self.screen, (185, 170, 140), card, width=1, border_radius=12)

        rows = [
            ("TRACK", self.title),
            ("ARTIST", self.artist),
            ("ALBUM", self.track_info.get("album")),
            ("LABEL", self.track_info.get("label")),
            ("RELEASED", self.track_info.get("released")),
            ("GENRE", self.track_info.get("genre")),
        ]

        y = card.top + 28
        for label, value in rows:
            if not value:
                continue
            lbl_surf = self.font_info_label.render(label, True, (185, 170, 140))
            val_surf = self.font_info_value.render(self._truncate(str(value), 36), True, (248, 246, 240))
            self.screen.blit(lbl_surf, (card.left + 26, y))
            self.screen.blit(val_surf, (card.left + 26, y + 15))
            y += 52
            if y > card.bottom - 38:
                break

    def render(self):
        if self.bg_surface:
            self.screen.blit(self.bg_surface, (0, 0))
        else:
            self.screen.fill((14, 14, 17))

        center_pos = (self.width // 2, int(self.height * 0.45))

        if self.view_mode == "cover" and self.cover_surface:
            rect = self.cover_surface.get_rect(center=center_pos)
            self.screen.blit(self.cover_surface, rect)
        else:
            shadow_radius = self.artwork_size // 2
            pygame.draw.circle(self.screen, (8, 8, 10), (center_pos[0], center_pos[1] + 8), shadow_radius)

            rotated = pygame.transform.rotozoom(self.vinyl_base_surface, self.angle, 1.0)
            self.screen.blit(rotated, rotated.get_rect(center=center_pos))

            sheen_rect = self.sheen_surface.get_rect(center=center_pos)
            self.screen.blit(self.sheen_surface, sheen_rect)

        clean_title = self._truncate(self.title, 34)
        clean_artist = self._wide_track(self._truncate(self.artist, 34))

        title_surf = self.font_title.render(clean_title, True, (248, 246, 240))
        title_shadow = self.font_title.render(clean_title, True, (10, 10, 12))
        title_pos = (self.width // 2, int(self.height * 0.875))
        self.screen.blit(title_shadow, title_shadow.get_rect(center=(title_pos[0], title_pos[1] + 2)))
        self.screen.blit(title_surf, title_surf.get_rect(center=title_pos))

        line_y = int(self.height * 0.918)
        pygame.draw.line(self.screen, (185, 170, 140), (self.width // 2 - 32, line_y), (self.width // 2 + 32, line_y), 1)

        artist_surf = self.font_artist.render(clean_artist, True, (215, 202, 178))
        artist_shadow = self.font_artist.render(clean_artist, True, (10, 10, 12))
        artist_pos = (self.width // 2, int(self.height * 0.958))
        self.screen.blit(artist_shadow, artist_shadow.get_rect(center=(artist_pos[0], artist_pos[1] + 2)))
        self.screen.blit(artist_surf, artist_surf.get_rect(center=artist_pos))

        self._draw_toggle_button()
        self._draw_info_button()

        if self.show_info:
            self._draw_info_overlay()

        pygame.display.flip()