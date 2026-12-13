"""Character visual identity — consistent per-creator look (roadmap Sprint 5.2).

Deterministic flat-design portrait renderer: same identity always produces the
same character, different identities produce visibly different characters.
No external image services (offline-first, no keys in repo).
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column

from ..core.database import Base

IDENTITY_VERSION = "identity-v1"
CARD_RENDERER_VERSION = "identity-card-v3"  # faces + farmer/Alex art pass (Sprint 26.4)

# Per-creator neural voice casting (Sprint 26.3). "piper:<name>" selects a
# local Piper model under media/voices/piper/ (offline neural TTS). The
# "edge:" prefix (edge-tts neural voices) is still supported by the
# synthesizer dispatch, but Microsoft's speech endpoint 403s from this
# network, so Piper is the working default. Alex.exe deliberately keeps
# Alan's flat, measured delivery — monotone-adjacent suits the character,
# but human instead of robotic.
DEFAULT_VOICES: dict[str, str] = {
    "hank": "piper:en_US-ryan-medium",
    "alex-exe": "piper:en_GB-alan-medium",
    "willow": "piper:en_US-amy-medium",
    "crash": "piper:en_US-joe-medium",
    "jessica": "piper:en_US-kristin-medium",
}


def voice_for_creator_slug(slug: str) -> str | None:
    """Default render voice for a creator slug (None -> engine default)."""
    return DEFAULT_VOICES.get(slug)

WIDTH, HEIGHT = 1080, 1920
FONT_PATH = r"C:\Windows\Fonts\arial.ttf"

_HEX = re.compile(r"^#?[0-9a-fA-F]{6}$")

PALETTE_KEYS = (
    "bg_top",
    "bg_bottom",
    "skin",
    "shirt",
    "hair",
    "accent",
    "text",
)

DEFAULT_IDENTITIES: dict[str, dict] = {
    "hank": {
        "display_name": "Hank",
        "palette": {
            "bg_top": "#2b3a1e",
            "bg_bottom": "#141a0d",
            "skin": "#c99b6a",
            "shirt": "#4a5d3a",
            "hair": "#6b4a2f",
            "accent": "#d8a03c",
            "text": "#f5f1e4",
        },
        "accessories": ["cap", "beard"],
        "props": ["gear"],
        "style": "rugged, weathered, workwear",
    },
    "willow": {
        "display_name": "Willow",
        "palette": {
            "bg_top": "#1e3320",
            "bg_bottom": "#0c140d",
            "skin": "#b98a5e",
            "shirt": "#3f6b3a",
            "hair": "#3a2a1a",
            "accent": "#e0784a",
            "text": "#eef3e2",
        },
        "accessories": ["flower"],
        "props": ["mug"],
        "style": "earthy, handmade, garden-worn",
    },
    "crash": {
        "display_name": "Crash",
        "palette": {
            "bg_top": "#33153d",
            "bg_bottom": "#12060f",
            "skin": "#d9a06f",
            "shirt": "#c2410c",
            "hair": "#111111",
            "accent": "#facc15",
            "text": "#fdf3e3",
        },
        "accessories": ["mohawk"],
        "props": ["hammer"],
        "style": "loud, scorched, safety-orange",
    },
    "jessica": {
        "display_name": "Jessica",
        "palette": {
            "bg_top": "#1c1030",
            "bg_bottom": "#0a0616",
            "skin": "#c68e5f",
            "shirt": "#6d28d9",
            "hair": "#17131f",
            "accent": "#f472b6",
            "text": "#f3ecff",
        },
        "accessories": ["headphones"],
        "props": ["controller"],
        "style": "cozy, neon-lit, battlestation",
    },
    "alex-exe": {
        "display_name": "Alex.exe",
        "palette": {
            "bg_top": "#101a2e",
            "bg_bottom": "#070b16",
            "skin": "#cfd8e8",
            "shirt": "#22314f",
            "hair": "#1b2436",
            "accent": "#36e0d8",
            "text": "#e8f6ff",
        },
        "accessories": ["visor", "headset"],
        "props": ["terminal"],
        "style": "sleek, glossy, synthetic",
    },
}


def _normalize_hex(value: str) -> str:
    if not _HEX.match(value or ""):
        raise ValueError(f"invalid hex color: {value!r}")
    return "#" + value.lstrip("#").lower()


class CharacterIdentity(Base):
    __tablename__ = "character_identities"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    creator_id: Mapped[int] = mapped_column(
        ForeignKey("creators.id"), index=True, unique=True, nullable=False
    )
    display_name: Mapped[str] = mapped_column(String(120), default="")
    palette_json: Mapped[dict] = mapped_column(JSON, default=dict)
    accessories: Mapped[list[str]] = mapped_column(JSON, default=list)
    props: Mapped[list[str]] = mapped_column(JSON, default=list)
    style: Mapped[str] = mapped_column(Text, default="")
    version: Mapped[str] = mapped_column(String(32), default=IDENTITY_VERSION)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    @property
    def palette(self) -> dict:
        stored = self.palette_json or {}
        return {k: _normalize_hex(v) for k, v in stored.items() if k in PALETTE_KEYS}


def validate_palette(palette: dict) -> dict:
    cleaned = {}
    for key, value in (palette or {}).items():
        if key not in PALETTE_KEYS:
            raise ValueError(f"unknown palette key: {key}")
        cleaned[key] = _normalize_hex(value)
    if not cleaned:
        raise ValueError("palette must set at least one color")
    return cleaned


def identity_for_creator(db, creator) -> CharacterIdentity:
    """Return the identity, creating the default for known slugs on demand."""
    ident = (
        db.query(CharacterIdentity)
        .filter(CharacterIdentity.creator_id == creator.id)
        .one_or_none()
    )
    if ident is None:
        default = DEFAULT_IDENTITIES.get(creator.slug)
        if default is None:
            raise ValueError(f"no default identity for creator slug: {creator.slug}")
        ident = CharacterIdentity(
            creator_id=creator.id,
            display_name=default["display_name"],
            palette_json=default["palette"],
            accessories=list(default["accessories"]),
            props=list(default["props"]),
            style=default["style"],
            version=IDENTITY_VERSION,
        )
        db.add(ident)
        db.commit()
        db.refresh(ident)
    return ident


def _font(size: int):
    try:
        from PIL import ImageFont as _F

        return _F.truetype(FONT_PATH, size)
    except OSError:
        from PIL import ImageFont as _F

        return _F.load_default()


def _gradient(top: tuple, bottom: tuple) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), top)
    draw = ImageDraw.Draw(img)
    for y in range(HEIGHT):
        t = y / HEIGHT
        draw.line([(0, y), (WIDTH, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return img


def _hex_rgb(value: str) -> tuple:
    v = value.lstrip("#")
    return tuple(int(v[i : i + 2], 16) for i in (0, 2, 4))


def _rounded(draw: ImageDraw.ImageDraw, box, radius, fill) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill)


def _draw_accessory_cap(draw, palette, cx, cy, scale):
    w, h = int(210 * scale), int(70 * scale)
    hair = _hex_rgb(palette["hair"])
    accent = _hex_rgb(palette["accent"])
    _rounded(draw, [cx - w, cy - h, cx + w, cy + int(h * 0.6)], 30, accent)
    draw.rectangle([cx - w, cy + int(h * 0.1), cx + w, cy + int(h * 0.45)], fill=accent)


def _draw_beard(draw, palette, cx, cy, scale):
    hair = _hex_rgb(palette["hair"])
    _rounded(draw, [cx - int(95 * scale), cy, cx + int(95 * scale), cy + int(150 * scale)], 70, hair)


def _draw_visor(draw, palette, cx, cy, scale):
    accent = _hex_rgb(palette["accent"])
    _rounded(draw, [cx - int(150 * scale), cy - int(45 * scale), cx + int(150 * scale), cy + int(35 * scale)], 40, accent)


def _draw_headset(draw, palette, cx, cy, scale):
    accent = _hex_rgb(palette["accent"])
    draw.arc([cx - int(160 * scale), cy - int(200 * scale), cx + int(160 * scale), cy + int(80 * scale)], 180, 360, fill=accent, width=int(16 * scale))
    draw.line([(cx + int(150 * scale), cy - int(60 * scale)), (cx + int(190 * scale), cy + int(40 * scale))], fill=accent, width=int(14 * scale))
    _rounded(draw, [cx + int(178 * scale), cy + int(30 * scale), cx + int(206 * scale), cy + int(60 * scale)], 12, accent)


def _draw_flower(draw, palette, cx, cy, scale):
    """Flower crown arc across the hairline."""
    accent = _hex_rgb(palette["accent"])
    text = _hex_rgb(palette["text"])
    for i, dx in enumerate(range(-150, 170, 50)):
        x = cx + int(dx * scale)
        y = cy + int((abs(dx) // 50) * 12 * scale)
        r = int(26 * scale)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=accent if i % 2 == 0 else text)


def _draw_prop_gear(draw, palette, x, y, r):
    accent = _hex_rgb(palette["accent"])
    draw.ellipse([x - r, y - r, x + r, y + r], outline=accent, width=int(r * 0.28))


def _draw_prop_terminal(draw, palette, x, y, w, h):
    accent = _hex_rgb(palette["accent"])
    _rounded(draw, [x, y, x + w, y + h], 18, accent)
    draw.rectangle([x + int(w * 0.12), y + int(h * 0.2), x + int(w * 0.55), y + int(h * 0.3)], fill=(10, 12, 20))


def _draw_mohawk(draw, palette, cx, cy, scale):
    """Spiky mohawk strip along the crown."""
    accent = _hex_rgb(palette["accent"])
    hair = _hex_rgb(palette["hair"])
    base_y = cy + int(40 * scale)
    for i, dx in enumerate(range(-120, 140, 40)):
        x = cx + int(dx * scale)
        h = int((120 - abs(dx) // 2) * scale)
        color = accent if i % 2 == 0 else hair
        draw.polygon([(x - int(22 * scale), base_y), (x + int(22 * scale), base_y), (x, base_y - h)], fill=color)


def _draw_prop_mug(draw, palette, x, y, w, h):
    accent = _hex_rgb(palette["accent"])
    _rounded(draw, [x, y, x + w, y + h], 16, accent)
    draw.arc([x + w - 10, y + int(h * 0.2), x + w + 50, y + int(h * 0.75)], 270, 90, fill=accent, width=12)


def _draw_headphones(draw, palette, cx, cy, scale):
    """Over-ear headphones: band arc plus two ear cups, no mic boom."""
    accent = _hex_rgb(palette["accent"])
    hair = _hex_rgb(palette["hair"])
    draw.arc(
        [cx - int(175 * scale), cy - int(190 * scale), cx + int(175 * scale), cy + int(100 * scale)],
        180, 360, fill=hair, width=int(26 * scale),
    )
    _rounded(draw, [cx - int(215 * scale), cy - int(70 * scale), cx - int(140 * scale), cy + int(70 * scale)], 30, accent)
    _rounded(draw, [cx + int(140 * scale), cy - int(70 * scale), cx + int(215 * scale), cy + int(70 * scale)], 30, accent)


def _draw_prop_controller(draw, palette, x, y, scale):
    """Game controller: rounded body, d-pad cross, two buttons."""
    accent = _hex_rgb(palette["accent"])
    text = _hex_rgb(palette["text"])
    _rounded(
        draw,
        [x, y, x + int(220 * scale), y + int(120 * scale)],
        34,
        accent,
    )
    cx, cy = x + int(50 * scale), y + int(60 * scale)
    draw.rectangle([cx - int(28 * scale), cy - int(9 * scale), cx + int(28 * scale), cy + int(9 * scale)], fill=text)
    draw.rectangle([cx - int(9 * scale), cy - int(28 * scale), cx + int(9 * scale), cy + int(28 * scale)], fill=text)
    for bx in (x + int(150 * scale), x + int(185 * scale)):
        draw.ellipse([bx - int(13 * scale), cy - int(13 * scale), bx + int(13 * scale), cy + int(13 * scale)], fill=text)


def _draw_prop_hammer(draw, palette, x, y, scale):
    """Sledgehammer leaning in the corner."""    """Sledgehammer leaning in the corner."""
    accent = _hex_rgb(palette["accent"])
    hair = _hex_rgb(palette["hair"])
    draw.line(
        [(x, y), (x + int(60 * scale), y + int(220 * scale))],
        fill=hair,
        width=int(22 * scale),
    )
    _rounded(
        draw,
        [x - int(70 * scale), y - int(50 * scale), x + int(110 * scale), y + int(30 * scale)],
        14,
        accent,
    )


def _draw_face(draw, palette, cx, cy, r):
    """Simple human features (identity-card-v3): brows, eyes, nose, smile."""
    dark = (38, 34, 30)
    skin = _hex_rgb(palette["skin"])
    shade = tuple(int(c * 0.82) for c in skin)
    for dx in (-0.36, 0.36):
        ex = cx + int(dx * r)
        _rounded(
            draw,
            [ex - int(0.13 * r), cy - int(0.24 * r), ex + int(0.13 * r), cy - int(0.17 * r)],
            8,
            dark,
        )
        draw.ellipse(
            [ex - int(0.085 * r), cy - int(0.12 * r), ex + int(0.085 * r), cy + int(0.08 * r)],
            fill=dark,
        )
    draw.polygon(
        [
            (cx, cy + int(0.08 * r)),
            (cx - int(0.07 * r), cy + int(0.27 * r)),
            (cx + int(0.07 * r), cy + int(0.27 * r)),
        ],
        fill=shade,
    )
    draw.arc(
        [cx - int(0.24 * r), cy + int(0.28 * r), cx + int(0.24 * r), cy + int(0.56 * r)],
        start=20,
        end=160,
        fill=dark,
        width=max(3, int(0.035 * r)),
    )


def _draw_hair(draw, palette, cx, cy, r, long: bool = False):
    """Hair dome with a curved hairline; optional long side panels."""
    hair = _hex_rgb(palette["hair"])
    skin = _hex_rgb(palette["skin"])
    draw.pieslice([cx - r, cy - r, cx + r, cy + r], start=180, end=360, fill=hair)
    # forehead repaint gives the hairline its curve back
    draw.ellipse(
        [cx - int(0.80 * r), cy - int(0.30 * r), cx + int(0.80 * r), cy + int(0.28 * r)],
        fill=skin,
    )
    if long:
        for sgn in (-1, 1):
            x0 = cx - r if sgn < 0 else cx + int(0.66 * r)
            x1 = cx - int(0.66 * r) if sgn < 0 else cx + r
            _rounded(draw, [x0, cy - int(0.15 * r), x1, cy + int(1.20 * r)], 40, hair)


def _draw_straw_hat(draw, palette, cx, cy, r):
    """Wide-brim farmer's straw hat (replaces the generic cap, identity-card-v3)."""
    straw = (217, 180, 89)
    band = (101, 74, 47)
    draw.ellipse(
        [cx - int(1.50 * r), cy - int(0.98 * r), cx + int(1.50 * r), cy - int(0.58 * r)],
        fill=straw,
    )
    draw.pieslice(
        [cx - int(0.68 * r), cy - int(1.38 * r), cx + int(0.68 * r), cy - int(0.38 * r)],
        start=180,
        end=360,
        fill=straw,
    )
    draw.rectangle(
        [cx - int(0.68 * r), cy - int(0.74 * r), cx + int(0.68 * r), cy - int(0.60 * r)],
        fill=band,
    )


def _draw_glasses(draw, palette, cx, cy, r):
    """Smart glasses over the eyes (humanizes Alex.exe vs the old visor bar)."""
    accent = _hex_rgb(palette["accent"])
    width = max(4, int(0.03 * r))
    y0 = cy - int(0.22 * r)
    y1 = y0 + int(0.32 * r)
    for box in (
        [cx - int(0.56 * r), y0, cx - int(0.10 * r), y1],
        [cx + int(0.10 * r), y0, cx + int(0.56 * r), y1],
    ):
        draw.rounded_rectangle(box, radius=int(0.08 * r), outline=accent, width=width)
    draw.line(
        [cx - int(0.10 * r), y0 + int(0.09 * r), cx + int(0.10 * r), y0 + int(0.09 * r)],
        fill=accent,
        width=width,
    )


def render_portrait(identity: CharacterIdentity, path: Path) -> Path:
    """Deterministic portrait bust for this identity (no layout text)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    palette = identity.palette
    img = _gradient(_hex_rgb(palette["bg_top"]), _hex_rgb(palette["bg_bottom"]))
    draw = ImageDraw.Draw(img)

    skin = _hex_rgb(palette["skin"])
    shirt = _hex_rgb(palette["shirt"])
    hair = _hex_rgb(palette["hair"])
    accent = _hex_rgb(palette["accent"])

    cx = WIDTH // 2
    head_cy = 620
    r = 250
    accessories = set(identity.accessories or [])
    # torso / shoulders (+ denim overalls bib/straps for the farmer look)
    _rounded(draw, [cx - 520, head_cy + 320, cx + 520, 1750], 220, shirt)
    draw.ellipse([cx - r - 40, head_cy + 260, cx + r + 40, head_cy + 420], fill=shirt)
    if "cap" in accessories:
        denim = (64, 89, 125)
        draw.rectangle(
            [cx - int(0.34 * r), head_cy + int(1.45 * r), cx + int(0.34 * r), head_cy + int(2.60 * r)],
            fill=denim,
        )
        for sgn in (-1, 1):
            draw.rectangle(
                [
                    cx + sgn * int(0.28 * r) - int(0.09 * r),
                    head_cy + int(1.28 * r),
                    cx + sgn * int(0.28 * r) + int(0.09 * r),
                    head_cy + int(1.45 * r),
                ],
                fill=denim,
            )
    # head, hair, beard, face
    draw.ellipse([cx - r, head_cy - r, cx + r, head_cy + r], fill=skin)
    _draw_hair(draw, palette, cx, head_cy, r, long="flower" in accessories)
    if "beard" in accessories:
        _draw_beard(draw, palette, cx, head_cy + int(r * 0.35), 1.0)
    _draw_face(draw, palette, cx, head_cy, r)

    if "cap" in accessories:
        _draw_straw_hat(draw, palette, cx, head_cy, r)
    if "visor" in accessories:
        _draw_glasses(draw, palette, cx, head_cy, r)
    if "headset" in accessories:
        _draw_headset(draw, palette, cx, head_cy - r, 1.0)
    if "flower" in accessories:
        _draw_flower(draw, palette, cx, head_cy - int(r * 0.8), 1.0)
    if "mohawk" in accessories:
        _draw_mohawk(draw, palette, cx, head_cy - r, 1.0)
    if "headphones" in accessories:
        _draw_headphones(draw, palette, cx, head_cy - r, 1.0)

    props = set(identity.props or [])
    if "gear" in props:
        _draw_prop_gear(draw, palette, 240, 1560, 110)
    if "terminal" in props:
        _draw_prop_terminal(draw, palette, 700, 1500, 200, 130)
    if "mug" in props:
        _draw_prop_mug(draw, palette, 700, 1500, 170, 120)
    if "hammer" in props:
        _draw_prop_hammer(draw, palette, 700, 1450, 1.0)
    if "controller" in props:
        _draw_prop_controller(draw, palette, 660, 1520, 1.0)

    img.save(path)
    return path


def render_identity_card(
    identity: CharacterIdentity,
    title: str,
    direction: str,
    path: Path,
    scene_index: int = 0,
    scene_total: int = 1,
    footer: str = "",
) -> Path:
    """Chapter card (Sprint 26.3): portrait + scene title forward.

    The scene title is the on-screen chapter heading ("Pet Overload" ->
    "AI Solution" -> ...), so it renders large in the accent color over a
    per-scene background tint; the narration teaser sits quietly beneath and
    a scene counter anchors the footer. Deterministic for a given input.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    portrait_path = path.with_name(path.stem + "_portrait.png")
    render_portrait(identity, portrait_path)
    canvas = Image.open(portrait_path).convert("RGB")

    accent = _hex_rgb(identity.palette["accent"])
    # Per-scene tint: cycle a translucent accent wash so consecutive chapter
    # cards read as distinct beats while staying on-brand.
    tint_alpha = (14, 26, 38)[scene_index % 3]
    overlay = Image.new("RGBA", canvas.size, (*accent, tint_alpha))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(canvas)

    text = _hex_rgb(identity.palette["text"])

    # Header: creator name over an accent rule
    draw.rectangle([60, 90, WIDTH - 60, 100], fill=accent)
    _wrap_write(draw, (identity.display_name or title).upper(), 80, 130, _font(58), accent)

    # Chapter title, large and forward; accent bar beneath the title block
    title_font = _font(92)
    _wrap_write(draw, title, 90, 1050, title_font, accent)
    draw.rectangle([90, 1380, 510, 1394], fill=accent)

    # Narration teaser (first words of this scene's narration, not direction)
    _wrap_write(draw, direction, 90, 1440, _font(40), text)

    # Footer: scene counter + optional series/episode label
    counter = f"SCENE {scene_index + 1} / {scene_total}"
    foot = f"{footer}  ·  {counter}" if footer else counter
    draw.text((90, HEIGHT - 150), foot, font=_font(34), fill=(200, 200, 200))

    canvas.save(path)
    portrait_path.unlink(missing_ok=True)
    return path


def _wrap_write(draw: ImageDraw.ImageDraw, text: str, x: int, y: int, font, fill) -> None:
    if not text:
        return
    max_w = WIDTH - x - 90
    words, line, lines = text.split(), "", []
    for word in words:
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= max_w:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    for i, ln in enumerate(lines[:6]):
        draw.text((x, y + i * 105), ln, font=font, fill=fill)


def identity_snapshot(identity: CharacterIdentity) -> dict:
    """Reproducibility record for a render."""
    return {
        "version": identity.version,
        "palette": identity.palette,
        "accessories": list(identity.accessories or []),
        "props": list(identity.props or []),
        "style": identity.style,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "snapshot": json.dumps(
            {
                "palette": identity.palette,
                "accessories": identity.accessories,
                "props": identity.props,
            },
            sort_keys=True,
        ),
    }
