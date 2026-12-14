# Pilot Voice design

Pilot Voice looks and behaves like a native Windows 11 app in dark mode (Fluent). People open it briefly,
set role, aircraft and flight phase, and leave it in the tray. Familiar Windows controls make it quick to
understand; the aviation character lives in the content, not in decoration.

Source of truth: `pilotvoice/ui/theme.py` (colours, type, QSS) and `pilotvoice/ui/widgets.py` (drawn controls).

## Colours

| Token | Value | Use |
|---|---|---|
| `BG` | `#202020` | window and title bar |
| `CARD` | `#2B2B2B` (stroke `#1D1D1D`) | cards, radius 8 |
| `CONTROL` | `#2D2D2D`, hover `#323232`, stroke `#3A3A3A` | buttons, combo boxes, radius 4 |
| `SUBTLE` | `#1F1F1F` | segmented control container |
| `TEXT` / `TEXT_2` / `TEXT_3` | `#FFFFFF` / `#C5C5C5` / `#9D9D9D` | body, secondary, captions |
| `ACCENT` | `#60CDFF`, text on it `#000000` | selection, switches, sliders, primary button, pin |
| `SUCCESS` / `WARNING` / `ERROR` | `#6CCB5F` / `#FCE100` / `#FF99A4` | status dot and info-bar icons only |

One accent. Semantic colours appear only in info bars and the status dot.

## Type

Segoe UI Variable Text (Windows 11), Segoe UI otherwise. 20 semibold for titles, 16 semibold for the
status, 14 semibold for section headings, 14 regular for body and controls, 12 for captions. Icons come from
Segoe Fluent Icons (Segoe MDL2 Assets on Windows 10). Sentence case everywhere.

## Layout

- Main window 470 px wide, resizable in height. Selector bar (Radio / Sound / Settings, Ctrl+1/2/3) with the
  pin on the right, then an info bar when there is something to say, then the page in a scroll area.
- Pages are stacks of cards with a section heading above each card. Inside a card, settings are rows:
  title and description on the left, the control on the right, divided by a 1 px line.
- Setup assistant 560 × 620, fixed: step indicator, "Step n of 5", title, one-sentence reason, one action,
  footer with Later / Back / Next. The last step's button is Finish and closes the window.

## Controls

| Control | Look |
|---|---|
| Selector bar | text items, selected one semibold with a 16 × 3 accent pill |
| Segmented | sunken container; selected segment raised `#3A3A3A` with an accent pill; disabled for ATC |
| Toggle switch | 40 × 20, On/Off label left; on = accent fill with black knob |
| Slider | 4 px track, accent fill, 20 px thumb with accent centre; value readout right of the label |
| Info bar | tinted background by severity, Fluent icon, message, optional action button ("Fix") |
| Pin | icon button; pinned = tinted accent background and accent icon |
| Key caps | shortcut keys drawn as small raised keys |

Focus is a 2 px white ring on every control. Arrow keys move inside segmented controls and the selector bar.

## Motion

Toggle knob 140 ms ease-out; page change slides 24 px up in 220 ms ease-out. Both are skipped when Windows
animation effects are off.
