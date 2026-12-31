# AI installation and maintenance guide

Read README.md first. When the user asks for an installation, check the local dependencies and device, then install and verify.

## Installation

1. Check `alsa.components` and the speaker port with `pactl --format=json list sinks`. Hardware verified so far: `HDA:14f11f87,1d05e022,`, `HDA:10ec0256,1d05e004,`, `HDA:10ec0257,17aa3cb2,`, `HDA:10ec0274,146213e1,`, `HDA:10ec0257,17aa38d4,` and `HDA:14f11f87,1d05304a,`. The other Lenovo models in `docs/lenovo-models.md` are supported from Nahimic's own mapping but have not been tried on hardware.
2. On Arch-based systems, prefer `yay -S nahimic-linux` or `paru -S nahimic-linux`, reusing whichever AUR helper is installed. On Fedora, run `make rpm` and install the resulting package; see README.md.
3. WirePlumber 0.5+ is required. Keep the real output device selected in the system. Check `ready`, `enabled` and `active` in `nahimic --status` (`active` is true only while audio is passing through the filter). Open the panel from the system menu and verify the effects switch, volume and saved settings.
4. Read logs with `journalctl --user -u nahimic.service -b`. First-time setup takes a while; judge readiness by the reported status.

## Code and device support

- `app/` is the Qt interface; `host/` is the audio host, real endpoint volume and user service; `packaging/` covers builds, runtime verification and system integration.
- The runtime components process the effects. Before changing anything, look at the existing control interfaces and audio chain, and reuse behavior that is already verified.
- A new model requires checking the hardware ID, device settings, output port and actual audio links. Never apply an existing model's settings to a different model.
- Lenovo LOQ 15IRX10 / 83JE (`10ec0257,17aa3dcb`) has initial on-device confirmation that effects work and subjectively improve the sound; see `docs/loq-15irx10.md` for stability results. There is no Windows OEM reference, so do not claim identical sound. Keep the original DS575151 DSP data; any parameter change needs a proven reason.
- Lenovo LOQ 15IRH8 / 82XV (`10ec0257,17aa3bf2`) uses its own settings file with the 15IRX10's Lenovo profiles. It has not been validated on the physical speakers.
- `LENOVO_SPEAKERS` in `host/desktop_audio.py` follows the codec, subsystem and cabinet mapping in Nahimic's `AVoluteNH3Ext.inf`. Models from `NH3ProductSettings0.cab` use `factory-17AA3DCB`, those from `NH3ProductSettings1.cab` use `factory-lenovo1`. Describe a model as verified only after a test on that laptop, then update `docs/lenovo-models.md`.
- Keep original working material outside the working directory. Public commits contain only project sources and necessary build metadata.
- Pin the version and verify the SHA-256 of any new download source. Check file contents before updating `runtime-sha256.json`.
- Packaging may write only to the build directory and DESTDIR. It must not start user services or change user configuration; activation happens after installation.
- Keep both entry points, AGENTS.md and CLAUDE.md.

## Verification and PRs

After changing the build or runtime path, run `make` and `makepkg` (or `make rpm` on Fedora). Check package contents, first launch, the switch, volume, settings readback and persistence across a cold restart. Audio chain changes also need continuous playback and underrun checks. Record what was actually verified; a successful build does not prove hardware support.

PR descriptions state the model, the problem, the new behavior and the test results. When the user authorizes a PR, commit, push and create it; do not merge without authorization.
