import pygame
from PIL import Image, ImageDraw, ImageFilter


class NowPlayingDisplay:
    def __init__(self, width: int = 720, height: int = 720, fullscreen: bool = True):
        pygame.init()
        flags = pygame.FULLSCREEN if fullscreen else 0
        self.screen = pygame.display.set_mode((width, height), flags)
        pygame.display.set_caption("Vinyl Now Playing")
        self.width = width
        self.height = height

        # Editorial font pairing: Classic Serif for Song Title + Wide-Tracked Sans for Artist
        self.font_title = pygame.font.SysFont("georgia,timesnewroman,dejavuserif", 34, bold=True)
        self.font_artist = pygame.font.SysFont("helveticaneue,arial,dejavusans", 17, bold=True)

        self.bg_surface = None
        self.vinyl_size = int(min(width, height) * 0.62)
        self.vinyl_base_surface = self._build_vinyl_surface(None)
        self.sheen_surface = self._build_static_sheen(self.vinyl_size)

        self.angle = 0.0
        self.is_spinning = False
        # 33 1/3 RPM = 200 degrees per second
        self.degrees_per_second = (33.333 * 360.0) / 60.0

        self.title = "Ready to Spin"
        self.artist = "DUAL CS 731 Q  •  YAMAHA A-400"

    def _build_vinyl_surface(self, cover_pil: Image.Image | None) -> pygame.Surface:
        """Generates a crisp vinyl disc with grooves and a circular album-art center label."""
        size = self.vinyl_size
        center = size // 2
        outer_radius = center - 4
        label_radius = int(outer_radius * 0.38)
        spindle_radius = int(outer_radius * 0.035)

        disc = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(disc)

        # 1. Outer vinyl disc base
        draw.ellipse(
            (center - outer_radius, center - outer_radius, center + outer_radius, center + outer_radius),
            fill=(16, 16, 19, 255),
            outline=(38, 38, 44, 255),
            width=3,
        )

        # 2. Concentric micro-grooves
        for r in range(label_radius + 8, outer_radius - 6, 4):
            shade = 24 if (r // 4) % 2 == 0 else 19
            draw.ellipse(
                (center - r, center - r, center + r, center + r),
                outline=(shade, shade, shade + 3, 255),
                width=1,
            )

        # 3. Run-out groove ring near the label
        runout_r = label_radius + 5
        draw.ellipse(
            (center - runout_r, center - runout_r, center + runout_r, center + runout_r),
            outline=(45, 45, 52, 255),
            width=2,
        )

        # 4. Circular center label (Album Art or dark fallback)
        label_diameter = label_radius * 2
        if cover_pil:
            art = cover_pil.resize((label_diameter, label_diameter), Image.Resampling.LANCZOS).convert("RGBA")
        else:
            art = Image.new("RGBA", (label_diameter, label_diameter), (36, 38, 44, 255))

        mask = Image.new("L", (label_diameter, label_diameter), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, label_diameter, label_diameter), fill=255)
        disc.paste(art, (center - label_radius, center - label_radius), mask)

        # Subtle border around the paper label
        draw.ellipse(
            (center - label_radius, center - label_radius, center + label_radius, center + label_radius),
            outline=(10, 10, 12, 255),
            width=2,
        )

        # 5. Center spindle hole
        hole_mask = Image.new("L", (size, size), 255)
        ImageDraw.Draw(hole_mask).ellipse(
            (center - spindle_radius, center - spindle_radius, center + spindle_radius, center + spindle_radius),
            fill=0,
        )
        disc.putalpha(Image.composite(disc.split()[3], Image.new("L", (size, size), 0), hole_mask))

        return pygame.image.fromstring(disc.tobytes(), disc.size, "RGBA").convert_alpha()

    def _build_static_sheen(self, size: int) -> pygame.Surface:
        """Creates a stationary light-reflection overlay so the vinyl looks glossy while spinning."""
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

    @staticmethod
    def _truncate(text: str, max_len: int) -> str:
        return text if len(text) <= max_len else text[: max_len - 1].rstrip() + "…"

    @staticmethod
    def _wide_track(text: str) -> str:
        """Adds subtle letter spacing to uppercase artist names for a vinyl-sleeve aesthetic."""
        return " ".join(text.upper())

    def update_track(self, title: str, artist: str, pil_image: Image.Image | None):
        self.title = title
        self.artist = artist
        self.is_spinning = True

        if pil_image:
            bg_pil = pil_image.resize((self.width, self.height)).filter(ImageFilter.GaussianBlur(32))
            bg_pil = Image.eval(bg_pil, lambda px: int(px * 0.38))
            self.bg_surface = pygame.image.fromstring(bg_pil.tobytes(), bg_pil.size, "RGB").convert()
            self.vinyl_base_surface = self._build_vinyl_surface(pil_image)

    def set_spinning(self, spinning: bool):
        self.is_spinning = spinning

    def update(self, dt: float):
        if self.is_spinning:
            self.angle = (self.angle - self.degrees_per_second * dt) % 360.0

    def _draw_centered_text_with_shadow(self, surface: pygame.Surface, center_pos: tuple[int, int], shadow_surf: pygame.Surface):
        shadow_rect = shadow_surf.get_rect(center=(center_pos[0], center_pos[1] + 2))
        text_rect = surface.get_rect(center=center_pos)
        self.screen.blit(shadow_surf, shadow_rect)
        self.screen.blit(surface, text_rect)

    def render(self):
        # 1. Atmospheric Background
        if self.bg_surface:
            self.screen.blit(self.bg_surface, (0, 0))
        else:
            self.screen.fill((14, 14, 17))

        # Slightly higher center so typography has generous breathing room below
        vinyl_center = (self.width // 2, int(self.height * 0.40))

        # 2. Soft Drop Shadow behind the vinyl
        shadow_radius = self.vinyl_size // 2
        pygame.draw.circle(self.screen, (8, 8, 10), (vinyl_center[0], vinyl_center[1] + 10), shadow_radius)

        # 3. Rotating Vinyl Disc
        rotated_vinyl = pygame.transform.rotozoom(self.vinyl_base_surface, self.angle, 1.0)
        vinyl_rect = rotated_vinyl.get_rect(center=vinyl_center)
        self.screen.blit(rotated_vinyl, vinyl_rect)

        # 4. Stationary Specular Sheen
        sheen_rect = self.sheen_surface.get_rect(center=vinyl_center)
        self.screen.blit(self.sheen_surface, sheen_rect)

        # 5. Stylized Editorial Typography
        clean_title = self._truncate(self.title, 30)
        clean_artist = self._wide_track(self._truncate(self.artist, 28))

        # Song Title (Warm Ivory Serif)
        title_surf = self.font_title.render(clean_title, True, (248, 246, 240))
        title_shadow = self.font_title.render(clean_title, True, (10, 10, 12))
        self._draw_centered_text_with_shadow(title_surf, (self.width // 2, int(self.height * 0.79)), title_shadow)

        # Minimalist Hairline Divider
        line_y = int(self.height * 0.845)
        line_half_w = 36
        pygame.draw.line(
            self.screen,
            (185, 170, 140),
            (self.width // 2 - line_half_w, line_y),
            (self.width // 2 + line_half_w, line_y),
            1,
        )

        # Artist Name (Wide-Tracked Warm Champagne Sans-Serif)
        artist_surf = self.font_artist.render(clean_artist, True, (215, 202, 178))
        artist_shadow = self.font_artist.render(clean_artist, True, (10, 10, 12))
        self._draw_centered_text_with_shadow(artist_surf, (self.width // 2, int(self.height * 0.89)), artist_shadow)

        pygame.display.flip()