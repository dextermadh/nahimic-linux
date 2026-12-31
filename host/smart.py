"""Choose an effect profile from the applications that are playing."""
import re

# Highest priority first: a game keeps its profile while a voice chat is open.
APPS = {
    "Gaming": {"exe", "wine", "wine64", "gamescope", "minecraft", "retroarch", "ryujinx", "yuzu", "pcsx2", "rpcs3"},
    "Communication": {"discord", "vesktop", "webrtc", "zoom", "teams", "slack", "skype", "telegram", "telegramdesktop",
                      "signal", "whatsapp", "mumble", "teamspeak", "teamspeak3", "webex", "viber"},
    "Movie": {"vlc", "mpv", "totem", "showtime", "celluloid", "haruna", "smplayer", "kodi", "stremio", "plex",
              "jellyfin", "clapper"},
    "Music": {"spotify", "rhythmbox", "audacious", "strawberry", "clementine", "elisa", "lollypop", "amberol",
              "tidal", "deezer", "quodlibet", "cider", "decibels"},
}
ROLES = {"game": "Gaming", "phone": "Communication", "communication": "Communication",
         "video": "Movie", "movie": "Movie", "music": "Music"}
# shortcut: browser tabs are treated as video; read tab metadata if music or calls in a browser need their own profile
BROWSERS = {"firefox", "chrome", "chromium", "brave", "msedge", "edge", "opera", "vivaldi", "zen", "librewolf", "epiphany"}


def classify(properties):
    names = " ".join(str(properties.get(key, "")) for key in (
        "application.name", "application.process.binary", "application.id", "node.name")).lower()
    words = set(re.split(r"[^a-z0-9]+", names))
    for profile, apps in APPS.items():
        if words & apps:
            return profile
    return ROLES.get(str(properties.get("media.role", "")).lower()) or ("Movie" if words & BROWSERS else None)


def choose(streams):
    """Best profile for the playing streams, or None to keep the current one."""
    found = {classify(stream.get("properties", {})) for stream in streams}
    return next((profile for profile in APPS if profile in found), None)
