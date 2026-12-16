# Changelog

## 1.1.0 - 2026-12

- Pilot voice matched to live ATC recordings: the aircraft transmitter now only passes about 320 Hz - 3.4 kHz
  with a boxy low-mid, and the receiver noise stays about 20 dB under the voice while speaking - the voice
  itself now sounds like radio, not only the pauses
- New slider *Peiker mic clack (ATC)* in Sound: switch the controller's clack off or make it louder (up to 150 %)
- Smoother, calmer interface:
  - the mouse wheel always scrolls the page - sliders and drop-downs no longer catch it on the way
  - smooth scrolling with a slim scroll bar that floats over the edge, so all pages have the same width
  - focus rings only appear when you use the keyboard, not after a mouse click
  - every control fades on hover and press; the selection glides between Pilot / ATC and the flight
    phases, the switch knob slides and stretches, sliders glide to a clicked or reset value
  - info messages and hints slide open and closed, pages and setup steps glide in
  - the level meter rises fast and falls smoothly, the status dot pulses while you transmit
  - long setting names wrap instead of pushing switches out of the window
  - everything follows Windows' "Animation effects" setting
- Installer: an update no longer switches autostart back on - it is only offered on the first install,
  after that the switch in the app decides

## 1.0.0 - 2026-12

First public release.

- Real program window instead of a console, built with Qt in the Windows 11 style (dark, Segoe UI)
- Sections Radio, Sound and Settings (Ctrl+1/2/3), every control usable by keyboard, value readouts on all sliders
- Always on top: pin the window above all others (pin button or Ctrl+T)
- Problems are shown in an info bar with a one-click fix
- Tray icon; closing the window keeps Pilot Voice running
- Optional start with Windows (in the app and in the installer)
- Step-by-step setup assistant: VB-Cable download from vb-audio.com (signature checked), Windows default devices, microphone access, Discord settings, voice test
- Test my voice: hear the radio effect on your own headphones without Discord
- Push-to-talk key is detected automatically or can be taught
- Sound matched to recordings of real transmissions: wider band (230 Hz - 5.3 kHz), noise colour and level,
  Peiker hand-microphone clack for the controller (tick + clack on release), hard cut instead of a noise burst
  (the noise burst can still be switched on)
- Game hotkeys: Ctrl + left Alt + digit
- German and English in one program (follows the Windows language)
- One installer, no administrator rights needed
