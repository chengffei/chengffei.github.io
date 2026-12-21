#!/usr/bin/env python3
"""Builds the personal homepage: index.html (English), zh/index.html (Chinese) and llms.txt.

App descriptions and versions come from each app's own website (its SoftwareApplication data in
~/01_Lab/personal/<app>/docs), release dates and "Recently shipped" from GitHub releases, so this page
never goes stale. GitHub data is cached in scripts/home-data.json; when GitHub can't be reached the
cache is used. Run after an app site or a release changes:

    python3 scripts/home_build.py            # needs `gh` logged in as chengffei for fresh release data
    python3 scripts/home_build.py --offline  # cache only
"""
import datetime
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT.parent  # ~/01_Lab/personal
SITE = "https://chengffei.github.io/"
CACHE = Path(__file__).with_name("home-data.json")
TODAY = datetime.date.today()

# The About section stays out until Felix approves the text (2026-12-21: draft sent for review).
SHOW_ABOUT = False
ABOUT = {
    "en": "",
    "zh": "",
}

# Apps with a website: name, short tag per language, site path, repo, and where the site's pages are.
APPS = {
    "leaf": dict(name="Leaf", repo="leaf", en="docs/index.html", zh="docs/zh/index.html", href="leaf/",
                 tag={"en": "Ebook reader for EPUB, MOBI and TXT", "zh": "电子书阅读器，支持 EPUB、MOBI、TXT"}),
    "nib": dict(name="Nib", repo="nib", en="docs/index.html", zh="docs/zh/index.html", href="nib/",
                tag={"en": "Read what AI writes", "zh": "读 AI 写的文档"}),
    "clip": dict(name="Clip", repo="clip", en="docs/index.html", zh="docs/zh/index.html", href="clip/",
                 tag={"en": "Screenshots, recording, OCR and MCP", "zh": "截图、录屏、文字识别和 MCP"}),
    "uptick": dict(name="Uptick", repo="uptick", en="docs/index.html", zh="docs/zh/index.html", href="uptick/",
                   tag={"en": "App updater, the MacUpdater successor", "zh": "应用更新工具，MacUpdater 的接班人"}),
    "winnow": dict(name="Winnow", repo="winnow", en="docs/index.html", zh="docs/zh/index.html", href="winnow/",
                   tag={"en": "Duplicate files and folder cleanup", "zh": "重复文件与文件夹清理"}),
    "rill": dict(name="Rill", repo="rill", en="docs/index.html", zh="docs/zh/index.html", href="rill/",
                 tag={"en": "Power and energy monitor for MacBook", "zh": "MacBook 功率与能耗监视器"}),
    "shanhai": dict(name="Shanhai", name_zh="山海", repo="shanhai", en="docs/en/index.html", zh="docs/index.html",
                    href={"en": "shanhai/en/", "zh": "shanhai/"},
                    tag={"en": "3D globe, Chinese interface", "zh": "原生 3D 地球仪"}),
}
GROUPS = [
    ({"en": "Read and write", "zh": "读与写"}, ["leaf", "nib"]),
    ({"en": "Capture", "zh": "截图与录屏"}, ["clip"]),
    ({"en": "Look after your Mac", "zh": "照看你的 Mac"}, ["uptick", "winnow", "rill"]),
]
# Smaller things, written by hand (no SoftwareApplication data to read).
MORE = [
    dict(key="shanhai"),
    dict(name={"en": "Spool", "zh": "Spool 卷轴"}, icon="spool.png", href="spool/",
         kind={"en": "Chrome extension", "zh": "Chrome 插件"},
         text={"en": "Finds the videos a page loads and saves each one as a file: MP4, HLS, DASH, and bilibili at your account’s best quality.",
               "zh": "发现网页加载的视频，一键保存为文件：MP4、HLS、DASH，B 站按账号最高清晰度。"},
         meta={"en": "Free · MIT · Chrome and Edge", "zh": "免费 · MIT · Chrome 与 Edge"}),
    dict(name={"en": "Lodestone", "zh": "Lodestone 磁石"}, icon="lodestone.png",
         href="https://github.com/chengffei/chrome-extensions/tree/main/lodestone",
         kind={"en": "Chrome extension", "zh": "Chrome 插件"},
         text={"en": "Lists the magnet links on a page, guesses what each one is, and copies or finds it in one click.",
               "zh": "列出网页里的磁力链接，推测每条是什么资源，一键复制或跳到原位置。"},
         meta={"en": "Free · MIT · Chrome and Quark", "zh": "免费 · MIT · Chrome 与夸克"}),
    dict(name={"en": "kindle-kit", "zh": "kindle-kit"}, icon="kindle-kit.png", href="https://github.com/chengffei/kindle-kit",
         kind={"en": "Kindle wallpapers", "zh": "Kindle 壁纸"},
         text={"en": "Twelve E Ink wallpapers for Kindle Paperwhite 5 in 16 exact gray levels, plus KOReader setup notes.",
               "zh": "12 张 Kindle Paperwhite 5 墨水屏壁纸，只用 16 级灰，另附 KOReader 配置笔记。"},
         meta={"en": "Free · MIT and CC BY 4.0", "zh": "免费 · MIT 与 CC BY 4.0"}),
]
DOCK = ["leaf", "nib", "clip", "uptick", "winnow", "rill", "shanhai"]

PRINCIPLES = [
    ("native", {"en": ("Native and light", "Built with Apple’s own frameworks. Small downloads, quick to open, at home on your Mac."),
                "zh": ("原生，轻", "用苹果自家的框架写，安装包小，打开快，和系统自带的应用一样顺手。")}),
    ("private", {"en": ("Nothing sent home", "No account, no telemetry. They go online only for their job, like checking for updates."),
                 "zh": ("不往外发数据", "不用账号，不收集数据。只在做本职工作时联网，比如检查更新。")}),
    ("quiet", {"en": ("Out of your way", "Quits when you close it, or waits quietly in the menu bar. Nothing nags."),
               "zh": ("不打扰", "关窗就退出，或者安静待在菜单栏里。不弹窗，不催你。")}),
    ("open", {"en": ("Open source", "GPL-3.0 on GitHub. Read every line, or build it yourself."),
              "zh": ("开源", "GPL-3.0，源码都在 GitHub。每一行都能看，也能自己编译。")}),
    ("languages", {"en": ("Your language", "Eight interface languages: English, Chinese, Japanese, Korean, French, German and Spanish."),
                   "zh": ("你的语言", "界面有 8 种语言：英文、简繁中文、日文、韩文、法文、德文、西班牙文。")}),
]
GLYPHS = {
    "native": '<path d="M5 19c0-8 5-13 14-14-1 9-6 14-14 14z"/><path d="M5 19 13 11"/>',
    "private": '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "quiet": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 9h18"/><path d="M6 7h.01M8.5 7h.01"/>',
    "open": '<path d="M9 8 5 12l4 4M15 8l4 4-4 4"/>',
    "languages": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.6 2.6 15.4 0 18M12 3c-2.6 2.6-2.6 15.4 0 18"/>',
}

T = {
    "en": dict(
        title="Free, Open-Source Mac Apps by Felix Atelier",
        description="Small, native, open-source Mac apps: Leaf for ebooks, Nib for reading what AI writes, Clip for screenshots, Uptick for updates, Winnow for duplicate files, Rill for power. No account, no telemetry.",
        h1="Small, free Mac apps.", lead="Native, open source, no telemetry. Each one does one job well.",
        apps="Apps", more="More", principles_h="What they have in common", principles_lead="Every app here makes the same promises.",
        shipped_h="Recently shipped", shipped_lead="Straight from GitHub releases.",
        why="Why I build these", quotes=["AI didn’t kill software. It let anyone build it.",
                                         "Every app here had the same first user. Me.", "Free stays free. Forever."],
        sig="Felix, PM by day, builder by night", about_h="About",
        version="Version", updated="Updated", free="Free", toggle_href="zh/", toggle_lang="zh-Hans", toggle_name="中文",
        footer="Made by <a href=\"https://github.com/chengffei\">Felix Atelier</a> · All source code on <a href=\"https://github.com/chengffei\">GitHub</a> · Last updated",
        og="images/og.png", locale="en_US"),
    "zh": dict(
        title="Felix Atelier 的免费开源 Mac 应用",
        description="小巧的原生开源 Mac 应用：电子书阅读器 Leaf、读 AI 文档的 Nib、截图工具 Clip、应用更新工具 Uptick、重复文件清理 Winnow、功率监视器 Rill。不用账号，不收集数据。",
        h1="免费开源的 Mac 小工具。", lead="原生、开源、不收集数据。每个只做好一件事。",
        apps="应用", more="更多", principles_h="它们的共同点", principles_lead="这里每个应用都做同样的承诺。",
        shipped_h="最近发布", shipped_lead="直接取自 GitHub 的发布记录。",
        why="为什么做这些", quotes=["AI 没有让软件过时，它让每个人都能做软件。", "这里每个 App，第一个用户都是我。", "免费的，永远免费。"],
        sig="Felix，白天做产品，晚上做软件", about_h="关于",
        version="版本", updated="更新于", free="免费", toggle_href="../", toggle_lang="en", toggle_name="English",
        footer="作者 <a href=\"https://github.com/chengffei\">Felix Atelier</a> · 源码都在 <a href=\"https://github.com/chengffei\">GitHub</a> · 更新于",
        og="images/og-zh.png", locale="zh_CN"),
}


def esc(s):
    return html.escape(s, quote=True)


def app_data(key, lang):
    """The app's SoftwareApplication data from its own website."""
    app = APPS[key]
    page = (LAB / key / app[lang]).read_text()
    for block in re.findall(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', page, re.S):
        d = json.loads(block)
        if d.get("@type") == "SoftwareApplication":
            return d
    raise SystemExit(f"{key}: no SoftwareApplication data in {app[lang]}")


def first_sentences(text, lang):
    """Whole sentences up to a card-friendly length (the app sites' descriptions run long)."""
    limit = 170 if lang == "en" else 80
    parts = re.findall(r".+?(?:\.(?=\s|$)|。|$)", text.strip())
    out = ""
    for p in parts:
        p = p.strip()
        # 第一句太短（如 Uptick 的「App updater.」）时再带一句，哪怕超长
        if out and len(out) + len(p) > limit and len(out) >= (40 if lang == "en" else 16):
            break
        out = (out + (" " if lang == "en" and out else "") + p) if p else out
    return out


def short_description(text, lang):
    """Drop the 'A free, open-source Mac …' opening every app site starts with; the page already says it."""
    return first_sentences(_strip_opening(text, lang), lang)


def _strip_opening(text, lang):
    if lang == "en":
        text = re.sub(r"^A free, open-source (?:macOS |Mac )?", "", text)
        text = re.sub(r"^(?:app|menu bar app) that ", "", text)
        return text[:1].upper() + text[1:]
    text = re.sub(r"^免费开源的 ?(?:macOS|Mac) ?(?:应用[：，]|菜单栏工具，)?", "", text)
    return text


def gh(path):
    token = subprocess.run(["gh", "auth", "token", "--user", "chengffei"], capture_output=True, text=True).stdout.strip()
    env = {"GH_TOKEN": token} if token else {}
    import os
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, env={**os.environ, **env})
    if out.returncode:
        raise RuntimeError(out.stderr.strip())
    return json.loads(out.stdout)


def headline(body, lang):
    """A release's headline: its bold phrases (zh: from the part after ---, when there is one)."""
    parts = re.split(r"\n-{3,}\n", body or "")
    part = parts[1] if lang == "zh" and len(parts) > 1 else parts[0]
    # 只取行首的加粗（章节或条目标题），行内加粗的界面词不算
    bold = [b.strip().rstrip("。.").strip() for b in re.findall(r"^(?:- )?\*\*(.+?)\*\*", part, re.M)]
    if bold:
        sep = "；" if lang == "zh" else "; "
        return sep.join(bold[:2])
    for line in part.splitlines():
        line = line.strip().lstrip("#-* ").strip()
        if line and not re.match(r"^v?\d+\.\d+", line):
            return line.split("。")[0].split(". ")[0][:80]
    return ""


def releases(offline):
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    if offline:
        return cache
    try:
        fresh = {}
        for key, app in APPS.items():
            fresh[key] = [dict(tag=r["tag_name"], date=r["published_at"][:10], url=r["html_url"], body=r["body"] or "")
                          for r in gh(f"repos/chengffei/{app['repo']}/releases?per_page=6") if not r["draft"]]
        CACHE.write_text(json.dumps(fresh, ensure_ascii=False, indent=1) + "\n")
        return fresh
    except Exception as e:  # offline or rate-limited: keep the last good data
        print("GitHub unreachable, using cache:", e)
        return cache


def date_label(iso, lang):
    d = datetime.date.fromisoformat(iso)
    return f"{d.year} 年 {d.month} 月 {d.day} 日" if lang == "zh" else f"{d:%-d %B %Y}"


def short_date(iso, lang):
    d = datetime.date.fromisoformat(iso)
    return f"{d.month} 月 {d.day} 日" if lang == "zh" else f"{d:%b %-d}"


def href(key, lang):
    h = APPS[key]["href"]
    h = h[lang] if isinstance(h, dict) else h
    return h if lang == "en" or h.startswith("http") else "../" + h


def img(name, lang):
    return ("" if lang == "en" else "../") + "images/" + name


GLASS = """
  :root {
    --paper: #f4f6f8; --ink: #1d1d1f; --muted: #6e6e73; --green: #248a3d; --accent-rgb: 36, 138, 61;
    --glass: rgba(255, 255, 255, .42); --glass-strong: rgba(255, 255, 255, .72);
    --glass-blur: blur(28px) saturate(180%); --glass-edge: rgba(255, 255, 255, .75);
    --glass-shadow: inset 0 1px 0 rgba(255,255,255,.95), inset 0 -1px 0 rgba(255,255,255,.3), 0 10px 36px rgba(20, 40, 60, .08), 0 1px 2px rgba(20, 40, 60, .05);
    color-scheme: light;
  }
  * { box-sizing: border-box; }
  body { margin: 0; min-height: 100vh; background: var(--paper); color: var(--ink);
    font: 17px/1.6 -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Helvetica Neue", sans-serif;
    -webkit-font-smoothing: antialiased; }
  body::before {
    content: ""; position: fixed; inset: -20vmax; z-index: -1; pointer-events: none;
    background:
      radial-gradient(42vmax 34vmax at 12% 18%, rgba(110, 200, 150, .44), transparent 68%),
      radial-gradient(38vmax 32vmax at 90% 10%, rgba(110, 170, 245, .40), transparent 68%),
      radial-gradient(36vmax 30vmax at 55% 55%, rgba(240, 200, 120, .16), transparent 70%),
      radial-gradient(44vmax 36vmax at 85% 85%, rgba(120, 205, 175, .34), transparent 68%),
      radial-gradient(34vmax 30vmax at 8% 88%, rgba(165, 150, 245, .30), transparent 68%);
    filter: blur(8px);
  }
  a { color: inherit; text-decoration: none; }
  img { display: block; }
  .wrap { max-width: 1080px; margin: 0 auto; padding: 0 24px; }
  .glass { background: var(--glass); -webkit-backdrop-filter: var(--glass-blur); backdrop-filter: var(--glass-blur);
    border: 1px solid var(--glass-edge); box-shadow: var(--glass-shadow); }
  @supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) { .glass { background: rgba(255,255,255,.9); } }
  @media (prefers-reduced-transparency: reduce) { body::before { display: none; } .glass, nav { background: #fff !important; -webkit-backdrop-filter: none; backdrop-filter: none; } }

  nav { position: sticky; top: 0; z-index: 10; background: rgba(255,255,255,.42);
    -webkit-backdrop-filter: var(--glass-blur); backdrop-filter: var(--glass-blur);
    box-shadow: inset 0 -1px 0 rgba(255,255,255,.6), 0 1px 0 rgba(0,0,0,.05); }
  nav .wrap { display: flex; justify-content: space-between; align-items: center; height: 56px; }
  .brand { display: flex; align-items: center; gap: 10px; font-weight: 600; letter-spacing: .14em; font-size: 13px; }
  .lang-toggle { display: inline-flex; align-items: center; gap: 5px; font-size: 15px; padding: 4px 6px; margin: 0 -6px; border-radius: 8px; }
  .lang-toggle:hover { color: var(--green); }

  header.wrap { text-align: center; padding: 88px 24px 40px; }
  h1 { font-size: clamp(38px, 6.5vw, 64px); line-height: 1.08; letter-spacing: -.02em; margin: 0 0 16px; }
  .lead { font-size: clamp(18px, 2.4vw, 22px); color: var(--muted); margin: 0 0 44px; }
  .dock { display: inline-flex; gap: 14px; padding: 12px 16px; border-radius: 30px; flex-wrap: wrap; justify-content: center; }
  .dock a { position: relative; transition: transform .2s cubic-bezier(.2,.8,.2,1); }
  .dock a:hover { transform: translateY(-6px) scale(1.08); }
  .dock img { width: 64px; height: 64px; }
  .dock span { position: absolute; left: 50%; top: -30px; transform: translateX(-50%); font-size: 12px; white-space: nowrap;
    background: rgba(29,29,31,.82); color: #fff; padding: 2px 8px; border-radius: 6px; opacity: 0; pointer-events: none; transition: opacity .15s; }
  .dock a:hover span, .dock a:focus-visible span { opacity: 1; }

  section.wrap { padding-top: 104px; }
  h2.section { font-size: clamp(28px, 4vw, 40px); line-height: 1.15; letter-spacing: -.015em; margin: 0 0 10px; text-align: center; }
  .section-lead { text-align: center; color: var(--muted); margin: 0 auto 44px; font-size: 18px; }
  .group { margin: 0 0 14px; font-size: 13px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
  .group + .grid { margin-bottom: 40px; }
  .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
  .grid.three { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .grid.one { grid-template-columns: minmax(0, 1fr); }
  .card { display: block; border-radius: 22px; padding: 28px; scroll-margin-top: 80px; transition: transform .2s ease, box-shadow .2s ease; }
  a.card:hover { transform: translateY(-2px); box-shadow: var(--glass-shadow), 0 18px 48px rgba(20,40,60,.10); }
  .card .head { display: flex; align-items: center; gap: 16px; margin-bottom: 12px; }
  .card .head img { width: 64px; height: 64px; flex: none; }
  .card h3 { margin: 0; font-size: 22px; line-height: 1.2; }
  .card .kind { margin: 2px 0 0; font-weight: 600; color: #424245; font-size: 15px; }
  .card p { margin: 0; color: var(--muted); font-size: 15.5px; }
  .card .meta { font-size: 13px; margin-top: 14px; color: #6e6e73; }
  .grid.one .card { display: flex; gap: 24px; align-items: center; }
  .grid.one .card .head { margin: 0; flex: none; }
  .more { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
  .more a { display: flex; gap: 16px; align-items: flex-start; border-radius: 18px; padding: 18px 20px; }
  .more img { width: 48px; height: 48px; flex: none; }
  .more h3 { margin: 0; font-size: 17px; }
  .more h3 span { font-size: 13px; font-weight: 600; color: #424245; margin-left: 8px; }
  .more p { margin: 2px 0 0; color: var(--muted); font-size: 14.5px; }
  .more .meta { font-size: 12.5px; margin-top: 4px; }

  .principles .card { padding: 26px; }
  .principles svg { width: 30px; height: 30px; color: var(--green); margin-bottom: 12px; }
  .principles h3 { font-size: 18px; margin-bottom: 4px; }
  .principles .grid { grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 14px; }

  .shipped { max-width: 760px; margin: 0 auto; border-radius: 22px; padding: 8px 0; }
  .shipped a { display: grid; grid-template-columns: 40px 1fr auto; gap: 14px; align-items: center; padding: 14px 24px; }
  .shipped a + a { border-top: 1px solid rgba(0,0,0,.06); }
  .shipped a:hover b { color: var(--green); }
  .shipped img { width: 40px; height: 40px; }
  .shipped b { font-weight: 600; }
  .shipped .what { color: var(--muted); font-size: 15px; display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .shipped time { color: var(--muted); font-size: 14px; white-space: nowrap; }

  .why { padding-top: 112px; text-align: center; }
  .why .eyebrow { font-size: 13px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); margin: 0 0 40px; }
  .why blockquote { max-width: 860px; margin: 0 auto 48px; }
  .why blockquote p { font-size: clamp(30px, 5vw, 52px); line-height: 1.15; letter-spacing: -.02em; font-weight: 600; margin: 0; }
  .why .sig { font-size: 15px; color: var(--muted); margin: 0; }
  .why .dots { display: none; }
  .why.live { height: 300vh; padding-top: 0; max-width: none; }
  .why.live .stage { position: sticky; top: 0; height: 100vh; overflow: hidden; }
  .why.live .eyebrow { position: absolute; top: 16vh; left: 0; right: 0; margin: 0; }
  .why.live blockquote { position: absolute; top: 50%; left: 24px; right: 24px; margin: 0 auto; opacity: 0; transform: translateY(-40%); transition: opacity .5s, transform .5s; }
  .why.live blockquote.on { opacity: 1; transform: translateY(-50%); }
  .why.live .w { color: rgba(29,29,31,.18); transition: color .6s cubic-bezier(.2,.7,.2,1); }
  .why.live blockquote.on .w { color: var(--ink); }
  .why.live .sig { position: absolute; bottom: 16vh; left: 0; right: 0; }
  .why.live .dots { display: flex; flex-direction: column; gap: 10px; position: absolute; right: 24px; top: 50%; transform: translateY(-50%); }
  .why .dots i { width: 6px; height: 6px; border-radius: 50%; background: rgba(29,29,31,.2); transition: background .3s; }
  .why .dots i.on { background: var(--ink); }
  .about { max-width: 760px; margin: 0 auto; border-radius: 22px; padding: 32px; display: flex; gap: 24px; align-items: flex-start; }
  .about img { width: 72px; height: 72px; flex: none; }
  .about p { margin: 0; font-size: 17px; }

  footer { text-align: center; color: var(--muted); font-size: 14px; padding: 96px 24px 56px; }
  footer a { color: var(--green); }
  @media (max-width: 960px) { .principles .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .grid.three { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  @media (max-width: 720px) {
    .grid, .grid.three, .more, .principles .grid { grid-template-columns: minmax(0, 1fr); }
    .grid.one .card { display: block; } .grid.one .card .head { margin-bottom: 12px; }
    header.wrap { padding: 56px 24px 32px; } .dock img { width: 48px; height: 48px; }
    .shipped a { grid-template-columns: 32px 1fr; } .shipped time { display: none; } .shipped img { width: 32px; height: 32px; }
  }
"""

GLOBE = ('<svg width="15" height="15" viewBox="0 0 16 16" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.2">'
         '<circle cx="8" cy="8" r="6.4"/><ellipse cx="8" cy="8" rx="2.8" ry="6.4"/><path d="M1.6 8h12.8M2.6 4.8h10.8M2.6 11.2h10.8"/></g></svg>')

SCRIPTS = r"""<script>
(() => {
  const s = document.querySelector('.why');
  if (!s || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  s.classList.add('live');
  const qs = [...s.querySelectorAll('blockquote')], dots = [...s.querySelectorAll('.dots i')];
  const cjk = '　-〿一-鿿＀-￯';
  const re = new RegExp('[' + cjk + ']|[^\\s' + cjk + ']+\\s*|\\s+', 'g');
  qs.forEach(q => {
    const p = q.querySelector('p');
    p.innerHTML = p.textContent.match(re).map((t, k) => '<span class="w" style="transition-delay:' + k * 60 + 'ms">' + t + '</span>').join('');
  });
  let cur = -1, raf = 0;
  const tick = () => {
    raf = 0;
    const r = s.getBoundingClientRect();
    const i = Math.floor(Math.min(Math.max(-r.top / (r.height - innerHeight), 0), .999) * qs.length);
    if (i === cur) return;
    cur = i;
    qs.forEach((q, k) => q.classList.toggle('on', k === i));
    dots.forEach((d, k) => d.classList.toggle('on', k === i));
  };
  addEventListener('scroll', () => { raf ||= requestAnimationFrame(tick); }, { passive: true });
  addEventListener('resize', tick);
  tick();
})();
</script>
<script>
// The app sites come in eight languages; this page only in English and Chinese.
// Point the app links at the visitor's language when it is one of the other six.
(() => {
  const dirs = { ja: 'ja/', ko: 'ko/', fr: 'fr/', de: 'de/', es: 'es/' };
  let dir = '';
  for (const l of navigator.languages || [navigator.language]) {
    const s = (l || '').toLowerCase();
    if (s.startsWith('zh')) { if (/hant|-tw|-hk|-mo/.test(s)) dir = 'zh-hant/'; break; }
    if (s.startsWith('en')) break;
    if (dirs[s.slice(0, 2)]) { dir = dirs[s.slice(0, 2)]; break; }
  }
  if (!dir) return;
  for (const a of document.querySelectorAll('a[href]')) {
    const m = a.getAttribute('href').match(/^((?:\.\.\/)?(?:clip|leaf|nib|uptick|rill|spool|winnow)\/)(?:zh\/)?$/);
    if (m) a.setAttribute('href', m[1] + dir);
  }
})();
</script>"""


def build(lang, data, rel):
    t = T[lang]
    base = "" if lang == "en" else "../"
    url = SITE + ("" if lang == "en" else "zh/")
    name = lambda k: APPS[k].get("name_zh", APPS[k]["name"]) if lang == "zh" else APPS[k]["name"]
    latest = {k: (rel.get(k) or [None])[0] for k in APPS}

    def meta_line(k):
        d = data[k]
        system = d["operatingSystem"].replace(" (Apple silicon)", "")
        if lang == "zh":
            system = system.replace(" or later", " 或更高").replace("或更高版本", "或更高")
        bits = [t["free"], "GPL-3.0", system]
        if d.get("softwareVersion"):
            bits.insert(0, f'{t["version"]} {d["softwareVersion"]}')
        if latest[k]:
            bits.insert(1, f'{t["updated"]} {short_date(latest[k]["date"], lang)}')
        return " · ".join(bits)

    def card(k, wide=False):
        d = data[k]
        return (f'<a class="card glass" id="{k}" href="{href(k, lang)}">'
                f'<div class="head"><img src="{img(k + ".png", lang)}" width="64" height="64" alt="{esc(name(k))} app icon">'
                f'<div><h3>{esc(name(k))}</h3><p class="kind">{esc(APPS[k]["tag"][lang])}</p></div></div>'
                f'<div><p>{esc(short_description(d["description"], lang))}</p><p class="meta">{esc(meta_line(k))}</p></div></a>')

    groups = []
    for title, keys in GROUPS:
        cls = "grid one" if len(keys) == 1 else ("grid three" if len(keys) == 3 else "grid")
        groups.append(f'<h3 class="group">{esc(title[lang])}</h3><div class="{cls}">' + "".join(card(k) for k in keys) + "</div>")

    more = []
    for m in MORE:
        if m.get("key"):
            k = m["key"]
            more.append(f'<a class="glass" id="{k}" href="{href(k, lang)}"><img src="{img(k + ".png", lang)}" width="48" height="48" alt="">'
                        f'<div><h3>{esc(name(k))}<span>{esc(APPS[k]["tag"][lang])}</span></h3>'
                        f'<p>{esc(short_description(data[k]["description"], lang))}</p><p class="meta">{esc(meta_line(k))}</p></div></a>')
        else:
            h = m["href"] if m["href"].startswith("http") else base + m["href"]
            more.append(f'<a class="glass" href="{h}"><img src="{img(m["icon"], lang)}" width="48" height="48" alt="">'
                        f'<div><h3>{esc(m["name"][lang])}<span>{esc(m["kind"][lang])}</span></h3>'
                        f'<p>{esc(m["text"][lang])}</p><p class="meta">{esc(m["meta"][lang])}</p></div></a>')

    dock = "".join(f'<a href="#{k}"><img src="{img(k + ".png", lang)}" width="64" height="64" alt="{esc(name(k))}"><span>{esc(name(k))}</span></a>' for k in DOCK)

    principles = "".join(
        f'<div class="card glass"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{GLYPHS[key]}</svg>'
        f'<h3>{esc(text[lang][0])}</h3><p>{esc(text[lang][1])}</p></div>' for key, text in PRINCIPLES)

    feed = sorted(((r["date"], k, r) for k, rs in rel.items() for r in rs), key=lambda x: (x[0], x[2]["tag"]), reverse=True)[:6]
    shipped = "".join(
        f'<a href="{esc(r["url"])}"><img src="{img(k + ".png", lang)}" width="40" height="40" alt="">'
        f'<span><b>{esc(name(k))} {esc(r["tag"].lstrip("v"))}</b><span class="what">{esc(headline(r["body"], lang))}</span></span>'
        f'<time datetime="{d}">{esc(short_date(d, lang))}</time></a>' for d, k, r in feed)

    quotes = "".join(f"<blockquote><p>{esc(q)}</p></blockquote>" for q in t["quotes"])
    about = ""
    if SHOW_ABOUT and ABOUT[lang]:
        about = (f'<section class="wrap"><h2 class="section">{esc(t["about_h"])}</h2>'
                 f'<div class="about glass"><img src="{img("seal.svg", lang)}" width="72" height="72" alt="Felix Atelier seal"><p>{esc(ABOUT[lang])}</p></div></section>')

    items = [{"@type": "ListItem", "position": i + 1, "item": {
        "@type": "SoftwareApplication", "name": data[k]["name"], "url": SITE + (APPS[k]["href"]["en"] if isinstance(APPS[k]["href"], dict) else APPS[k]["href"]),
        "description": data[k]["description"], "operatingSystem": data[k]["operatingSystem"],
        "softwareVersion": data[k].get("softwareVersion"), "isAccessibleForFree": True,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "codeRepository": f"https://github.com/chengffei/{APPS[k]['repo']}"}} for i, k in enumerate(DOCK)]
    ld = [
        {"@context": "https://schema.org", "@type": "ItemList", "name": t["title"], "inLanguage": "en" if lang == "en" else "zh-Hans", "itemListElement": items},
        {"@context": "https://schema.org", "@type": "Person", "name": "Felix", "alternateName": "Felix Atelier", "url": SITE,
         "image": SITE + "images/seal.svg", "jobTitle": "Product manager", "sameAs": ["https://github.com/chengffei"]},
    ]
    ld_html = "".join('<script type="application/ld+json">\n' + json.dumps(d, ensure_ascii=False, indent=2) + "\n</script>\n" for d in ld)

    return f"""<!doctype html>
<html lang="{'en' if lang == 'en' else 'zh-Hans'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(t['title'])}</title>
<meta name="description" content="{esc(t['description'])}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{SITE}">
<link rel="alternate" hreflang="zh-Hans" href="{SITE}zh/">
<link rel="alternate" hreflang="x-default" href="{SITE}">
<link rel="alternate" type="text/plain" title="llms.txt" href="{SITE}llms.txt">
<meta name="theme-color" content="#f4f6f8">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(t['title'])}">
<meta property="og:description" content="{esc(t['description'])}">
<meta property="og:image" content="{SITE}{t['og']}">
<meta property="og:locale" content="{t['locale']}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(t['title'])}">
<meta name="twitter:description" content="{esc(t['description'])}">
<meta name="twitter:image" content="{SITE}{t['og']}">
<link rel="icon" type="image/png" href="{base}images/favicon.png">
<link rel="apple-touch-icon" href="{base}images/apple-touch-icon.png">
{ld_html}<style>{GLASS}</style>
</head>
<body>
<nav><div class="wrap"><a class="brand" href="./"><img src="{img('mark.svg', lang)}" width="26" height="26" alt="">FELIX ATELIER</a><a class="lang-toggle" href="{t['toggle_href']}" hreflang="{t['toggle_lang']}" lang="{t['toggle_lang']}">{GLOBE}<span>{t['toggle_name']}</span></a></div></nav>
<main>
<header class="wrap">
  <h1>{esc(t['h1'])}</h1>
  <p class="lead">{esc(t['lead'])}</p>
  <div class="dock glass">{dock}</div>
</header>
<section class="wrap" id="apps">
{''.join(groups)}
<h3 class="group">{esc(t['more'])}</h3>
<div class="more">{''.join(more)}</div>
</section>
<section class="wrap principles">
  <h2 class="section">{esc(t['principles_h'])}</h2>
  <p class="section-lead">{esc(t['principles_lead'])}</p>
  <div class="grid">{principles}</div>
</section>
<section class="wrap">
  <h2 class="section">{esc(t['shipped_h'])}</h2>
  <p class="section-lead">{esc(t['shipped_lead'])}</p>
  <div class="shipped glass">{shipped}</div>
</section>
<section class="wrap why">
  <div class="stage">
    <h2 class="eyebrow">{esc(t['why'])}</h2>
    {quotes}
    <p class="sig">{esc(t['sig'])}</p>
    <div class="dots" aria-hidden="true"><i></i><i></i><i></i></div>
  </div>
</section>
{about}
</main>
<footer>{t['footer']} <time datetime="{TODAY.isoformat()}">{date_label(TODAY.isoformat(), lang)}</time></footer>
{SCRIPTS}
</body>
</html>
"""


def llms(data):
    lines = ["# Free, open-source Mac apps by Felix Atelier", "",
             "> Seven small, native, open-source macOS apps, two Chrome extensions and a set of Kindle wallpapers. None of them needs an account or collects data.",
             "", "## Apps", ""]
    for k in DOCK:
        d = data[k]
        site = SITE + (APPS[k]["href"]["en"] if isinstance(APPS[k]["href"], dict) else APPS[k]["href"])
        site = site.replace("shanhai/en/", "shanhai/")
        lines.append(f"- [{d['name']}]({site}llms.txt): {d['description']} Version {d.get('softwareVersion')}. {d['operatingSystem']}.")
    old = (ROOT / "llms.txt").read_text()
    tail = old[old.index("## Browser extensions"):] if "## Browser extensions" in old else ""
    return "\n".join(lines) + "\n\n" + tail


def main():
    offline = "--offline" in sys.argv
    data = {k: app_data(k, "en") for k in APPS}
    data_zh = {k: app_data(k, "zh") for k in APPS}
    rel = releases(offline)
    (ROOT / "index.html").write_text(build("en", data, rel))
    (ROOT / "zh").mkdir(exist_ok=True)
    (ROOT / "zh/index.html").write_text(build("zh", data_zh, rel))
    (ROOT / "llms.txt").write_text(llms(data))
    sm = (ROOT / "sitemap.xml").read_text()
    sm = re.sub(r"(<loc>https://chengffei\.github\.io/(?:zh/)?</loc>\s*<lastmod>)[^<]+", rf"\g<1>{TODAY.isoformat()}", sm)
    (ROOT / "sitemap.xml").write_text(sm)
    print("built index.html, zh/index.html, llms.txt;", sum(len(v) for v in rel.values()), "releases")


if __name__ == "__main__":
    main()
