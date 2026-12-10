# Plan 2: UI building

**Approach:** draw at 160x128 in Pillow, no antialiasing, scale 3x with nearest-neighbor (480x384, fits the 512-dot paper).

## 1. Tokens (`theme.py`)

```python
SCREEN_W, SCREEN_H = 160, 128
HEADER_H, ROW_H, PAD_X = 16, 16, 4
BLACK, WHITE = 0, 1
```

## 2. Layout (a `Rect` that splits itself)

```python
@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int

    def take_top(self, h: int) -> tuple["Rect", "Rect"]:
        return Rect(self.x, self.y, self.w, h), Rect(self.x, self.y + h, self.w, self.h - h)

    def take_right(self, w: int) -> tuple["Rect", "Rect"]:
        return Rect(self.x + self.w - w, self.y, w, self.h), Rect(self.x, self.y, self.w - w, self.h)

    @property
    def box(self) -> tuple[int, int, int, int]:
        return (self.x, self.y, self.x + self.w - 1, self.y + self.h - 1)
```

```python
header, body = Rect(0, 0, SCREEN_W, SCREEN_H).take_top(HEADER_H)
list_area, scrollbar = body.take_right(5)
```

## 3. Sprites (icons as ASCII art)

```python
CHEVRON = sprite("""
#..
##.
###
##.
#..
""")
```

## 4. Components (plain functions: canvas, rect, props)

```python
def list_row(d, r, label, *, selected, font):
    if selected:
        d.rectangle(r.box, fill=BLACK)
    d.text((r.x + PAD_X, r.y + 2), label, font=font, fill=WHITE if selected else BLACK)
```

Needed: `header`, `list_row`, `scrollbar`, `progress_bar`, `now_playing`.

## 5. Screens (union of frozen dataclasses, one dispatcher)

```python
Screen = MenuScreen | NowPlayingScreen

def render(screen: Screen) -> Image.Image:
    match screen:
        case MenuScreen():
            return menu_screen(screen)
        case NowPlayingScreen():
            return now_playing_screen(screen)
```

`ty` flags any screen type you forget to handle.

## 6. Fonts

Use a pixel font at its native size and set `d.fontmode = "1"`. Check the license of any Chicago clone before bundling it.

## 7. Feedback loop

- **Gallery script:** renders all screens with sample data into one contact sheet PNG, re-run on save with `just watch`.
- **Golden tests:** pytest compares each rendered screen to a stored PNG.

## Order

tokens, `Rect`, font, `header`, `list_row`, main menu screen, gallery, first print.

## Open

- Now Playing layout: 4G (progress bar with times) or 1G-3G
- Pixel font choice
