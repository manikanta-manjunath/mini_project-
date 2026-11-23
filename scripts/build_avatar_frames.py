#!/usr/bin/env python3
"""Build dark/light animated contributor frames for the project README."""

from __future__ import annotations

import argparse
import base64
import html
import io
from pathlib import Path
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
CACHE = ASSETS / "_cache"

MEMBERS = [
    {"slug": "janya-shree-preetham", "name": "Janya Shree Preetham", "usn": "1GA24CI123", "handle": None},
    {"slug": "shravani-t", "name": "Shravani T", "usn": "1GA24CI098", "handle": None},
    {"slug": "manikanta-m", "name": "Manikanta M", "usn": "1GA24CI069", "handle": None},
    {"slug": "lokesh-l-k", "name": "Lokesh L K", "usn": "1GA25CI405", "handle": None},
]


def parse_handles(values: list[str]) -> dict[str, str]:
    handles: dict[str, str] = {}
    for value in values:
        if "=" not in value:
            raise SystemExit(f"Invalid --handle {value!r}; expected slug=github-handle")
        slug, handle = value.split("=", 1)
        handles[slug.strip()] = handle.strip().lstrip("@")
    return handles


def download_avatar(handle: str) -> bytes:
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / f"{handle}.png"
    if cached.exists():
        return cached.read_bytes()
    request = urllib.request.Request(
        f"https://github.com/{handle}.png?size=240",
        headers={"User-Agent": "li-recovery-readme-avatar-builder/1.0"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        payload = response.read()
    cached.write_bytes(payload)
    return payload


def resize_avatar(payload: bytes) -> bytes:
    try:
        from PIL import Image
    except ImportError:
        return payload
    image = Image.open(io.BytesIO(payload)).convert("RGBA")
    image.thumbnail((220, 220))
    canvas = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    canvas.alpha_composite(image, ((220 - image.width) // 2, (220 - image.height) // 2))
    output = io.BytesIO()
    canvas.save(output, format="PNG", optimize=True)
    return output.getvalue()


def avatar_markup(payload: bytes | None, theme: str) -> str:
    if payload:
        encoded = base64.b64encode(payload).decode("ascii")
        return f'<image href="data:image/png;base64,{encoded}" x="20" y="20" width="200" height="200" preserveAspectRatio="xMidYMid slice" clip-path="url(#portrait)"/>'
    face = "#f4f1fb"
    return (
        f'<circle cx="120" cy="91" r="42" fill="{face}"/>'
        f'<path d="M45 216c8-57 36-88 75-88s67 31 75 88" fill="{face}"/>'
    )


def frame_svg(member: dict[str, str | None], theme: str, payload: bytes | None) -> str:
    dark = theme == "dark"
    background = "#03071e" if dark else "#ffffff"
    panel = "#03071e" if dark else "#f4f1fb"
    text = "#ffffff" if dark else "#03071e"
    slug = str(member["slug"])
    name = html.escape(str(member["name"]))
    usn = html.escape(str(member["usn"]))
    portrait = avatar_markup(payload, theme)
    source = f"GitHub avatar for @{member['handle']}" if payload else "placeholder silhouette because the GitHub handle is TBD"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="240" height="300" viewBox="0 0 240 300" role="img">
  <title>{name} contributor frame</title><desc>An animated {theme} contributor frame using a {source}. Motion stops for reduced-motion viewers.</desc>
  <style>.motion{{display:none}}@media (prefers-reduced-motion:no-preference){{.motion{{display:inline}}.ring{{transform-origin:120px 120px;animation:spin 20s linear infinite}}.glow{{transform-origin:120px 120px;animation:pulse 5s cubic-bezier(.45,0,.55,1) infinite}}.bracket{{transform-origin:120px 120px;animation:breathe 5s cubic-bezier(.45,0,.55,1) infinite}}.scan{{animation:scan 10s cubic-bezier(.45,0,.55,1) infinite}}@keyframes spin{{to{{transform:rotate(360deg)}}}}@keyframes pulse{{0%,100%{{opacity:.35;transform:scale(.97)}}50%{{opacity:.9;transform:scale(1.03)}}}}@keyframes breathe{{0%,100%{{opacity:.55;transform:scale(.98)}}50%{{opacity:1;transform:scale(1.02)}}}}@keyframes scan{{0%,20%,100%{{transform:translateX(-260px);opacity:0}}24%{{opacity:.65}}46%{{transform:translateX(260px);opacity:0}}}}}}</style>
  <defs><clipPath id="portrait"><path d="M120 12 210 64v112l-90 52-90-52V64Z"/></clipPath><linearGradient id="ring"><stop stop-color="#a10efd"/><stop offset="1" stop-color="#ffaa00"/></linearGradient><linearGradient id="shine"><stop stop-color="#ffffff" stop-opacity="0"/><stop offset=".5" stop-color="#ffffff" stop-opacity=".75"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient></defs>
  <rect width="240" height="300" rx="22" fill="{background}"/><path class="glow motion" d="M120 8 216 63v114l-96 55-96-55V63Z" fill="none" stroke="#a10efd" stroke-width="10" opacity=".35"/>
  <path d="M120 12 210 64v112l-90 52-90-52V64Z" fill="#6600a5" stroke="#3b0ed1" stroke-width="3"/>{portrait}
  <circle class="ring motion" cx="120" cy="120" r="107" fill="none" stroke="url(#ring)" stroke-width="3" stroke-dasharray="16 9"/>
  <g class="bracket motion" fill="none" stroke="#ffaa00" stroke-width="3"><path d="M18 52V18h34M188 18h34v34M18 188v34h34M188 222h34v-34"/></g>
  <g clip-path="url(#portrait)" class="motion"><rect class="scan" x="-80" y="10" width="80" height="220" fill="url(#shine)" transform="skewX(-16)"/></g>
  <rect x="18" y="240" width="204" height="44" rx="8" fill="{panel}" stroke="#6600a5"/><text x="120" y="258" text-anchor="middle" fill="{text}" font-family="Georgia,'Times New Roman',serif" font-size="13" font-weight="700">{name}</text><text x="120" y="276" text-anchor="middle" fill="{text}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11">{usn}</text>
</svg>
'''


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--handle", action="append", default=[], metavar="SLUG=HANDLE", help="Supply a confirmed GitHub handle for one member")
    args = parser.parse_args()
    overrides = parse_handles(args.handle)
    ASSETS.mkdir(parents=True, exist_ok=True)
    placeholders: list[str] = []
    for base in MEMBERS:
        member = dict(base)
        member["handle"] = overrides.get(str(member["slug"]), member["handle"])
        payload: bytes | None = None
        if member["handle"]:
            try:
                payload = resize_avatar(download_avatar(str(member["handle"])))
            except (OSError, urllib.error.URLError) as exc:
                print(f"Avatar download failed for {member['name']}: {exc}")
        if payload is None:
            placeholders.append(str(member["name"]))
        for theme in ("dark", "light"):
            output = ASSETS / f"avatar-{member['slug']}-{theme}.svg"
            output.write_text(frame_svg(member, theme, payload), encoding="utf-8")
            print(f"wrote {output.relative_to(ROOT)}")
    if placeholders:
        print("Placeholder frames used for: " + ", ".join(placeholders))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
