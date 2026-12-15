# Product

<!-- impeccable:product-schema 1 -->

## Platform

desktop (Windows 10/11, native window; not web, iOS or Android)

## Stack

Python 3 desktop app. UI: Qt for Python (PySide6), chosen by the user over tkinter for more design freedom (accepting a larger installer). Audio/DSP: numpy, scipy, sounddevice (WASAPI). Packaged with PyInstaller + Inno Setup.

## Users

Virtual pilots and air traffic controllers who talk to each other over Discord voice: equally the Roblox aviation communities (e.g. ATC24, many younger players) and classic flight-sim communities (MSFS, X-Plane, VATSIM-style groups). They play a game full-screen and want their voice to sound like real VHF aviation radio.

## Product Purpose

Pilot Voice sits between the microphone and Discord (via the VB-Cable virtual cable) and turns the voice into a realistic aviation radio transmission. Success: set it up once, pick role and flight phase, and forget it — every transmission sounds like real radio without touching the app during play.

## Positioning

It simulates the complete radio link (transmitter, AM carrier, receiver with AGC and squelch) in real time instead of layering recorded effects; band width, noise and the Peiker hand-microphone clack of the controller are matched to recordings of real transmissions. It detects the user's Discord push-to-talk key automatically. Free and open source (MIT).

## Operating Context

- Typical use: open briefly before a session, choose Pilot or ATC, aircraft (airliner/Cessna) and flight phase, then the window goes to the system tray. During play the user changes role/phase with in-game hotkeys (Ctrl + left Alt + digit) without switching windows.
- Starts with Windows (optional), minimized to tray. Closing the window keeps it running.
- First run: a setup assistant checks VB-Cable, Windows default devices and microphone privacy, and can fix each on request.
- Discord must use "CABLE Output" as its input device.

## Capabilities and Constraints

- Roles: Pilot, ATC (Lotse). Aircraft: Airliner, Cessna. Flight phases 1–6: gate, taxi, climb, cruise, descent, approach.
- Sound controls: pilot tone, ATC tone, ATC noise, squelch tail, cockpit noise, radio noise, output volume; voice test (hear yourself on headphones); reset to defaults.
- Settings: microphone, output device, start with Windows, start minimized, close to tray, game hotkeys, language (auto/de/en), setup assistant, open log folder.
- Live status: off / ready / transmitting / problem, plus microphone input level.
- UI languages: English and German (follows Windows).
- Engine output must stay identical; UI changes must not touch DSP behaviour.

## Brand Commitments

- Name: Pilot Voice (says what it does: your voice, as heard over aviation radio).
- App icon: white speech bubble with voice bars on a blue rounded square (`pilotvoice/resources/pilotvoice.ico`, `.png`; drawn by `tools/make_icon.py`).
- Voice: plain, precise, aviation-literate; no hype.

## Evidence on Hand

No testimonials, user counts, reviews or press exist. Do not invent any.

## Product Principles

1. Set and forget: the window is visited briefly; the most-changed controls (role, phase, power) must be readable and operable at a glance.
2. Status is truth: it must be unambiguous whether Pilot Voice is off, ready, transmitting or broken, and what to do when broken.
3. Nothing happens to the user's system without an explicit click.
4. Feels like a radio instrument, not a generic settings dialog.
