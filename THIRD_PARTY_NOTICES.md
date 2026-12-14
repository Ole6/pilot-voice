# Third-party software

The Windows installer of Readback bundles the following open-source components, unmodified.
Their licenses apply to them; the full texts are available at the linked project pages.

| Component | License | Project |
|---|---|---|
| Python | PSF License | https://www.python.org |
| NumPy | BSD 3-Clause | https://numpy.org |
| SciPy | BSD 3-Clause | https://scipy.org |
| python-sounddevice | MIT | https://github.com/spatialaudio/python-sounddevice |
| PortAudio | MIT | https://www.portaudio.com |
| Qt 6 | LGPL-3.0 | https://www.qt.io |
| Qt for Python (PySide6, Shiboken6) | LGPL-3.0 | https://doc.qt.io/qtforpython |
| Red Hat Mono (font) | SIL Open Font License 1.1 | https://github.com/RedHatOfficial/RedHatFont |

Qt and PySide6 are used unmodified and are shipped as separate libraries (DLL and .pyd files in the
installation folder), so they can be replaced with other compatible versions as the LGPL allows.
The source code of Qt and PySide6 is available from the project pages above.

## Not included: VB-CABLE

Readback needs a virtual audio cable but does not include one. If you choose it in the setup
assistant, Readback downloads the unmodified VB-CABLE package from the official website,
checks VB-Audio's digital signature and starts VB-Audio's own setup.

- Origin: www.vb-cable.com
- VB-CABLE is donationware - all participations are welcome.
- VB-CABLE is not part of Readback; VB-Audio's own license terms apply to it.
