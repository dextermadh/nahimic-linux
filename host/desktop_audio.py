"""Desktop routing and real endpoint volume for the installed application."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

from smart import choose


def pulse(*args):
    return subprocess.run(["pactl", *args], check=True, capture_output=True,
                          text=True, timeout=5).stdout.strip()


def atomic_json(path, value):
    path = Path(path)
    pending = path.with_suffix(".pending")
    pending.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    pending.replace(path)


WINESERVER_DIRS = ("/usr/lib/wine", "/usr/lib64/wine", "/usr/lib32/wine",
                   "/usr/lib/x86_64-linux-gnu/wine", "/usr/lib/i386-linux-gnu/wine")


def wineserver():
    """Path of wineserver. Debian and Ubuntu keep it outside PATH."""
    found = shutil.which("wineserver")
    if found:
        return found
    for directory in WINESERVER_DIRS:
        candidate = Path(directory) / "wineserver"
        if os.access(candidate, os.X_OK):
            return str(candidate)
    return "wineserver"


def wine_env(prefix):
    """Environment for every Wine process in the dedicated prefix.

    winebth.sys records each Bluetooth device BlueZ reports under
    Enum\\WINEBTH; rotating BLE addresses make system.reg grow without bound.
    """
    return os.environ | {"WINEPREFIX": str(prefix), "WINEDEBUG": "-all",
                         "WINEDLLOVERRIDES": "mscoree,mshtml,winebth.sys="}


def level(sink):
    return (tuple(sink["volume"][ch]["value"] for ch in ("front-left", "front-right")), sink["mute"])


class OutputUnavailable(RuntimeError):
    """The configured speaker endpoint is temporarily unavailable."""


# Hardware-matched built-in speakers and the factory device settings each one
# imports. Adding an entry requires a verified hardware ID, output port and
# local playback test, or a vendor mapping as below; see AGENTS.md.
SUPPORTED_SPEAKERS = {
    "hda:14f11f87,1d05e022,": "1D05E022_Speakers.nsx",
    "hda:14f11f87,1d05304a,": "1D05304A_1D05304AB5500100_Speakers.nsx",
    "hda:10ec0256,1d05e004,": "1D05E004_InternalSpeakers.nsx",
    "hda:10ec0257,17aa38d4,": "17AA38D4_InternalSpeakers.nsx",
    "hda:10ec0257,17aa3cb2,": "17AA3CB2_InternalSpeakers.nsx",
    "hda:10ec0274,146213e1,": "146213E1_InternalSpeakers.nsx",
}


# Exact desktop codec/subsystem and Line Out only; never apply laptop tuning.
LINE_OUT_COMPONENT = "hda:10ec1220,1462cc35,"

# Models whose factory settings differ from the shared APO4 set.
DEVICE_FACTORIES = {
    "1D05304A_1D05304AB5500100_Speakers.nsx": "factory-uniwill",
}

# Nahimic's own Lenovo mapping (AVoluteNH3Ext.inf in the pinned restore tool): each codec
# and 17AA subsystem has its own settings file. Only the models in AGENTS.md were tried on hardware.
LENOVO_SPEAKERS = {
    "factory-17AA3DCB": {
        "10ec0257": """
            38d2 38d3 3961 3962 3987 39d5 39e4 39e5 39e6 39e8 39e9 3bf2 3bf3
            3bf4 3bf5 3bfa 3bfb 3c05 3c22 3cb3 3cb4 3cb5 3cb8 3cbc 3cbd 3cbe
            3cbf 3d9c 3d9d 3dbc 3dcb 3ddd 3f14 3f17""",
        "10ec0287": """
            3841 3845 3846 3847 3850 3851 3854 3855 3859 386e 386f 3874 3877
            3878 3883 3884 3886 38a5 38a7 38a8 38b4 38b5 38b6 38b7 38c3 38cb
            38cd 38df 38e0 392c 392d""",
    },
    "factory-lenovo1": {
        "10ec0257": """
            3dcc 3dfa 3e04 3e05 3e16 3e1c 3e1d 8033 803a 8098 809c 80a1 80b9
            80bc 80c5 80fb 8109 8111 8130 8135""",
        "10ec0287": """
            3906 3907 3908 3926 3927 3928 392e 3932 3933 3934 3935 3936 3937
            3938 3939 3953 3956 395a 395b 395d 395e 3963 3964 3965 3966 3968
            3969""",
    },
}
for _factory, _codecs in LENOVO_SPEAKERS.items():
    for _codec, _models in _codecs.items():
        for _model in _models.split():
            _settings = f"17AA{_model.upper()}_InternalSpeakers.nsx"
            SUPPORTED_SPEAKERS[f"hda:{_codec},17aa{_model},"] = _settings
            DEVICE_FACTORIES[_settings] = _factory


def runtime_generation(sink):
    return "apo3" if LINE_OUT_COMPONENT in sink.get("properties", {}).get("alsa.components", "").lower() else "apo4"


def runtime_files(sink):
    if runtime_generation(sink) == "apo3":
        return "vendor-apo3/NAHIMICV3apo.dll", "vendor-apo3/NAHIMICV3NSControl.dll", "factory-apo3"
    factory = DEVICE_FACTORIES.get(device_settings(sink), "factory")
    return "vendor/NahimicAPO4.dll", "vendor/NahimicAPO4API.dll", factory


def device_settings(sink):
    components = sink.get("properties", {}).get("alsa.components", "").lower()
    if LINE_OUT_COMPONENT in components:
        return "Generic_ExternalSpeakers.nsx"
    return next((settings for prefix, settings in SUPPORTED_SPEAKERS.items()
                 if prefix in components), None)


def speaker_endpoint(sink):
    if device_settings(sink) is None:
        return False
    port = sink.get("active_port")
    if runtime_generation(sink) == "apo3":
        return port == "analog-output-lineout"
    return port in ("[Out] Speaker", "analog-output-speaker")


def card_ports(card):
    """Return (name, port) pairs for both pactl JSON shapes."""
    ports = card.get("ports") or []
    if isinstance(ports, dict):
        return list(ports.items())
    return [(port.get("name", ""), port) for port in ports]


def card_for(sink, cards):
    properties = sink.get("properties", {})
    bus = properties.get("device.bus_path")
    index = properties.get("alsa.card")
    if bus:
        for card in cards:
            if card.get("properties", {}).get("device.bus_path") == bus:
                return card
    if index:
        for card in cards:
            if card.get("properties", {}).get("api.alsa.card") == index:
                return card
    return None


def headphones_plugged(sink, cards):
    """A headphone or headset output jack is physically connected.

    ALSA auto-mute and shared codec pins can route playback to the headphone
    output without changing the sink's active port, so the jack state on the
    same card is authoritative. Effects must never reach that output.
    """
    card = card_for(sink, cards)
    for name, port in card_ports(card if card is not None else sink):
        if port.get("availability") != "available":
            continue
        kind = str(port.get("type", "")).lower()
        if kind in ("headphone", "headphones") or (kind == "headset" and name.startswith("[Out]")):
            return True
    return False


def supported_speaker(sink, cards):
    return speaker_endpoint(sink) and not headphones_plugged(sink, cards)


class DesktopAudio:
    def __init__(self, work, sink, target, switch_profile=None):
        self.work, self.sink, self.target = Path(work), sink, target
        self.enabled = None
        self.node_id = None
        self.last_status = None
        self.switch_profile = switch_profile
        self.profile = self.wanted = None
        self.switch_at = 0

    def sinks(self):
        return {s["name"]: s for s in json.loads(pulse("--format=json", "list", "sinks"))}

    def cards(self):
        return json.loads(pulse("--format=json", "list", "cards"))

    def set_enabled(self, enabled):
        subprocess.run(["pw-metadata", "-n", "filters", str(self.node_id),
                        "filter.smart.disabled", json.dumps(not enabled), "Spa:String:JSON"],
                       check=True, capture_output=True, text=True, timeout=5)
        self.enabled = enabled

    def follow_applications(self, applications):
        wanted = choose(applications)
        if wanted != self.wanted:
            # Wait before switching so short sounds do not flip the profile.
            self.wanted, self.switch_at = wanted, time.monotonic() + 2
        elif wanted and wanted != self.profile and time.monotonic() >= self.switch_at:
            try:
                self.switch_profile(wanted)
                self.profile = wanted
            except (OSError, RuntimeError, subprocess.SubprocessError) as error:
                # A failed switch must not stop playback.
                print(f"Smart profile switch failed: {error}", flush=True)
                self.switch_at = time.monotonic() + 30

    def tick(self, initializing=False):
        preferences = json.loads((self.work / "preferences.json").read_text())
        if type(preferences.get("enabled")) is not bool:
            raise ValueError("Missing boolean enabled preference")
        enabled = preferences["enabled"]
        sinks = self.sinks()
        physical = sinks.get(self.target)
        if physical is None or not supported_speaker(physical, self.cards()):
            raise OutputUnavailable("Waiting for the configured speaker output")
        virtual = sinks[self.sink]
        properties = virtual["properties"]
        if (properties.get("filter.smart") != "true"
                or json.loads(properties["filter.smart.target"]) != {"node.name": self.target}
                or properties.get("monitor.channel-volumes") != "false"):
            raise RuntimeError("Speaker filter properties were not applied correctly")
        self.node_id = int(properties["object.id"])
        if enabled != self.enabled:
            self.set_enabled(enabled)
        actual = level(physical)
        streams = json.loads(pulse("--format=json", "list", "sink-inputs"))
        applications = [s for s in streams
                        if s.get("properties", {}).get("node.name") != self.sink + "_render"
                        and not s.get("corked", False)
                        and s["sink"] == virtual["index"]]
        # Report the actual filter connection, including streams explicitly
        # assigned to speakers while another device is the system default.
        renderers = [s for s in streams
                     if s.get("properties", {}).get("node.name") == self.sink + "_render"]
        if initializing and not renderers:
            return False
        if len(renderers) != 1:
            raise RuntimeError("Original audio playback stream is missing")
        linked = renderers[0]["sink"] == physical["index"]
        if renderers[0]["sink"] not in (physical["index"], 4294967295):
            raise RuntimeError("Effect playback is linked to an unexpected device")
        active = enabled and linked and bool(applications)
        smart = preferences.get("smart") is True
        if not smart:
            self.profile = self.wanted = None
        elif enabled and self.switch_profile and not initializing:
            self.follow_applications(applications)
        status = {"enabled": enabled, "active": active, "volume": round(max(actual[0]) / 65536 * 100),
                  "muted": actual[1], "applications": len(applications), "output": physical["description"],
                  "smart": smart, "smart_profile": self.profile}
        if status != self.last_status:
            atomic_json(self.work / "desktop-state.json", status)
            self.last_status = status
        return True

    def close(self):
        # WirePlumber restores each stream's own target when the filter is
        # disabled. Never rewrite the system default or individual app targets.
        if self.node_id is not None and self.enabled:
            self.set_enabled(False)
