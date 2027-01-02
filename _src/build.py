# Builds the monmela.in website so every page shares the same header, footer and styles.
# Usage (from the site folder): python3 _src/build.py      needs: pip install qrcode
#   - Home and download pages: written here, bilingual piece by piece.
#   - Legal pages: _src/pages/<name>.en.html + <name>.bn.html inside the standard card layout.
#   - _src/ is not published: GitHub Pages (Jekyll) skips folders that start with "_".
import datetime
from html import escape as html_escape
import hashlib
import json
import pathlib
import re
from urllib.parse import quote

from art import LOGO, alpana_tile, festoon, hero_art

ROOT = pathlib.Path(__file__).resolve().parent.parent      # the site folder (built files go here)
PAGES = pathlib.Path(__file__).resolve().parent / "pages"  # legal page bodies
SITE = "https://monmela.in"
# Mon Mela is the brand for good (20 Nov 2026), so Google may list every page again.
# True = a "noindex" tag on every page and no sitemap (asks Google to drop the site).
NOINDEX = False
UPDATED_EN = "2 January 2027"
UPDATED_BN = "২ জানুয়ারি ২০২৭"
EMAIL = "monmela.team@gmail.com"

# Android app download (monmela.in/download).
# APK_FILE: the Play-signed universal APK, uploaded to the site repo at this path.
# PLAY_URL: set at public launch, e.g. "https://play.google.com/store/apps/details?id=<package>".
#   Then every download button goes to Google Play and /download redirects there (APK no longer offered).
APK_FILE = "app/mon-mela.apk"
PLAY_URL = "https://play.google.com/store/apps/details?id=com.monmela.app"
# Closed test (until launch): the site is for testers only, so every download button opens the
# app's Google Play page straight away (testers are already in; no group / "become a tester"
# steps). The APK stays on /download under "Can't use Google Play?".
# Empty it to go back to the two-step tester flow below (TEST_GROUP_URL + TEST_JOIN_URL).
TEST_PLAY_URL = "https://play.google.com/store/apps/details?id=com.monmela.app"
# Two-step tester flow, used only while TEST_PLAY_URL is empty: join the group, then become a tester.
# Empty both to hide the Google Play steps and offer only the APK.
TEST_GROUP_URL = "https://groups.google.com/g/mon-mela-testers"
TEST_JOIN_URL = "https://play.google.com/apps/testing/com.monmela.app"

# Shared adda links open the app (Android App Links). APP_SHA256: the app signing key and the
# upload key fingerprints from Play Console → Test and release → App integrity → App signing.
# Public values, not secrets. Empty = no assetlinks.json (links then open this site's adda page).
APP_ID = "com.monmela.app"
APP_SHA256 = []

# HOME_BRAND: another name for the home page only (None = Mon Mela, as on every other page).
HOME_BRAND = None
# The hero's photo (wide, friends, no text on it). Until our own arrives: story photo 6, the ghat at sunset.
HERO_PHOTO = "img/hero-friends.webp"
HERO_PHOTO_FALLBACK = "img/story-3.webp"
# HERO_STYLE "poster": the friends-on-the-ghat poster (img/hero-poster.webp; its old logo and words removed)
# with our own chips, logo and words laid over it. "photo": the photo on the right, words on the left.
HERO_STYLE = "marigold"   # "marigold": yellow hero with the app and pick cards (Dec 2026); "light" / "poster" / "photo": earlier versions

# The "Join us" pages (join, ambassador, partners, creators, host) all send people to ONE Google Form,
# so every application lands in one sheet. The form's first question is "How would you like to be
# part of Mon Mela?" with exactly the ROLES labels below as its options.
# JOIN_FORM_URL: the form's link (…/viewform). JOIN_FORM_ROLE_ENTRY: that question's prefill id, e.g.
# "entry.1234567890" (Form ⋮ → Get pre-filled link → pick an option → copy link → the entry.… part),
# so each page's button arrives with its role already picked. Empty URL = the buttons open an e-mail
# to us instead, with the questions in it.
JOIN_FORM_URL = ""
JOIN_FORM_ROLE_ENTRY = ""
ROLES = {
    "ambassador": "Campus ambassador",
    "partner": "Venue or event partner",
    "creator": "Creator",
    "host": "Adda host",
}

# Our social pages: linked in the footer and listed in the structured data ("sameAs"),
# which tells Google these pages belong to the same Mon Mela.
# None hides one (footer and structured data).
INSTAGRAM_URL = "https://www.instagram.com/monmela.in/"
# Add these when the profiles exist (they join the site's structured data, "sameAs").
YOUTUBE_URL = "https://www.youtube.com/@monmelaapp"
YOUTUBE_HANDLE = "@monmelaapp"
LINKEDIN_URL = ""
INSTAGRAM_HANDLE = "@monmela.in"
FACEBOOK_URL = "https://www.facebook.com/profile.php?id=61596312788249"


NAV = [
    ("./", "Home", "হোম"),
    ("terms.html", "Terms", "শর্তাবলি"),
    ("privacy.html", "Privacy", "প্রাইভেসি"),
    ("delete-account.html", "Delete account", "অ্যাকাউন্ট মুছুন"),
    ("child-safety.html", "Child safety", "শিশু সুরক্ষা"),
    ("download.html", "Download app", "অ্যাপ ডাউনলোড"),
]


def bn_num(n):
    """A number in Bengali digits, e.g. 4 -> ৪."""
    return str(n).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))


def both(en: str, bn: str, tag: str = "span", cls: str = "") -> str:
    """The same text in both languages; site.js shows only the chosen one."""
    c = f"l {cls}".strip()
    return f'<{tag} class="{c}" lang="en">{en}</{tag}><{tag} class="{c}" lang="bn">{bn}</{tag}>'


def asset(name):
    """URL of a local file with a short content hash, e.g. style.css?v=3f2a91c0."""
    return f"{name}?v={hashlib.sha1((ROOT / name).read_bytes()).hexdigest()[:8]}"


def script(name):
    return f'<script src="{asset(name)}" defer></script>'


def head(title_en, title_bn, description, path="", extra=""):
    return f"""<!doctype html>
<html lang="en" data-lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title_en}</title>
<meta name="title-en" content="{title_en}">
<meta name="title-bn" content="{title_bn}">
<meta name="description" content="{description}">
{'<meta name="robots" content="noindex, nofollow">' + chr(10) if NOINDEX else ""}<meta name="theme-color" content="#E6EFE7">
<link rel="canonical" href="{SITE}/{path}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Mon Mela">
<meta property="og:locale" content="en_IN">
<meta property="og:locale:alternate" content="bn_IN">
<meta name="twitter:card" content="summary_large_image">
<meta property="og:title" content="{title_en}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{SITE}/{path}">
<!-- ?v= changes whenever og.png changes, so WhatsApp, Facebook and X fetch the new picture (made by tools/make_og.py) -->
<meta property="og:image" content="{SITE}/{asset("og.png")}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Mon Mela: মন মিললে, বন্ধু মেলে। Friends nearby who love what you love.">
<meta name="twitter:image" content="{SITE}/{asset("og.png")}">
<link rel="icon" href="{asset("favicon.ico")}" sizes="48x48">
<link rel="icon" href="{asset("favicon.svg")}" type="image/svg+xml">
<link rel="apple-touch-icon" href="{asset("apple-touch-icon.png")}">
<link rel="manifest" href="site.webmanifest">
<link rel="preload" href="fonts/anek-bangla-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{asset("style.css")}">
<script src="{asset("site.js")}"></script>
{extra}
</head>"""


def header(on_home=False):
    """Floating top bar on every page: logo, section links, language switch, Download.
    Wide screens: the links sit in the bar. Narrower: a second row under the logo. Phones drop
    Questions (class "wide-only"; it is also in the footer) so the other four fit in one row.
    On the home page the links only scroll; elsewhere they open the home page at that section."""
    prefix = "" if on_home else "./"
    links = '<nav class="top-nav" aria-label="Sections">' + "".join(
        f'<a href="{prefix}#{anchor}"{' class="wide-only"' if anchor == "qa" else ""}>{both(en, bn)}</a>'
        for anchor, en, bn in [("how", "How it works", "কীভাবে"),
                               ("safe", "Safety", "নিরাপত্তা"), ("qa", "Questions", "প্রশ্ন")]) + \
        f'<a href="join.html">{both("Join us", "যুক্ত হোন")}</a></nav>'
    cta = get_app_button("btn btn-primary btn-small top-cta", short=True)
    return f"""<header class="top"><div class="top-inner">
  <a class="brand" href="./">{LOGO}{both("Mon Mela", "মনমেলা")}</a>
  {links}
  <div class="top-end">
    <div class="lang-switch" role="group" aria-label="Language">
      <button type="button" data-lang="en" aria-pressed="true">English</button>
      <button type="button" data-lang="bn" aria-pressed="false">বাংলা</button>
    </div>
    {cta}
  </div>
</div></header>"""


# Simple outline icons for the social links (drawn here, so no third-party scripts load).
INSTAGRAM_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5" '
                  'fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="4" fill="none" '
                  'stroke="currentColor" stroke-width="2"/><circle cx="17.5" cy="6.5" r="1.3" fill="currentColor"/></svg>')
YOUTUBE_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M21.6 7.2a2.6 2.6 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.6 2.6 0 0 0 2.4 7.2C2 8.8 2 12 2 12s0 3.2.4 4.8a2.6 2.6 0 0 0 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.6 2.6 0 0 0 1.8-1.8c.4-1.6.4-4.8.4-4.8s0-3.2-.4-4.8z"/>'
                '<path fill="#FF0000" d="M10 15.2V8.8l5.4 3.2z"/></svg>')
FACEBOOK_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 8h2.5V4.5H14c-2.5 0-4 1.6-4 4.2V11H7.5v3.5H10V21h3.5'
                 'v-6.5H16l.5-3.5h-3V9c0-.6.4-1 1-1z" fill="currentColor"/></svg>')


def social_links():
    """Instagram, Facebook and YouTube as round icon buttons; the name and handle stay in the
    link for screen readers. rel="me" says the pages are ours."""
    items = [(INSTAGRAM_URL, INSTAGRAM_ICON, "Instagram", INSTAGRAM_HANDLE),
             (FACEBOOK_URL, FACEBOOK_ICON, "Facebook", "Mon Mela"),
             (YOUTUBE_URL, YOUTUBE_ICON, "YouTube", YOUTUBE_HANDLE)]
    items = [item for item in items if item[0]]  # only pages that exist
    if not items:
        return ""
    return '<div class="foot-social">' + "".join(
        f'<a class="soc-{name.lower()}" href="{url}" target="_blank" rel="noopener me">{svg}<span>{name}</span><small>{handle}</small></a>'
        for url, svg, name, handle in items) + "</div>"


UP_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M6 11l6-6 6 6"/></svg>'
MAIL_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
             'stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2.5"/>'
             '<path d="M3.5 7.5l8.5 6 8.5-6"/></svg>')


def footer(on_home=False):
    """Footer on every page, flat dark green: the logo and name, the email and Grievance Officer,
    round social icons, the Help links, then Back to top and the copyright line.
    (The section links live in the header.)"""

    def group(title_en, title_bn, items):
        lis = "".join(f'<li><a href="{href}">{both(en, bn)}</a></li>' for href, en, bn in items)
        return f'<div class="foot-col"><h2>{both(title_en, title_bn)}</h2><ul>{lis}</ul></div>'

    help_ = group("Help", "সাহায্য", [
        ("help.html", "Help", "সাহায্য"), ("contact.html", "Contact", "যোগাযোগ"), ("terms.html", "Terms", "শর্তাবলি"), ("privacy.html", "Privacy", "প্রাইভেসি"),
        ("child-safety.html", "Child safety", "শিশু সুরক্ষা"), ("delete-account.html", "Delete account", "অ্যাকাউন্ট মুছুন")])
    return f"""<footer class="site-foot">
  <div class="foot-inner">
    <div class="foot-brand">
      <a class="foot-wm" href="./">{LOGO}<span lang="en">Mon Mela</span></a>
    </div>
    <nav class="foot-cols" aria-label="Footer">
      {help_}
    </nav>
    <div class="foot-write">
      <div class="foot-card">
        <a class="foot-mail-btn" href="mailto:{EMAIL}">{MAIL_ICON}{both("Write to us", "আমাদের লিখুন")}</a>
        <p>{both("Grievance Officer: Dhritisha Palmal", "অভিযোগ আধিকারিক: Dhritisha Palmal")}</p>
      </div>
      {social_links()}
    </div>
  </div>
  <div class="foot-base">
    <p>{both("© 2026 Mon Mela · Made in India", "© ২০২৬ মনমেলা · ভারতে তৈরি")}</p>
  </div>
</footer>"""


def page(file, title_en, title_bn, sub_en, sub_bn, body_en, body_bn):
    html = f"""{head(f"{title_en} · Mon Mela", f"{title_bn} · মনমেলা",
                    "Mon Mela: a Bengali-first friendship app for adults in West Bengal.", file)}
<body class="doc">
{header()}
<section class="hero"><div class="hero-inner">
  <h1>{both(title_en, title_bn)}</h1>
  <p>{both(sub_en, sub_bn)}</p>
</div></section>
<main><article class="card">
<div class="l" lang="en">
{body_en}
</div>
<div class="l" lang="bn">
{body_bn}
</div>
</article></main>
{footer()}
</body>
</html>
"""
    (ROOT / file).write_text(html, encoding="utf-8")


def load(name):
    return (PAGES / name).read_text(encoding="utf-8").replace("{EMAIL}", EMAIL) \
        .replace("{UPDATED_EN}", UPDATED_EN).replace("{UPDATED_BN}", UPDATED_BN)


# ---------------------------------------------------------------- contact page

# Contact (Raja 24 Dec, idea from a reference site): four clear choices. Each email row opens
# the mail app to the one team address with a subject already filled in, so the inbox sorts itself.
CONTACT_ICONS = {
    "mail": MAIL_ICON,
    "safety": ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
               'stroke-linejoin="round" aria-hidden="true"><path d="M12 3l7 3v6c0 4.5-3 7.7-7 9-4-1.3-7-4.5-7-9V6z"/>'
               '<path d="M9 12l2 2 4-4"/></svg>'),
    "bug": ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true"><rect x="7" y="8" width="10" height="12" rx="5"/>'
            '<path d="M12 8v12M7 13H3M21 13h-4M8 9L5 6M16 9l3-3M8 18l-3 3M16 18l3 3M9 5.5a3 3 0 0 1 6 0"/></svg>'),
    "help": ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
             'stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/>'
             '<path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6M12 17.5v.01"/></svg>'),
}
# (icon, link, (title en, bn), (line en, bn), (action en, bn)). Subjects stay in English for sorting.
CONTACT_ROWS = [
    ("mail", f"mailto:{EMAIL}?subject=Question%20or%20feedback",
     ("Write to us", "আমাদের লিখুন"), ("Questions, ideas or feedback", "প্রশ্ন, ভাবনা বা মতামত"), ("Email", "ইমেল")),
    ("safety", f"mailto:{EMAIL}?subject=Safety%20concern",
     ("Safety concern", "নিরাপত্তা নিয়ে চিন্তা"), ("Someone or something worried you", "কেউ বা কিছু আপনাকে চিন্তায় ফেলেছে"),
     ("Report", "জানান")),
    ("bug", f"mailto:{EMAIL}?subject=App%20problem&amp;body=What%20happened%3A%0A%0APhone%20model%3A%0A",
     ("Something not working?", "কিছু কাজ করছে না?"), ("Tell us what happened in the app", "অ্যাপে কী হয়েছে জানান"),
     ("Report", "জানান")),
    ("help", "help.html",
     ("Help", "সাহায্য"), ("Answers to common questions", "সাধারণ প্রশ্নের উত্তর"), ("Open", "খুলুন")),
]


def contact_page():
    def body(i):
        rows = "".join(
            f'<a class="cx-row" href="{href}"><i>{CONTACT_ICONS[icon]}</i>'
            f'<span><b>{title[i]}</b><small>{line[i]}</small></span><em>{action[i]}</em></a>'
            for icon, href, title, line, action in CONTACT_ROWS)
        officer = ("Grievance Officer: Dhritisha Palmal", "অভিযোগ আধিকারিক: Dhritisha Palmal")[i]
        return (f'<div class="cx-list">{rows}</div>\n'
                f'<p class="cx-officer">{officer} · <a href="mailto:{EMAIL}">{EMAIL}</a></p>')
    page("contact.html", "Contact us", "যোগাযোগ",
         "Pick what fits. Each one opens an email to our team.",
         "যেটা দরকার বেছে নিন। প্রতিটা থেকে সরাসরি আমাদের টিমকে ইমেল করা যাবে।",
         body(0), body(1))


# ---------------------------------------------------------------- help page

# Help: the questions real members ask, grouped by topic. Each answer is 1–3 sentences;
# only what the app really does today (check against the current build before editing).
HELP = [
    (("Getting started", "শুরু করা"), [
        (("Who can join Mon Mela?", "মনমেলায় কারা যোগ দিতে পারেন?"),
         ("Anyone aged 18 or older in West Bengal. Your date of birth is checked when you sign up.",
          "পশ্চিমবঙ্গের ১৮ বছর বা তার বেশি বয়সি যে কেউ। সাইন আপের সময় জন্মতারিখ যাচাই করা হয়।")),
        (("Is it free?", "এটা কি ফ্রি?"),
         ("Yes. Mon Mela is free, with no ads.", "হ্যাঁ। মনমেলা ফ্রি, কোনো বিজ্ঞাপন নেই।")),
        (("Why do I sign in with Google?", "Google দিয়ে কেন সাইন ইন করতে হয়?"),
         ("It's quick and safe, with no new password to remember. We get only your name and email, and we never post anything.",
          "দ্রুত আর নিরাপদ, নতুন পাসওয়ার্ড মনে রাখতে হয় না। আমরা শুধু আপনার নাম আর ইমেল পাই, কিছুই পোস্ট করি না।")),
        (("Is there an iPhone app?", "iPhone-এর অ্যাপ আছে?"),
         ("Not yet. Mon Mela is on Android now, and iPhone is coming.", "এখনও নয়। মনমেলা এখন Android-এ আছে, iPhone শিগগিরই আসছে।")),
        (("How do I switch between Bengali and English?", "বাংলা আর ইংরেজির মধ্যে কীভাবে বদলাব?"),
         ("Tap বাংলা / English at the top of the Me tab.", "আমি ট্যাবের ওপরে বাংলা / English-এ ট্যাপ করুন।")),
    ]),
    (("Photo verification", "ছবি যাচাই"), [
        (("How does verification work?", "যাচাই কীভাবে হয়?"),
         ("When you add your profile photo, you also take a live selfie copying the hand sign shown on screen. Our team checks the two together, and verified profiles get a ✓.",
          "প্রোফাইলের ছবি দেওয়ার সময় স্ক্রিনে দেখানো হাতের ভঙ্গি নকল করে একটা লাইভ সেলফিও তুলবেন। আমাদের টিম দুটো একসঙ্গে মিলিয়ে দেখে, যাচাই হলে প্রোফাইলে ✓ বসে।")),
        (("Why do I need to be verified?", "যাচাই কেন দরকার?"),
         ("So everyone you meet is a real person. You see other members only after you're verified.",
          "যাতে যাঁর সঙ্গেই আলাপ হোক, তিনি আসল মানুষ হন। যাচাই হওয়ার পরেই অন্য সদস্যদের দেখতে পাবেন।")),
        (("How long does it take?", "কত সময় লাগে?"),
         ("We check every selfie within 1 hour, from 9 am to 11 pm. Selfies sent at night are checked the next morning, and you get a notification when it's done.",
          "প্রতিটি সেলফি ১ ঘণ্টার মধ্যে দেখে নিই, সকাল ৯টা থেকে রাত ১১টা। রাতে পাঠালে পরদিন সকালে দেখা হয়, আর হয়ে গেলেই নোটিফিকেশন পাবেন।")),
        (("Why does a new photo need a new selfie?", "নতুন ছবির সঙ্গে নতুন সেলফি কেন লাগে?"),
         ("So the person in every photo is really you. Your current photo and ✓ stay until we check the new one. If the new one isn't approved, your old photo stays and the app tells you why.",
          "যাতে প্রতিটা ছবির মানুষটা সত্যিই আপনি হন। নতুনটা দেখা না হওয়া পর্যন্ত এখনকার ছবি আর ✓ থাকে। নতুনটা অনুমোদিত না হলে পুরনো ছবিই থাকে, আর অ্যাপ কারণ জানিয়ে দেয়।")),
        (("What does the app check on my photo?", "অ্যাপ আমার ছবিতে কী দেখে?"),
         ("Before anything is sent, your phone checks for one clear face that is big enough, facing the camera, and not too dark or blurry (and eyes open on the selfie). This happens on your phone: only the yes or no answers come to us, never any face data.",
          "কিছু পাঠানোর আগে আপনার ফোন দেখে নেয়: একটাই পরিষ্কার মুখ, যথেষ্ট বড়, ক্যামেরার দিকে তাকানো, খুব অন্ধকার বা ঝাপসা নয় (আর সেলফিতে চোখ খোলা)। এটা আপনার ফোনেই হয়: আমাদের কাছে আসে শুধু হ্যাঁ বা না, মুখের কোনো তথ্য নয়।")),
        (("My selfie was rejected. What now?", "আমার সেলফি বাতিল হয়েছে। এখন কী করব?"),
         ("Usually the face wasn't clear, the hand signs didn't match, or your profile photos don't clearly show you. Use clear photos of yourself, find good light, and take the selfie again from the Me tab.",
          "সাধারণত মুখ পরিষ্কার ছিল না, হাতের ভঙ্গি মেলেনি, বা প্রোফাইলের ছবিতে আপনাকে স্পষ্ট দেখা যায় না। নিজের পরিষ্কার ছবি দিন, ভালো আলোয় আমি ট্যাব থেকে আবার সেলফি তুলুন।")),
    ]),
    (("People and waves", "মানুষ আর হাত নাড়া"), [
        (("Why don't I see anyone in People?", "বন্ধু ট্যাবে কাউকে দেখাচ্ছে না কেন?"),
         ("Check three things: you're verified, your profile and quiz are complete (at least 7 answers), and your filters aren't too narrow. New people arrive every morning.",
          "তিনটে জিনিস দেখুন: আপনি যাচাই হয়েছেন, প্রোফাইল আর কুইজ পুরো (অন্তত ৭টা উত্তর), আর ফিল্টার খুব সরু নয়। রোজ সকালে নতুন মানুষ আসে।")),
        (("How many people do I see each day?", "রোজ কতজনকে দেখব?"),
         ("Everyone who's photo verified and fits your filters, best match first, 20 at a time as you scroll. To see only people who open the app often, turn on Active in the last month in Filters.",
          "ছবি ভেরিফায়েড আর আপনার ফিল্টারে মেলে এমন সবাইকে, যাঁর সঙ্গে মিল সবচেয়ে বেশি তিনি আগে, স্ক্রোল করলে ২০ জন করে। যাঁরা নিয়মিত অ্যাপ খোলেন শুধু তাঁদের দেখতে চাইলে ফিল্টারে \"গত এক মাসে সক্রিয়\" চালু করুন।")),
        (("What does the match % mean?", "মিল % মানে কী?"),
         ("How well your quiz answers fit each other's, both ways. The chips under the photo show what you share.",
          "দুজনের কুইজের উত্তর দুদিক থেকে কতটা মেলে। ছবির নিচের চিপগুলোয় দেখা যায় কোথায় মিল।")),
        (("What are Adda cards?", "আড্ডা কার্ড কী?"),
         ("Up to 3 short answers to fun prompts, like \"Cha or coffee?\" or \"Best phuchka in Kolkata is…\", shown on your profile. Add them in Me, then Edit profile. Friends can tap Reply to start a chat about one, and others can send a friend request with it.",
          "মজার কিছু প্রশ্নের বড়জোর ৩টে ছোট উত্তর, যেমন \"চা না কফি?\" বা \"কলকাতার সেরা ফুচকা…\", যা আপনার প্রোফাইলে দেখায়। আমি → প্রোফাইল এডিট-এ যোগ করুন। বন্ধুরা \"উত্তর দিন\"-এ ট্যাপ করে সেটা নিয়ে চ্যাট শুরু করতে পারেন, অন্যরা সেটা দিয়ে ফ্রেন্ড রিকোয়েস্ট পাঠাতে পারেন।")),
        (("What's the difference between a wave and a friend request?", "হাত নাড়া আর ফ্রেন্ড রিকোয়েস্টের পার্থক্য কী?"),
         ("If you both wave at each other, the chat opens. You can also send a friend request, and the chat opens when they accept.",
          "দুজনেই একে অপরকে হাত নাড়লে চ্যাট খুলে যায়। চাইলে ফ্রেন্ড রিকোয়েস্টও পাঠাতে পারেন, উনি রাজি হলে চ্যাট খোলে।")),
        (("Where do I see waves and friend requests?", "হাত নাড়া আর ফ্রেন্ড রিকোয়েস্ট কোথায় দেখব?"),
         ("At the top of the People tab, under Waiting for you. The number on the People tab shows how many are waiting, and See all opens them.",
          "বন্ধু ট্যাবের একদম ওপরে, \"আপনার অপেক্ষায়\"-তে। বন্ধু ট্যাবের ওপরের সংখ্যা বলে কতগুলো অপেক্ষা করছে, আর \"সব দেখুন\"-এ সবগুলো খোলে।")),
        (("Can people find me by name?", "কেউ কি নাম দিয়ে আমাকে খুঁজে পাবেন?"),
         ("Only if you turn on Let people find me by name, in Me, then Safety. It's off at first. Then photo-verified members can tap 🔍 in People, type the first 3 or more letters of your first name and wave at you. They see your first name, age, district and photo, never your full name. You can search up to 20 times a day.",
          "শুধু যদি আমি → নিরাপত্তা-তে \"নাম দিয়ে আমাকে খুঁজে পাওয়া যাবে\" চালু করেন। শুরুতে এটা বন্ধ থাকে। চালু করলে ছবি ভেরিফায়েড সদস্যরা বন্ধু ট্যাবে 🔍-এ ট্যাপ করে আপনার নামের প্রথম অংশের অন্তত ৩টে অক্ষর লিখে খুঁজে হাত নাড়তে পারেন। তাঁরা দেখেন আপনার নামের প্রথম অংশ, বয়স, জেলা আর ছবি, পুরো নাম কখনও নয়। দিনে ২০ বার পর্যন্ত খোঁজা যায়।")),
    ]),
    (("Chats and addas", "চ্যাট আর আড্ডা"), [
        (("Why can't I message someone?", "কাউকে মেসেজ করতে পারছি না কেন?"),
         ("A chat opens only when both of you say yes. Until then, they can't message you either.",
          "দুজনেই রাজি হলে তবেই চ্যাট খোলে। তার আগে উনিও আপনাকে মেসেজ করতে পারবেন না।")),
        (("Can I send photos or voice notes?", "ছবি বা ভয়েস মেসেজ পাঠানো যায়?"),
         ("Not for now. Chats are text only, for everyone's safety.", "আপাতত না। সবার নিরাপত্তার জন্য চ্যাটে শুধু লেখা।")),
        (("What is an Adda Table?", "আড্ডা টেবিল কী?"),
         ("A small meet-up of 3 to 10 people at a public place. A photo-verified member hosts it with a topic, place, time and seats, and the host decides who joins.",
          "কোনো পাবলিক জায়গায় ৩ থেকে ১০ জনের ছোট একটা আড্ডা। ছবি ভেরিফায়েড কেউ বিষয়, জায়গা, সময় আর আসন ঠিক করে আড্ডা ডাকেন, কে আসবেন সেটা ঠিক করেন হোস্ট।")),
        (("I asked to join an adda. What happens next?", "আড্ডায় যোগ দিতে চেয়েছি। এরপর কী?"),
         ("The host sees your request and accepts or declines it. You'll get a notification, and the adda shows in your Adda tab.",
          "হোস্ট আপনার অনুরোধ দেখে রাজি হন বা না করেন। আপনি নোটিফিকেশন পাবেন, আর আড্ডাটা আপনার আড্ডা ট্যাবে দেখাবে।")),
        (("How do I delete a message or see who saw it?", "মেসেজ কীভাবে মুছব, বা কে দেখেছে কীভাবে জানব?"),
         ("In an adda chat, press and hold a message. Seen by shows who has read it. Delete removes it for everyone (your own messages within 1 hour; the host can delete any message) or only from your phone. The host can also pin one message for everyone.",
          "আড্ডার চ্যাটে মেসেজটা চেপে ধরুন। \"কে কে দেখেছে\"-তে দেখবেন কে পড়েছেন। \"মুছে ফেলুন\" দিয়ে সবার জন্য মোছা যায় (নিজের মেসেজ ১ ঘণ্টার মধ্যে, হোস্ট যেকোনো সময়), বা শুধু নিজের ফোন থেকে। হোস্ট একটা মেসেজ সবার জন্য পিনও করতে পারেন।")),
        (("How do I pin or archive a chat?", "চ্যাট কীভাবে পিন বা আর্কাইভ করব?"),
         ("In the Chats tab, press and hold a chat. Pin keeps up to 3 chats at the top. Archive moves a chat to Archived at the bottom, and a new message brings it back.",
          "চ্যাট ট্যাবে চ্যাটটা চেপে ধরুন। পিন করলে ৩টে পর্যন্ত চ্যাট ওপরে থাকে। আর্কাইভ করলে চ্যাট নিচে আর্কাইভে চলে যায়, নতুন মেসেজ এলে আবার ফিরে আসে।")),
        (("Can I hide when I've read a message?", "মেসেজ পড়েছি কিনা লুকোনো যায়?"),
         ("Yes. In Me, then Safety, turn off Show when I've read messages. Friends then don't see ✓✓ or your name in Seen by, and you don't see theirs either.",
          "হ্যাঁ। আমি → নিরাপত্তা-তে \"মেসেজ পড়েছি কিনা দেখাবে\" বন্ধ করুন। তখন বন্ধুরা ✓✓ বা \"কে দেখেছে\"-তে আপনার নাম দেখবেন না, আপনিও ওঁদেরটা দেখবেন না।")),
        (("What is the 🔥 next to a friend's name?", "বন্ধুর নামের পাশে 🔥 কী?"),
         ("Your friendship streak: how many days in a row you both chatted or played a game together. It shows from 3 days. After 8 pm, ⏳ means today doesn't count yet: say hi or play a game before midnight to keep it going.",
          "আপনাদের বন্ধুত্বের টানা দিন: পরপর কত দিন দুজনেই চ্যাট করেছেন বা একসঙ্গে খেলেছেন। ৩ দিন হলে দেখায়। রাত ৮টার পরে ⏳ মানে আজকের দিনটা এখনও গোনা হয়নি: ধারা ধরে রাখতে মাঝরাতের আগে একটু হাই বলুন বা একটা খেলা হয়ে যাক।")),
        (("What are friendship milestones?", "বন্ধুত্বের মাইলফলক কী?"),
         ("At 1 week, 1 month, 100 days and 1 year of friendship, a card shows at the bottom of your chat for 3 days, for both of you. Close it with ✕, or tap Play a game.",
          "বন্ধুত্বের ১ সপ্তাহ, ১ মাস, ১০০ দিন আর ১ বছরে চ্যাটের নিচে ৩ দিনের জন্য একটা কার্ড দেখায়, দুজনেরই। ✕ দিয়ে বন্ধ করুন, বা \"একটা খেলা হোক\"-এ ট্যাপ করুন।")),
        (("What is Your week on Mon Mela?", "\"Mon Mela-য় আপনার সপ্তাহ\" কী?"),
         ("On Sundays and Mondays, a card at the top of Chats shows your week: new friends, games won, your best 🔥 streak and Teer days. Only you see it. Share makes a picture with numbers only, no names or photos, and ✕ hides it until next week.",
          "রবি আর সোমবার চ্যাট ট্যাবের ওপরে একটা কার্ডে আপনার সপ্তাহ দেখায়: নতুন বন্ধু, জেতা খেলা, সেরা 🔥 টানা দিন আর তীর খেলার দিন। শুধু আপনিই দেখেন। শেয়ার করলে শুধু সংখ্যার একটা ছবি তৈরি হয়, কোনো নাম বা ছবি নয়, আর ✕ দিলে পরের সপ্তাহ পর্যন্ত লুকিয়ে থাকে।")),
        (("How do I mute an adda chat?", "আড্ডার চ্যাট কীভাবে মিউট করব?"),
         ("In the adda chat, tap ⋮, then Mute, and choose 8 hours, 1 week or until you turn it back on. Only message notifications stop; news about the adda, like approvals, changes and \"starting soon\", still comes.",
          "আড্ডার চ্যাটে ⋮-এ ট্যাপ করে মিউট বাছুন, তারপর ৮ ঘণ্টা, ১ সপ্তাহ বা যতক্ষণ না আবার চালু করেন। শুধু মেসেজের নোটিফিকেশন বন্ধ হয়; আড্ডার খবর (অনুমতি, বদল, \"শুরু হচ্ছে\") তবুও আসে।")),
        (("Can I type Bengali with English letters?", "ইংরেজি অক্ষরে বাংলা লেখা যায়?"),
         ("Yes. Tap অ in the message box and type in English letters, like kemon acho. The Bengali shows above the box; tap it to use it. Your phone remembers the choice. A few words may not come out right yet.",
          "হ্যাঁ। মেসেজ বক্সে অ-তে ট্যাপ করে ইংরেজি অক্ষরে লিখুন, যেমন kemon acho। বক্সের ওপরে বাংলাটা দেখাবে; ট্যাপ করলে বসে যাবে। ফোন আপনার পছন্দ মনে রাখে। কিছু শব্দ এখনও ঠিক না আসতে পারে।")),
        (("How do I tell my family where I'm going?", "কোথায় যাচ্ছি, বাড়ির লোককে কীভাবে জানাব?"),
         ("On a plan you said yes to, or an adda you're in, tap Share my plan. It shares the place and time with only your friend's first name, through WhatsApp or any app you choose.",
          "যে প্ল্যানে আপনি রাজি, বা যে আড্ডায় আছেন, সেখানে \"আমার প্ল্যান শেয়ার করুন\"-এ ট্যাপ করুন। জায়গা আর সময় যায়, বন্ধুর শুধু নামের প্রথম অংশ সহ, WhatsApp বা আপনার পছন্দের যেকোনো অ্যাপে।")),
        (("What happens if an adda is cancelled?", "আড্ডা বাতিল হলে কী হয়?"),
         ("The host picks a reason, like Weather or Not enough people, and can add a few words. Everyone at the table gets a notification with the reason, and the adda shows as cancelled. Our team may also cancel an adda that breaks the rules.",
          "হোস্ট একটা কারণ বাছেন, যেমন আবহাওয়া বা যথেষ্ট লোক নেই, চাইলে দু-এক কথাও লেখেন। টেবিলের সবাই কারণসহ নোটিফিকেশন পান, আর আড্ডাটা বাতিল হিসেবে দেখায়। নিয়ম ভাঙলে আমাদের টিমও আড্ডা বাতিল করতে পারে।")),
    ]),
    (("Games and Top players", "খেলা আর সেরা খেলোয়াড়"), [
        (("What is Teer?", "তীর কী?"),
         ("A puzzle you play on your own, in the Games tab. Tap an arrow and it slides out along its line if nothing is in its way; clear the board to win. You have 3 hearts ❤️: a blocked tap costs one, and when all 3 are gone the board starts again. Each level gives you 2 hints. There's a new daily puzzle for all of Bengal each day, and endless levels.",
          "খেলা ট্যাবে একা খেলার একটা ধাঁধা। কোনো তীরে ট্যাপ করুন, সামনে কিছু না থাকলে সেটা নিজের রেখা ধরে বোর্ড থেকে বেরিয়ে যাবে; বোর্ড ফাঁকা করলেই জিত। আপনার ৩টে ❤️: আটকে থাকা তীরে ট্যাপ করলে একটা যায়, তিনটেই গেলে বোর্ড আবার শুরু থেকে। প্রতি লেভেলে ২টো হিন্ট। রোজ সারা বাংলার জন্য একটা নতুন ধাঁধা, আর অগুনতি লেভেল।")),
        (("How does the daily Teer ranking work?", "রোজের তীরের তালিকা কীভাবে চলে?"),
         ("Your first finish of the day counts. A wrong tap adds 10 seconds, and so does a hint. If your hearts run out, the board starts again and your clock keeps running. Teer today, also a tab in Top players, lists the fastest photo-verified players who are on Top players, with first names only.",
          "দিনে প্রথমবার শেষ করাটাই ধরা হয়। ভুল ট্যাপে ১০ সেকেন্ড যোগ হয়, হিন্টেও ১০ সেকেন্ড। ❤️ শেষ হলে বোর্ড আবার শুরু থেকে, ঘড়ি চলতেই থাকে। \"আজকের তীর\" (সেরা খেলোয়াড়ের একটা ট্যাবও) তালিকায় থাকেন সবচেয়ে দ্রুত ছবি ভেরিফায়েড খেলোয়াড়রা, যাঁরা সেরা খেলোয়াড় তালিকায় আছেন, শুধু নামের প্রথম অংশ সহ।")),
        (("How do I play a game?", "খেলা কীভাবে খেলব?"),
         ("Open a chat with a friend and tap the game button, or start one from the Games tab. You can play Ludo, Tic-Tac-Toe, Connect 4, Dots & Boxes, Penalty Shootout, Hand Cricket and Stone Paper, and play any of them against the computer to practise. Your friend accepts the invite, then you go first. In an adda's group chat, tap 🎲 to play Ludo with people at the table. Everyone playing needs to be photo verified. Teer you can play on your own, verified or not.",
          "বন্ধুর সঙ্গে চ্যাট খুলে খেলার বোতামে ট্যাপ করুন, বা খেলা ট্যাব থেকে শুরু করুন। লুডো, কাটাকুটি, চার মেলাও, বিন্দু-ঘর, পেনাল্টি শুটআউট, হ্যান্ড ক্রিকেট আর পাথর কাগজ খেলা যায়, আর অভ্যাসের জন্য যেকোনোটা কম্পিউটারের সঙ্গেও। বন্ধু আমন্ত্রণে রাজি হলে প্রথম চাল আপনার। আড্ডার গ্রুপ চ্যাটে 🎲-এ ট্যাপ করে টেবিলের লোকেদের সঙ্গে লুডো খেলুন। যাঁরা খেলবেন সবার ছবি ভেরিফায়েড হতে হবে। তীর একাই খেলা যায়, ভেরিফায়েড হোন বা না হোন।")),
        (("How does Ludo work on Mon Mela?", "মনমেলায় লুডো কীভাবে চলে?"),
         ("2 to 4 friends play live, about a minute a turn. Mon Mela rolls the dice for everyone, and every 6 rolls you get each number once, so it's less luck and more skill. You start with one token already out. The game starts when everyone joins; after 5 minutes the one who started can begin with whoever joined.",
          "২ থেকে ৪ জন বন্ধু লাইভ খেলেন, এক চালে প্রায় এক মিনিট। সবার ছক্কা মন মেলা ফেলে, আর প্রতি ৬ বারে প্রত্যেক সংখ্যা একবার করে ওঠে, তাই ভাগ্য কম, বুদ্ধি বেশি। শুরু থেকেই একটা গুটি বাইরে থাকে। সবাই যোগ দিলে খেলা শুরু; ৫ মিনিট পরে যিনি শুরু করেছেন তিনি যাঁরা এসেছেন তাঁদের নিয়েই শুরু করতে পারেন।")),
        (("What if someone doesn't move in Ludo?", "লুডোয় কেউ চাল না দিলে কী হবে?"),
         ("When the time runs out, Mon Mela moves for them. After 3 missed turns in a row they're out and finish last. Leaving the game also puts you last.",
          "সময় পেরোলে মন মেলা ওঁর হয়ে চাল দেয়। পরপর ৩ বার না খেললে উনি বাদ পড়েন আর শেষে থাকেন। খেলা ছেড়ে দিলেও আপনি শেষে থাকবেন।")),
        (("How do Ludo rooms work?", "লুডো রুম কীভাবে চলে?"),
         ("In the Games tab, tap Create room on Ludo and share the link or the 6-letter code. Up to 4 photo-verified players join with Join with code. The host starts once 2 or more are in (with 4 it starts by itself), and the room closes if the game hasn't started in 30 minutes. If you aren't friends, you see only first names and photos, and there's no chat. After the game you can add each other as friends.",
          "খেলা ট্যাবে লুডোতে \"রুম বানান\"-এ ট্যাপ করে লিংক বা ৬ অক্ষরের কোড পাঠান। ছবি ভেরিফায়েড ৪ জন পর্যন্ত \"কোড দিয়ে যোগ দিন\"-এ এসে যোগ দেন। ২ জন বা বেশি এলে হোস্ট খেলা শুরু করেন (৪ জন হলে নিজেই শুরু হয়), আর ৩০ মিনিটে খেলা শুরু না হলে রুম বন্ধ হয়ে যায়। বন্ধু না হলে শুধু নামের প্রথম অংশ আর ছবি দেখা যায়, কোনো চ্যাট নেই। খেলার পরে একে অপরকে বন্ধু হিসেবে যোগ করতে পারেন।")),
        (("What if my friend doesn't move?", "বন্ধু চাল না দিলে কী হবে?"),
         ("Each move has 30 seconds, and the clock runs only while you both have the game open. If time runs out on your move, you lose. If your friend closes the game, they get a reminder after a day, and after 3 days without a move they lose. You can also give up any time, and the other player wins.",
          "এক চালে ৩০ সেকেন্ড, আর ঘড়ি চলে শুধু যখন দুজনেই খেলাটা খুলে রেখেছেন। নিজের চালে সময় ফুরোলে আপনি হারবেন। বন্ধু খেলা বন্ধ করে দিলে এক দিন পরে রিমাইন্ডার পান, আর ৩ দিনেও চাল না দিলে তিনি হারেন। যেকোনো সময় হার মানাও যায়, তখন অন্যজন জেতেন।")),
        (("Can I practise on my own?", "একা অনুশীলন করা যায়?"),
         ("Yes. Open any game from the Games tab and tap Play the computer. Pick Easy or Hard. There's no clock, and these games never count for Top players.",
          "হ্যাঁ। খেলা ট্যাব থেকে যেকোনো খেলা খুলে কম্পিউটারের সঙ্গে খেলুন-এ ট্যাপ করুন। সহজ বা কঠিন বেছে নিন। কোনো ঘড়ি নেই, আর এই খেলাগুলো সেরা খেলোয়াড় তালিকায় গোনা হয় না।")),
        (("What is Top players?", "সেরা খেলোয়াড় কী?"),
         ("A list of the best players across Bengal, all time and this week. It ranks by how often you win, not how many games you play: a draw counts as half a win, and everyone starts as if they had played 10 games and won 5, so one lucky win can't put you on top. Only your first 10 games a day with the same friend count. You join after 2 games, with your first name and a small photo. It updates every 5 minutes. The Skill games list counts Tic-Tac-Toe, Connect 4 and Dots & Boxes; Ludo, Penalty Shootout, Hand Cricket and Stone Paper each have their own list.",
          "সারা বাংলার সেরা খেলোয়াড়দের তালিকা, সব সময়ের আর এই সপ্তাহের। কটা খেলা খেলেছেন তা নয়, কত বার জিতেছেন তার হার দেখে র‍্যাঙ্ক হয়: ড্র মানে অর্ধেক জয়, আর সবাই শুরু করেন যেন ১০টা খেলায় ৫টা জিতেছেন, তাই একটা ভাগ্যের জয়ে কেউ শীর্ষে যায় না। একই বন্ধুর সঙ্গে দিনে প্রথম ১০টা খেলাই গোনা হয়। ২টো খেলার পরে আপনি নামের প্রথম অংশ আর ছোট ছবি নিয়ে তালিকায় আসেন। প্রতি ৫ মিনিটে আপডেট হয়। বুদ্ধির খেলার তালিকায় গোনা হয় কাটাকুটি, চার মেলাও আর বিন্দু-ঘর; লুডো, পেনাল্টি শুটআউট, হ্যান্ড ক্রিকেট আর পাথর কাগজের প্রত্যেকটার আলাদা তালিকা।")),
        (("How do I share a win?", "জয় কীভাবে শেয়ার করব?"),
         ("When you win a game with a friend, tap Share your win at the end. Mon Mela makes a picture for a Story or a post, with your photo, the score and your friend's first name only. It's made on your phone and goes only where you send it.",
          "বন্ধুর সঙ্গে খেলায় জিতলে শেষে \"জয়টা শেয়ার করুন\"-এ ট্যাপ করুন। মনমেলা স্টোরি বা পোস্টের জন্য একটা ছবি বানিয়ে দেয়, তাতে থাকে আপনার ছবি, স্কোর আর বন্ধুর নামের শুধু প্রথম অংশ। ছবিটা আপনার ফোনেই তৈরি হয়, আর শুধু আপনি যেখানে পাঠান সেখানেই যায়।")),
        (("What is the Sunday Teer hour?", "রবিবারের তীর-ঘণ্টা কী?"),
         ("Every Sunday from 8 to 9 pm, everyone gets the same bigger Teer puzzle, with one try each. The clock starts when you tap Start and keeps running even if you leave; a wrong tap adds 10 seconds, and so does a hint. The fastest player wins the 🏹 Teer champion badge for a week, announced in the Community just after 9 pm. It's for photo-verified members.",
          "প্রতি রবিবার রাত ৮টা থেকে ৯টা সবাই একই বড় তীরের ধাঁধা পান, প্রত্যেকে একবারই সুযোগ। \"শুরু করুন\"-এ ট্যাপ করলে ঘড়ি চালু হয়, বেরিয়ে গেলেও চলতে থাকে; ভুল ট্যাপে ১০ সেকেন্ড যোগ হয়, হিন্টেও ১০ সেকেন্ড। সবচেয়ে দ্রুত যিনি, তিনি এক সপ্তাহের জন্য 🏹 তীর চ্যাম্পিয়ন ব্যাজ পান, রাত ৯টার একটু পরে কমিউনিটিতে জানানো হয়। শুধু ছবি ভেরিফায়েড সদস্যদের জন্য।")),
        (("Can I get a Teer reminder?", "তীরের রিমাইন্ডার পাওয়া যায়?"),
         ("Yes, if you've played Teer in the last 2 weeks. At about 7:30 pm, only on days you haven't solved it, you get one reminder. Turn it off in Me, then Account, then Teer reminder.",
          "হ্যাঁ, গত ২ সপ্তাহে তীর খেলে থাকলে। সন্ধে ৭:৩০ নাগাদ, শুধু যেদিন তীর মেলাননি, একটা রিমাইন্ডার আসে। বন্ধ করতে আমি → অ্যাকাউন্ট → তীর রিমাইন্ডার।")),
        (("How do I hide myself from Top players?", "সেরা খেলোয়াড় তালিকা থেকে নিজেকে কীভাবে লুকোব?"),
         ("Open Top players from the Games tab and turn off Show me on Top players, at the bottom of the list. You're removed at once. Nobody can open your profile or message you from the list.",
          "খেলা ট্যাব থেকে সেরা খেলোয়াড় খুলুন, তালিকার একদম নিচে \"সেরা খেলোয়াড় তালিকায় আমাকে দেখাও\" বন্ধ করুন। সঙ্গে সঙ্গে সরে যাবেন। তালিকা থেকে কেউ আপনার প্রোফাইল খুলতে বা মেসেজ করতে পারেন না।")),
    ]),
    (("Learn", "শিখি"), [
        (("What is the Learn tab?", "শিখি ট্যাব কী?"),
         ("A few minutes of learning a day: Speed Maths, an English Word of the Day, 10 Reasoning puzzles and a 10-question GK Quiz. It's open to everyone, even before photo verification.",
          "রোজ কয়েক মিনিট শেখা: অঙ্কের দৌড়, ইংরেজির আজকের শব্দ, ১০টা রিজনিংয়ের ধাঁধা আর ১০ প্রশ্নের সাধারণ জ্ঞান। সবার জন্য খোলা, ছবি যাচাইয়ের আগেও।")),
        (("How does Speed Maths work?", "অঙ্কের দৌড় কীভাবে খেলে?"),
         ("20 quick sums, adding and taking away, each with its own timer: 8 seconds at level 1 (7 + 5), 10 at level 2 (48 − 9), 15 at level 3 (63 + 28) and 20 at level 4 (245 − 87). Two right in a row takes you up a level; a miss takes you down one. A right answer scores the level (1 to 4), plus 1 if you answer within half the time. Miss one and you see the right answer and a quick tip.",
          "২০টা ছোট যোগ-বিয়োগ, প্রতিটার নিজের সময়: লেভেল ১-এ ৮ সেকেন্ড (7 + 5), লেভেল ২-এ ১০ (48 − 9), লেভেল ৩-এ ১৫ (63 + 28) আর লেভেল ৪-এ ২০ (245 − 87)। পরপর ২টো ঠিক হলে লেভেল বাড়ে, ভুল হলে এক ধাপ কমে। ঠিক উত্তরে লেভেলের সমান পয়েন্ট (১ থেকে ৪), আর অর্ধেক সময়ের মধ্যে উত্তর দিলে আরও ১। ভুল হলে সঙ্গে সঙ্গে ঠিক উত্তর আর একটা ছোট টিপ দেখতে পান।")),
        (("Why does only one round a day count?", "দিনে একটা রাউন্ডই কেন গোনা হয়?"),
         ("So it's fair: everyone at the same level gets the same sums that day, and only your first round counts. Our server checks each answer and its time, so stay in the app until the end; a round left in the middle isn't counted. Practise as much as you like, with or without the timer, or race the computer. Practice is never sent to us.",
          "যাতে সবার জন্য সমান হয়: একই দিনে একই লেভেলে সবাই একই অঙ্ক পান, আর শুধু প্রথম রাউন্ডটাই গোনা হয়। আমাদের সার্ভার প্রতিটা উত্তর আর তার সময় যাচাই করে, তাই শেষ না হওয়া পর্যন্ত অ্যাপে থাকুন; মাঝপথে ছেড়ে গেলে রাউন্ড গোনা হয় না। যত খুশি অনুশীলন করুন, সময় ধরে বা সময় ছাড়া, বা কম্পিউটারের সঙ্গে দৌড়ান। অনুশীলন কখনও আমাদের কাছে আসে না।")),
        (("Who is on the Speed Maths leaderboard?", "অঙ্কের দৌড়ের তালিকায় কারা থাকেন?"),
         ("Photo-verified members, for today and this week (this week adds up each day from Monday). It shows a first name with its first letter, never a photo, and nobody can open a profile from it. If you're not verified yet, you see where you would be. Turning off Show me on Top players (in the Games tab) hides you from this list too.",
          "ছবি ভেরিফায়েড সদস্যরা, আজকের আর এই সপ্তাহের (সোমবার থেকে রোজের পয়েন্ট যোগ হয়)। তালিকায় থাকে নামের প্রথম অংশ আর তার প্রথম অক্ষর, কখনও ছবি নয়, আর সেখান থেকে কারও প্রোফাইল খোলা যায় না। ভেরিফায়েড না হলে দেখবেন আপনি কত নম্বরে থাকতেন। খেলা ট্যাবে \"সেরা খেলোয়াড় তালিকায় আমাকে দেখাও\" বন্ধ করলে এই তালিকা থেকেও সরে যাবেন।")),
        (("How does the Word of the Day work?", "আজকের শব্দ কীভাবে কাজ করে?"),
         ("Each day, one useful English word: how to say it (in Bengali letters), its meaning in Bengali and English, an example, and similar and opposite words. Then up to 4 quick questions on today's word and words from 1, 3 and 7 days before, so they stick. No timer and no scores.",
          "রোজ একটা কাজের ইংরেজি শব্দ: কীভাবে বলবেন (বাংলা অক্ষরে), বাংলা আর ইংরেজিতে মানে, একটা উদাহরণ, আর একই রকম ও উল্টো শব্দ। তারপর আজকের শব্দ আর ১, ৩ ও ৭ দিন আগের শব্দ নিয়ে বড়জোর ৪টে ছোট প্রশ্ন, যাতে মনে থাকে। কোনো ঘড়ি নেই, কোনো স্কোর নেই।")),
        (("How do Reasoning and the GK Quiz work?", "রিজনিং আর সাধারণ জ্ঞান কীভাবে কাজ করে?"),
         ("Each day, 10 Reasoning puzzles (number series, codes and more) and 10 general knowledge questions, in English or Bengali, whichever language your app is in. Pick an answer and see a one-line reason why it's right. No timer and no leaderboard.",
          "রোজ ১০টা রিজনিংয়ের ধাঁধা (সংখ্যার সারি, সংকেত আর আরও কিছু) আর সাধারণ জ্ঞানের ১০টা প্রশ্ন, অ্যাপ যে ভাষায় আছে সেই ভাষায়, বাংলা বা ইংরেজি। উত্তর বেছে নিন, এক লাইনে দেখুন কেন সেটা ঠিক। কোনো ঘড়ি নেই, কোনো তালিকা নেই।")),
        (("What are My mistakes and the learning streak?", "আমার ভুল আর শেখার স্ট্রিক কী?"),
         ("Sums, words and questions you missed wait in My mistakes until you get them right. Your streak counts the days in a row you did at least one of the four tasks; all four on one day makes a full day ⭐. If you have a streak and haven't done anything by 8 pm, you get one reminder. Turn it off with Me, then Account, then Daily reminder.",
          "যে অঙ্ক, শব্দ আর প্রশ্ন ভুল হয়েছে, সেগুলো \"আমার ভুল\"-এ থাকে, যতক্ষণ না ঠিক করছেন। স্ট্রিক গোনে পরপর কত দিন চারটে কাজের অন্তত একটা করেছেন; একই দিনে চারটেই হলে পুরো দিন ⭐। স্ট্রিক চলছে অথচ রাত ৮টা পর্যন্ত কিছু করেননি, তখন একটা রিমাইন্ডার আসে। বন্ধ করতে আমি → অ্যাকাউন্ট → রোজকার রিমাইন্ডার।")),
    ]),
    (("Mon Mela Community", "মনমেলা কমিউনিটি"), [
        (("What is the Mon Mela Community?", "মনমেলা কমিউনিটি কী?"),
         ("One chat where members talk with our team, plus Ideas, where you suggest features and vote for the ones you want. It's pinned at the top of the Chats tab; press and hold it to mute it there.",
          "একটা চ্যাট, যেখানে সদস্যরা আমাদের টিমের সঙ্গে কথা বলেন, আর আইডিয়া, যেখানে নতুন কিছুর প্রস্তাব দেন আর পছন্দেরগুলোয় ভোট দেন। চ্যাট ট্যাবের একদম ওপরে পিন করা থাকে; চেপে ধরে সেখানে মিউট করা যায়।")),
        (("Why is the Community only for verified members?", "কমিউনিটি শুধু ভেরিফায়েড সদস্যদের জন্য কেন?"),
         ("So everyone there is a real person. Names in the Community can't be opened, and nobody can message you privately from it.",
          "যাতে সেখানে সবাই আসল মানুষ হন। কমিউনিটিতে নাম খোলা যায় না, আর সেখান থেকে কেউ আপনাকে আলাদা মেসেজ করতে পারেন না।")),
        (("Why can't I post in the Community right now?", "এখন কমিউনিটিতে লিখতে পারছি না কেন?"),
         ("After an important notice, our team sometimes lets only the team post for a while, so the notice isn't lost. The bar at the bottom shows until when. You can still react and vote in polls.",
          "জরুরি নোটিশের পরে আমাদের টিম কখনও কিছুক্ষণের জন্য শুধু টিম লিখবে এমন করে দেয়, যাতে নোটিশটা হারিয়ে না যায়। নিচের বারে দেখায় কতক্ষণ। রিঅ্যাক্ট আর পোলে ভোট তখনও দিতে পারবেন।")),
        (("What is the notice at the top of the Community?", "কমিউনিটির ওপরের নোটিশটা কী?"),
         ("An important message from our team. It stays at the top until you tap Got it.",
          "আমাদের টিমের একটা জরুরি বার্তা। \"বুঝেছি\"-তে ট্যাপ না করা পর্যন্ত ওপরে থাকে।")),
    ]),
    (("Safety", "নিরাপত্তা"), [
        (("How do I block or report someone?", "কাউকে ব্লক বা রিপোর্ট কীভাবে করব?"),
         ("Open their profile or chat, tap the ⋮ menu, and choose Block or Report. A block hides you from each other completely.",
          "ওঁর প্রোফাইল বা চ্যাট খুলে ⋮ মেনুতে ট্যাপ করে ব্লক বা রিপোর্ট বাছুন। ব্লক করলে আপনারা একে অপরকে আর দেখতে পাবেন না।")),
        (("What happens after I report?", "রিপোর্ট করার পর কী হয়?"),
         ("Our team reviews every report, the serious ones first. We reply within 24 hours and resolve within 7 days, and intimate or fake images are removed within 2 hours. They're never told who reported them.",
          "আমাদের টিম প্রতিটা রিপোর্ট দেখে, গুরুতরগুলো আগে। ২৪ ঘণ্টার মধ্যে উত্তর দিই, ৭ দিনের মধ্যে সমাধান করি, আর অন্তরঙ্গ বা ভুয়ো ছবি ২ ঘণ্টার মধ্যে সরাই। কে রিপোর্ট করেছেন, সেটা কখনও জানানো হয় না।")),
        (("Why does the app ask before I share my number?", "নম্বর দেওয়ার আগে অ্যাপ জিজ্ঞেস করে কেন?"),
         ("When a message looks like a phone number, an Instagram or WhatsApp ID, an email or a link, Mon Mela asks first, so you share contact details only when you really trust someone. Tap Edit to change it, or Send anyway. Your friend sees a safety tip under it.",
          "মেসেজে ফোন নম্বর, Instagram বা WhatsApp আইডি, ইমেইল বা লিংক আছে মনে হলে মনমেলা আগে জিজ্ঞেস করে, যাতে কাউকে সত্যিই বিশ্বাস করলে তবেই যোগাযোগের তথ্য দেন। বদলাতে \"বদলাব\", নয়তো \"তবুও পাঠান\"। বন্ধু মেসেজটার নিচে একটা সাবধানতার টিপ দেখেন।")),
        (("I got a message from the Mon Mela team. Is it real?", "মনমেলা টিম থেকে মেসেজ এসেছে। এটা কি আসল?"),
         ("Messages from our team show as Mon Mela team, with 🛡️, in Chats, and you can reply there. We may write to ask you to fix your name or photos. We never ask for money, OTPs or passwords.",
          "আমাদের টিমের মেসেজ চ্যাট ট্যাবে 🛡️ সহ \"মনমেলা টিম\" নামে দেখায়, আর সেখানেই উত্তর দিতে পারেন। নাম বা ছবি ঠিক করতে বলার জন্য আমরা লিখতে পারি। আমরা কখনও টাকা, OTP বা পাসওয়ার্ড চাই না।")),
        (("Tips for meeting someone the first time", "প্রথম দেখা করার আগে কয়েকটা কথা"),
         ("Meet in a busy public place, tell a friend where you're going, and travel on your own. In an emergency call 112, or 181 for the women's helpline.",
          "লোকজন থাকে এমন পাবলিক জায়গায় দেখা করুন, কোথায় যাচ্ছেন কোনো বন্ধুকে জানান, আর নিজে যাতায়াত করুন। বিপদে ১১২-এ ফোন করুন, মহিলা হেল্পলাইন ১৮১।")),
        (("What is \"Reached home safely?\"", "\"নিরাপদে বাড়ি পৌঁছেছেন?\" কী?"),
         ("From 2 hours after an adda starts, the host and everyone at the table see this card on the adda, for a day. I'm home safe shares a quick message with family or friends. I need help calls 112 (women also see 181), and guests can report the adda from there.",
          "আড্ডা শুরুর ২ ঘণ্টা পর থেকে এক দিন, হোস্ট আর টেবিলের সবাই আড্ডার পাতায় এই কার্ডটা দেখেন। \"আমি নিরাপদে বাড়ি পৌঁছেছি\" দিয়ে বাড়ির লোক বা বন্ধুকে ছোট একটা মেসেজ পাঠানো যায়। \"আমার সাহায্য দরকার\" থেকে ১১২-এ ফোন করা যায় (মহিলারা ১৮১-ও দেখেন), আর অতিথিরা সেখান থেকে আড্ডাটা রিপোর্টও করতে পারেন।")),
    ]),
    (("Account and app", "অ্যাকাউন্ট আর অ্যাপ"), [
        (("Why does Mon Mela need my location?", "মনমেলার লোকেশন কেন লাগে?"),
         ("To suggest people near you and show roughly how far they are, like \"4–5 km away\". Only your approximate location is used, rounded to about 2 km, and nobody sees where you are.",
          "কাছাকাছি মানুষ সাজেস্ট করতে আর তাঁরা মোটামুটি কত দূরে, যেমন \"৪–৫ কিমি দূরে\", তা দেখাতে। শুধু আনুমানিক লোকেশন ব্যবহার হয়, প্রায় ২ কিমিতে গোল করে, আর আপনি কোথায় তা কেউ দেখে না।")),
        (("The app says a fake location app is on", "অ্যাপ বলছে নকল লোকেশন অ্যাপ চালু আছে"),
         ("Mon Mela doesn't work with fake GPS apps, so nobody can pretend to be somewhere else. Turn the app off, and turn off Mock location in your phone's Developer options. Your location can also change only a few times a day.",
          "নকল GPS অ্যাপ দিয়ে মনমেলা চলে না, যাতে কেউ অন্য জায়গায় আছেন বলে ভান করতে না পারেন। ওই অ্যাপটা বন্ধ করুন, আর ফোনের ডেভেলপার অপশনে Mock location বন্ধ করুন। দিনে কয়েকবারের বেশি লোকেশন বদলানো যায় না।")),
        (("How do I change my photos, name or bio?", "ছবি, নাম বা পরিচয় কীভাবে বদলাব?"),
         ("Go to Me, then Edit profile. A new photo comes with a quick selfie. If your date of birth is wrong, write to us.",
          "আমি ট্যাবে গিয়ে প্রোফাইল এডিট করুন। নতুন ছবির সঙ্গে একটা সেলফি লাগে। জন্মতারিখ ভুল থাকলে আমাদের লিখুন।")),
        (("Why can't I change my name?", "নাম বদলাতে পারছি না কেন?"),
         ("To keep names real, you can change your name freely until you're photo verified, and once after that. Names can't have numbers, emoji or symbols, a one-letter first name, or nicknames like King or Boss. If it needs fixing again, write to us from Help.",
          "নাম আসল রাখতে, ছবি যাচাই না হওয়া পর্যন্ত যতবার খুশি নাম বদলানো যায়, তারপর একবার। নামে সংখ্যা, ইমোজি বা চিহ্ন, এক অক্ষরের প্রথম নাম, বা King, Boss-এর মতো ডাকনাম চলে না। আবার ঠিক করতে হলে Help থেকে আমাদের লিখুন।")),
        (("Can I take a break?", "কিছুদিনের বিরতি নেওয়া যায়?"),
         ("Yes. Pause your profile in Account and you stop appearing in People. Your chats stay.",
          "হ্যাঁ। অ্যাকাউন্টে প্রোফাইল পজ করলে আপনাকে আর কারও মানুষ ট্যাবে দেখাবে না। চ্যাট থেকে যাবে।")),
        (("Is there a dark mode?", "ডার্ক মোড আছে?"),
         ("Yes. In Me, then Account, turn on Dark mode for evening colours that are easier on the eyes at night. It's saved only on that phone.",
          "হ্যাঁ। আমি → অ্যাকাউন্ট-এ ডার্ক মোড চালু করুন: সন্ধ্যার রং, রাতে চোখের আরাম। শুধু ওই ফোনে সেভ থাকে।")),
        (("What do founding members get?", "প্রথম দিকের সদস্যরা কী পান?"),
         ("Invite 10 friends who join with your invite link and get photo verified, and you earn the 🌱 Founding member badge with your own number, like #37. You also get a gold ring round your photo on your profile and in chats, a gold chat background, green-and-gold dice in Ludo, and a gold outline and 🌱 tag in the Community.",
          "আপনার ইনভাইট লিংক দিয়ে ১০ জন বন্ধু মনমেলায় এসে ছবি যাচাই করালে আপনি পান 🌱 প্রথম দিকের সদস্য ব্যাজ, নিজের নম্বর সমেত, যেমন #37। সঙ্গে প্রোফাইলে আর চ্যাটে ছবির চারপাশে সোনালি রিং, চ্যাটে সোনালি ব্যাকগ্রাউন্ড, লুডোয় সবুজ-সোনালি ছক্কা, আর কমিউনিটিতে সোনালি রেখা ও 🌱 চিহ্ন।")),
        (("How do I delete my account?", "অ্যাকাউন্ট কীভাবে মুছব?"),
         ('Go to Me, then Account, then Delete account. It removes your profile, photos and chats. <a href="delete-account.html">More on deleting</a>.',
          'আমি → অ্যাকাউন্ট → অ্যাকাউন্ট মুছুন। এতে প্রোফাইল, ছবি আর চ্যাট মুছে যায়। <a href="delete-account.html">বিস্তারিত</a>।')),
        (("It says \"This email can't be used on Mon Mela\"", "বলছে \"এই ইমেল Mon Mela-য় ব্যবহার করা যাবে না\""),
         ("That email belonged to an account our team removed for a fake name, fake photos or abuse, so it can't join again. If you think this is a mistake, write to us from that email.",
          "ওই ইমেলের অ্যাকাউন্টটা ভুয়ো নাম, ভুয়ো ছবি বা খারাপ ব্যবহারের জন্য আমাদের টিম সরিয়ে দিয়েছে, তাই আবার যোগ দেওয়া যায় না। ভুল হয়েছে মনে হলে ওই ইমেল থেকে আমাদের লিখুন।")),
        (("I'm not getting notifications", "নোটিফিকেশন আসছে না"),
         ("On your phone, open Settings, then Apps, then Mon Mela, and turn notifications on. Also check that battery saver isn't stopping the app.",
          "ফোনের সেটিংস → অ্যাপ → মনমেলা-তে গিয়ে নোটিফিকেশন চালু করুন। ব্যাটারি সেভার অ্যাপ আটকাচ্ছে কি না, সেটাও দেখুন।")),
        (("The app keeps asking me to update", "অ্যাপ বারবার আপডেট করতে বলছে"),
         ("Update Mon Mela from the Play Store. If Play shows no update yet, wait a few hours and try again; Google sends updates out gradually.",
          "Play Store থেকে মনমেলা আপডেট করুন। Play-তে আপডেট না দেখালে কয়েক ঘণ্টা পরে আবার দেখুন, Google ধাপে ধাপে আপডেট পাঠায়।")),
    ]),
]


def help_page():
    """help.html: every Help question, grouped, in both languages, with FAQ markup for Google."""
    def body(lang):
        i = 0 if lang == "en" else 1
        out = []
        for title, items in HELP:
            qs = "".join(f"<details><summary>{q[i]}</summary><p>{a[i]}</p></details>" for q, a in items)
            out.append(f'<section class="help-group"><h2>{title[i]}</h2>{qs}</section>')
        still = ("Still stuck? Write to us at", "এখনও সমস্যা? আমাদের লিখুন")[i]
        out.append(f'<p class="help-still">{still} <a href="mailto:{EMAIL}">{EMAIL}</a></p>')
        return "\n".join(out)
    page("help.html", "Help", "সাহায্য", "Answers to common questions about Mon Mela",
         "মনমেলা নিয়ে সাধারণ প্রশ্নের উত্তর", body("en"), body("bn"))
    # FAQ structured data (English), so Google can show answers for searches like "Mon Mela verification".
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q[0],
         "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a[0])}}
        for _, items in HELP for q, a in items]}
    path = ROOT / "help.html"
    path.write_text(path.read_text(encoding="utf-8").replace(
        "</head>", f'<script type="application/ld+json">{json.dumps(faq, ensure_ascii=False)}</script>\n</head>', 1),
        encoding="utf-8")


# ---------------------------------------------------------------- home page

# "Matched by what you share": your answers, and the people match.js matches you with in turn
# (the figure as built shows the first). Each person: who, their six answers, the ones you share
# (3 or 4, in the order they sit in the overlap), the match %, and the caption. The hero card's
# "Why you match" shows the first person's shared answers too.
VENN_YOU = [("Prinsep Ghat", "প্রিন্সেপ ঘাট"), ("Early riser", "ভোরে ওঠা"), ("Durga Puja", "দুর্গাপুজো"),
            ("Mishti doi", "মিষ্টি দই"), ("Feluda", "ফেলুদা"), ("Puri trips", "পুরী")]
VENN_PEOPLE = [
    {"who": ("Someone in Howrah", "হাওড়ার কেউ"), "score": 86,
     "items": [("Night owl", "রাত জাগা"), ("Prinsep Ghat", "প্রিন্সেপ ঘাট"), ("Durga Puja", "দুর্গাপুজো"),
               ("Football", "ফুটবল"), ("Mishti doi", "মিষ্টি দই"), ("Feluda", "ফেলুদা")],
     "shared": ["Prinsep Ghat", "Durga Puja", "Mishti doi", "Feluda"],
     "caption": ("You both love Prinsep Ghat, Durga Puja, mishti doi and Feluda: an 86% match.",
                 "দুজনেই প্রিন্সেপ ঘাট, দুর্গাপুজো, মিষ্টি দই আর ফেলুদা ভালোবাসেন: ৮৬% মিল।")},
    {"who": ("Someone in Siliguri", "শিলিগুড়ির কেউ"), "score": 78,
     "items": [("Trekking", "ট্রেকিং"), ("Early riser", "ভোরে ওঠা"), ("Momos", "মোমো"),
               ("Feluda", "ফেলুদা"), ("Cricket", "ক্রিকেট"), ("Mishti doi", "মিষ্টি দই")],
     "shared": ["Early riser", "Feluda", "Mishti doi"],
     "caption": ("You're both early risers who love Feluda and mishti doi: a 78% match.",
                 "দুজনেই ভোরে ওঠেন, ফেলুদা আর মিষ্টি দই ভালোবাসেন: ৭৮% মিল।")},
    {"who": ("Someone in Durgapur", "দুর্গাপুরের কেউ"), "score": 71,
     "items": [("Films", "সিনেমা"), ("Puri trips", "পুরী"), ("Night owl", "রাত জাগা"),
               ("Prinsep Ghat", "প্রিন্সেপ ঘাট"), ("Football", "ফুটবল"), ("Mishti doi", "মিষ্টি দই")],
     "shared": ["Prinsep Ghat", "Mishti doi", "Puri trips"],
     "caption": ("You both love Prinsep Ghat, mishti doi and trips to Puri: a 71% match.",
                 "দুজনেই প্রিন্সেপ ঘাট, মিষ্টি দই আর পুরী বেড়াতে ভালোবাসেন: ৭১% মিল।")},
]


def venn_rows(n, middle, step):
    """y of n lines spaced `step` apart, centred on `middle` (shared in the overlap, the rest at the sides)."""
    return [middle - (n - 1) * step / 2 + k * step for k in range(n)]


def venn():
    """Two people's quiz answers as overlapping circles: the overlap is what they share.
    Same idea as the logo (two rings, marigold where they meet).
    Geometry: circles r=120 at x=170 and x=270, so the overlap (lens) spans x 150-290.
    data-venn carries the answers and people for match.js, which animates the matching."""
    first = VENN_PEOPLE[0]
    you_only = [item for item in VENN_YOU if item[0] not in first["shared"]]
    them_only = [item for item in first["items"] if item[0] not in first["shared"]]
    shared = [next(item for item in VENN_YOU if item[0] == en) for en in first["shared"]]
    data = html_escape(json.dumps({"you": VENN_YOU, "people": VENN_PEOPLE}, ensure_ascii=False), quote=True)
    def words(x, ys, items, cls=""):
        # One <text> per language for each line; site.js/CSS hide the other language.
        if not isinstance(ys, list):
            ys = [ys]
        out = []
        for i, (en, bn) in enumerate(items):
            dy = ys[i]
            out.append(f'<text x="{x}" y="{dy}" class="l {cls}" lang="en">{en}</text>'
                       f'<text x="{x}" y="{dy}" class="l {cls}" lang="bn">{bn}</text>')
        return "".join(out)

    return f"""<figure class="venn" data-venn="{data}">
<svg viewBox="0 0 440 320" aria-hidden="true">
  <defs><clipPath id="in-left"><circle cx="170" cy="170" r="120"/></clipPath></defs>
  <g class="who">
    {words(102, 30, [("You", "আপনি")])}
    {words(338, 30, [first["who"]])}
  </g>
  <circle class="ring ring-left" cx="170" cy="170" r="120"/>
  <circle class="ring ring-right" cx="270" cy="170" r="120"/>
  <g class="lens"><circle cx="270" cy="170" r="120" clip-path="url(#in-left)"/></g>
  <g class="side">
    {words(102, venn_rows(len(you_only), 176, 26), you_only)}
    {words(338, venn_rows(len(them_only), 176, 26), them_only)}
  </g>
  <g class="shared">
    {words(220, venn_rows(len(shared), 154 if len(shared) == 3 else 150, 26 if len(shared) == 3 else 24), shared)}
  </g>
  <g class="score">{words(220, 230, [(f"{first['score']}% match", f"{bn_num(first['score'])}% মিল")])}</g>
</svg>
<figcaption>{both(*first["caption"])}</figcaption>
<button class="venn-next" type="button" hidden>{both("Try someone else", "অন্য কাউকে দেখুন")}</button>
</figure>"""


def icon(name):
    paths = {
        "chat": '<path d="M5 6h14v9H9l-4 3z"/>',
        "people": '<circle cx="9" cy="9" r="3"/><circle cx="16" cy="10" r="2.5"/><path d="M3.5 19c.8-3 3-4.5 5.5-4.5s4.7 1.5 5.5 4.5M14 15c2.4-.4 4.6.8 5.5 3.5"/>',
        "badge": '<circle cx="12" cy="12" r="9"/><path d="M8 12.3l2.6 2.5L16 9.5"/>',
        "flag": '<path d="M6 21V4M6 4h11l-2.5 4L17 12H6"/>',
        "phone": '<path d="M7 3h3l1.5 4.5-2 1.3a11 11 0 0 0 5.7 5.7l1.3-2L21 14v3a2 2 0 0 1-2 2A16 16 0 0 1 5 5a2 2 0 0 1 2-2z"/>',
        "pin": '<path d="M12 21s-6-5.5-6-11a6 6 0 0 1 12 0c0 5.5-6 11-6 11z"/><circle cx="12" cy="10" r="2.2"/>',
        "heart": '<path d="M12 20s-7.5-4.6-7.5-10.2A4.2 4.2 0 0 1 12 7.4a4.2 4.2 0 0 1 7.5 2.4C19.5 15.4 12 20 12 20z"/>',
        "lock": '<rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
        "adult": '<circle cx="12" cy="12" r="9.5"/><text x="12" y="15" text-anchor="middle">18+</text>',
        "cap": '<path d="M2.5 9.5L12 5l9.5 4.5L12 14z"/><path d="M6.5 11.5v4c1.5 1.5 3.5 2.2 5.5 2.2s4-.7 5.5-2.2v-4M21.5 9.5v5"/>',
        "award": '<circle cx="12" cy="9" r="5"/><path d="M9 13.5L7.5 21l4.5-2.5 4.5 2.5-1.5-7.5"/>',
        "star": '<path d="M12 3.5l2.6 5.3 5.8.8-4.2 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8-4.2-4.1 5.8-.8z"/>',
        "spark": '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5L18 18M18 6l-2.5 2.5M8.5 15.5L6 18"/>',
        "cup": '<path d="M5 9h11v5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5z"/><path d="M16 11h1.5a2.5 2.5 0 0 1 0 5H16M8 3.5c0 1.5 1.5 1.5 1.5 3M12 3.5c0 1.5 1.5 1.5 1.5 3"/>',
        "ball": '<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5v17M3.5 12h17M6 6c3 2 3 10 0 12M18 6c-3 2-3 10 0 12"/>',
        "fest": '<path d="M4 20l4-12 8 8z"/><path d="M14 4v2M18 6l-1.5 1.5M20 10h-2"/>',
        "music": '<path d="M9 18V6l11-2v12"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>',
        "food": '<path d="M7 3v8M4.5 3v5a2.5 2.5 0 0 0 5 0V3M7 11v10M17 21V3c-2.5 1.5-3.5 4.5-3.5 8h3.5"/>',
        "travel": '<path d="M3 14l18-7-4 13-5-5-4 2 1-4z"/>',
        "book": '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5z"/><path d="M4 20.5A2.5 2.5 0 0 1 6.5 18H20v3H6.5"/>',
    }
    return f'<svg viewBox="0 0 24 24" class="icon" aria-hidden="true">{paths[name]}</svg>'


# App screens shown in the phone mockups: file, alt text en/bn.
# Drawn by tools/make_app_screens.py in the app's new look (the app gets it before the Play Store release);
# after that, real screenshots can replace them (tools/prep_screens.py).
SCREENS = {
    "welcome": ("img/app-welcome.webp", "Mon Mela welcome screen with Continue with Google",
                "মনমেলার শুরুর স্ক্রিন, Google দিয়ে লগইন"),
    "looking": ("img/app-looking-for.webp", "Picking what you are looking for: adda, foodie, books and movies, the Puja gang",
                "কী খুঁজছেন বেছে নেওয়া: আড্ডা, খাওয়াদাওয়া, বই আর সিনেমা, পুজোর দল"),
    "quiz": ("img/app-quiz.webp", "Friendship quiz question 9 of 12: Your Durga Puja style?",
             "বন্ধুত্বের কুইজ, ১২টার মধ্যে ৯ নম্বর প্রশ্ন: দুর্গাপুজোয় আপনি কেমন?"),
    "picks": ("img/app-picks.webp", "People for you today: Riti from Howrah, 86% match, and where your minds meet",
              "আজকের মানুষ: হাওড়ার রীতি, ৮৬% মিল, আর কোথায় মনের মিল"),
}


def shot_height(src):
    """Height of an app screenshot at width 720 (renders are 720x1560, older ones 720x1520)."""
    try:
        from PIL import Image
        w, h = Image.open(ROOT / src).size
        return round(h * 720 / w)
    except Exception:
        return 1520


def phone(key, cls="", lazy=True, alt=True):
    """A phone frame around one app screen. alt=False for decorative copies."""
    src, alt_en, _ = SCREENS[key]
    loading = ' loading="lazy"' if lazy else ""
    alt_text = alt_en if alt else ""
    return (f'<div class="phone {cls}"><div class="screen">'
            f'<img src="{asset(src)}" alt="{alt_text}" width="720" height="{shot_height(src)}"{loading}></div></div>')  # ?v= → new screenshot shows at once


def adda_card(cls, title_en, title_bn, when_en, when_bn, taken, seats, tag=None, full=True):
    """An Adda Table card in the app's style (decorative, for the Adda Tables band).
    full=False: a short card peeking out from behind (title, time and seats only).
    A full card also carries the later states of its button, seat count and note; motion.js plays
    them (ask -> request sent -> you're in). Without it only the first state shows."""
    def seats_text(n):
        return both(f"{n} of {seats} seats taken", f"{bn_num(seats)}টার মধ্যে {bn_num(n)}টা জায়গা ভরা")

    # The dot right after the taken ones is "yours": it fills when the host says yes.
    dots = "".join(f'<i class="{"on" if n < taken else "yours" if n == taken and full else ""}"></i>'
                   for n in range(seats))
    tag_html = f'<p class="ac-tag">{both(*tag)}</p>' if tag else ""
    count = (f'<span class="st st-ask">{seats_text(taken)}</span><span class="st st-in">{seats_text(taken + 1)}</span>'
             if full else seats_text(taken))
    rest = f"""
  <p class="ac-host">{icon("badge")}{both("Host is photo verified", "আয়োজক ছবি-যাচাই করা")}</p>
  <span class="ac-btn"><span class="st st-ask">{both("Ask for a seat", "জায়গা চান")}</span><span class="st st-wait"><i class="ac-pulse"></i>{both("Request sent", "অনুরোধ পাঠানো হয়েছে")}</span><span class="st st-in">{both("You're in! Group chat open", "জায়গা পেলেন! গ্রুপ চ্যাট খোলা")}</span></span>
  <p class="ac-note"><span class="st st-ask">{both("Exact spot shared once the host says yes", "আয়োজক রাজি হলে ঠিক জায়গা জানানো হবে")}</span><span class="st st-in">{both("Exact spot: the phuchka stall at Gariahat crossing", "ঠিক জায়গা: গড়িয়াহাট মোড়ের ফুচকার দোকান")}</span></p>""" if full else ""
    return f"""<div class="adda-card {cls}">
  {tag_html}<p class="ac-title">{both(title_en, title_bn)}</p>
  <p class="ac-when">{both(when_en, when_bn)}</p>
  <div class="ac-seats"><span class="ac-dots">{dots}</span><span class="ac-count">{count}</span></div>{rest}
</div>"""


# The story section: three moments of one friendship (cut from six, Nov 2026, to keep the page short).
# Pictures: img/story-1…3.webp, 1600 x 900 photos
# (supplied Nov 2026; they replaced the drawings by tools/make_story.py). Also used on the Join us cards.
# (big title in Bengali, its English line, text in English, text in Bengali, picture alt text)
STORY = [
    ("নতুন শহর", "A new city",
     "New job, new city, and evenings at the window. Everyone is busy, and there's no one to share a bhaar of cha with.",
     "নতুন চাকরি, নতুন শহর, সন্ধেগুলো কাটে জানলার ধারে। সবাই ব্যস্ত, এক ভাঁড় চা খাওয়ার সঙ্গী নেই।",
     "A young man at his desk at night looks out of the window at Howrah Bridge under a full moon"),
    ("একটা হ্যালো", "A hello",
     "Mon Mela shows someone nearby who also loves café adda and the hills. A wave, a wave back, and the chat opens.",
     "মনমেলা দেখাল কাছেই এমন একজনকে, যিনিও ক্যাফের আড্ডা আর পাহাড় ভালোবাসেন। হাত নাড়া, উত্তরে হাত নাড়া, আর চ্যাট খুলে গেল।",
     "Friends laughing at a cafe table in the evening, a phone on the table in front"),
    ("প্রথম আড্ডা", "The first adda",
     "Saturday, 5 pm, the para tea stall. Two cups of cha became six, and nobody looked at the time.",
     "শনিবার, বিকেল ৫টা, পাড়ার চায়ের দোকান। দু'ভাঁড় চা গড়াল ছ'ভাঁড়ে, ঘড়ি দেখল না কেউ।",
     "Six friends on a bench at a lit tea stall in the evening, a tram passing behind"),
]


def story_section():
    """Three chapters. Phones (and no JavaScript): each chapter is a picture card with its text.
    Wide screens with story.js: the pictures sit in one sticky frame on the right and cross-fade
    as each chapter scrolls past on the left."""
    chapters, frame, dots = [], [], []
    # Where each photo's people are, so the 3:2 frame keeps them in view (CSS object-position).
    focus = ["80% 50%", "60% 50%", "50% 55%", "45% 55%", "55% 55%", "55% 60%"]
    for i, (title_bn, title_en, en, bn, alt) in enumerate(STORY):
        src = asset(f"img/story-{i + 1}.webp")
        pos = f' style="object-position: {focus[i]}"'
        cta = ""
        chapters.append(
            f'<li class="chapter" data-i="{i}">'
            f'<figure class="ch-pic"><img src="{src}" alt="{alt}" width="1600" height="900"{pos} loading="lazy" decoding="async"></figure>'
            f'<div class="ch-text"><h3><span class="ch-bn" lang="bn">{title_bn}</span>'
            f'<span class="ch-en l" lang="en">{title_en}</span></h3><p>{both(en, bn)}</p>{cta}</div></li>')
        frame.append(f'<img class="sf-pic{" on" if i == 0 else ""}" src="{src}" alt="" width="1600" height="900"{pos} loading="lazy" decoding="async">')
        dots.append(f'<span{" class=\"on\"" if i == 0 else ""}></span>')
    return f"""<section class="story" aria-labelledby="story-h">
    <div class="story-head">
      <h2 id="story-h">{both("A story of friendship", "একটা বন্ধুত্বের গল্প")}</h2>
      <p>{both("Three small moments, the way friendships start in Bengal.", "তিনটে ছোট মুহূর্ত, বাংলায় যেভাবে বন্ধুত্ব শুরু হয়।")}</p>
    </div>
    <div class="story-body">
      <ol class="story-chapters">{"".join(chapters)}</ol>
      <div class="story-frame" aria-hidden="true"><div class="sf-pics">{"".join(frame)}</div><div class="sf-dots">{"".join(dots)}</div></div>
    </div>
  </section>"""


# ---------------------------------------------------------------- home page pieces (Nov 2026 redesign)

# Three short marigold strokes, like a hand-drawn "shine" mark beside a heading.
SPARK = ('<svg class="spark" viewBox="0 0 40 40" aria-hidden="true"><path d="M20 4v9M6 12l6 6M34 12l-6 6"/></svg>')
# A brush-stroke underline under the hero's Bengali line.
SWOOSH = ('<svg class="swoosh" viewBox="0 0 300 20" preserveAspectRatio="none" aria-hidden="true">'
          '<path d="M4 15C80 5 180 3 296 9"/></svg>')

# The five feature cards' drawings: flat shapes in the site's colours (viewBox 96 x 72).
GIVES_ART = {
    # three friends, arms round each other
    "people": '<path d="M14 66c0-16 6-26 14-26s14 10 14 26z" fill="#F5B023"/><path d="M54 66c0-16 6-26 14-26s14 10 14 26z" fill="#D9482B"/>'
              '<path d="M34 66c0-18 6-29 14-29s14 11 14 29z" fill="#0F766E"/>'
              '<circle cx="28" cy="25" r="8" fill="#8D5524"/><circle cx="48" cy="21" r="8.5" fill="#A0673A"/><circle cx="68" cy="25" r="8" fill="#6B3E1F"/>'
              '<path d="M20 24a8 8 0 0 1 16-2c-5-3-11-2-16 2z" fill="#13201E"/><path d="M39.5 20a8.5 8.5 0 0 1 17-1c-5-3-12-3-17 1z" fill="#13201E"/>'
              '<path d="M60 25a8 8 0 0 1 16-3c-2 4-2 10 1 14-6-1-12-5-17-11z" fill="#13201E"/>',
    # a small round table with two bhaars of cha, and seats around it
    "table": '<ellipse cx="48" cy="40" rx="30" ry="9" fill="#0F766E"/><rect x="45" y="44" width="6" height="20" rx="2" fill="#115E59"/>'
             '<rect x="34" y="62" width="28" height="5" rx="2.5" fill="#115E59"/>'
             '<path d="M36 24h10l-2 12h-6z" fill="#C2552D"/><path d="M52 22h10l-2 13h-6z" fill="#C2552D"/>'
             '<path d="M40 19c0-4 3-4 3-8M56 17c0-4 3-4 3-8" stroke="#B9D6CF" stroke-width="2" stroke-linecap="round" fill="none"/>'
             '<circle cx="12" cy="44" r="6" fill="#F5B023"/><circle cx="84" cy="44" r="6" fill="#F5B023"/>'
             '<circle cx="22" cy="60" r="6" fill="#F5B023"/><circle cx="74" cy="60" r="6" fill="none" stroke="#F5B023" stroke-width="2.5"/>',
    # a tea stall with a striped awning: hosting your own adda
    "stall": '<rect x="18" y="30" width="60" height="36" rx="3" fill="#0F766E"/><rect x="26" y="40" width="18" height="16" rx="2" fill="#FCEBC1"/>'
             '<rect x="52" y="40" width="18" height="26" rx="2" fill="#115E59"/>'
             '<path d="M12 18h72l-4 14H16z" fill="#FFF6E5"/>'
             '<path d="M12 18h12l-1 14h-7zM36 18h12v14H36zM60 18h12l1 14h-12z" fill="#D9482B"/>'
             '<path d="M16 32q3 5 7 0q3 5 7 0q3 5 7 0q3 5 7 0q3 5 7 0q3 5 7 0q3 5 7 0q3 5 7 0q3 5 6 0" fill="#D9482B"/>'
             '<rect x="10" y="12" width="76" height="7" rx="3" fill="#F5B023"/>',
    # a shield with a tick: safe by design
    "shield": '<path d="M48 6l26 9v18c0 16-11 28-26 34C33 61 22 49 22 33V15z" fill="#0F766E"/>'
              '<path d="M48 13l19 7v13c0 12-8 21-19 26-11-5-19-14-19-26V20z" fill="none" stroke="#F5B023" stroke-width="3"/>'
              '<path d="M38 36l7 7 14-15" stroke="#FFF6E5" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
    # a phone saying অ and A: made for Bengal, in two languages
    "phone": '<rect x="30" y="4" width="36" height="64" rx="8" fill="#13201E"/><rect x="34" y="11" width="28" height="50" rx="4" fill="#FFF6E5"/>'
             '<text x="48" y="31" font-size="16" font-weight="700" fill="#0F766E" font-family="Anek Bangla, sans-serif" text-anchor="middle">অ</text>'
             '<text x="48" y="49" font-size="14" font-weight="700" fill="#D9482B" font-family="Anek Bangla, sans-serif" text-anchor="middle">A</text>'
             '<rect x="41" y="53" width="14" height="3" rx="1.5" fill="#F5B023"/>',
}

# The closing band's line drawing: Victoria Memorial and Howrah Bridge (marigold, 320 x 90).
SKYLINE = ('<svg class="skyline" viewBox="0 0 320 90" aria-hidden="true">'
           '<path d="M2 86h316"/>'
           # Victoria Memorial: wings, a central dome with its lantern and angel, two corner cupolas
           '<path d="M8 86V64h104v22M8 64h104M20 64V56h80v8M44 56c0-18 32-18 32 0M60 38v-8M57 30h6M60 30l3-5"/>'
           '<path d="M16 64v-6c0-5 8-5 8 0v6M96 64v-6c0-5 8-5 8 0v6M28 86V72M40 86V72M52 86V72M68 86V72M80 86V72M92 86V72"/>'
           # Howrah Bridge: two towers, the cantilever arms and the deck
           '<path d="M168 86V30M178 86V30M262 86V30M272 86V30M168 30h10M262 30h10"/>'
           '<path d="M130 70h182M130 70l38-40M178 30l42 24 42-24M312 70l-40-40M178 46l84 0M150 70l18-18M290 70l-18-18"/>'
           '<path d="M188 36v34M200 43v27M212 50v20M228 50v20M240 43v27M252 36v34"/>'
           '</svg>')


def home_hero():
    """The hero: our friends photo on the right, fading into dusk on the left where the words are,
    and a soft wave into the cream page below. The Bengali line is in the same brush script on both
    language versions; the lede says it in English for English readers."""
    photo = HERO_PHOTO if (ROOT / HERO_PHOTO).exists() else HERO_PHOTO_FALLBACK
    trust = [("badge", "Photo-verified members", "ছবি-যাচাই করা সদস্য"), ("adult", "18+ only", "শুধু ১৮+"),
             ("star", "Free, no ads", "বিনামূল্যে, বিজ্ঞাপন নেই")]
    trust_html = "".join(f"<li>{icon(i)}{both(en, bn)}</li>" for i, en, bn in trust)
    return f"""<section class="hero-m">
  <div class="hero-m-photo"><img src="{asset(photo)}" alt="" width="1600" height="900" fetchpriority="high"></div>
  <div class="hero-m-text">
    {SPARK}
    <h1>{both("Mon Mela", "মনমেলা")}</h1>
    <p class="hero-m-script" lang="bn">মন মিললে, বন্ধু মেলে।{SWOOSH}</p>
    <p class="lede">{both(
        "Find friends nearby who love what you love. Join small addas, host your own, and be part of Bengal's friendliest community.",
        "কাছেপিঠে মনের মতো বন্ধু খুঁজুন। ছোট আড্ডায় যোগ দিন, নিজেই আড্ডা বসান, আর হয়ে উঠুন বাংলার সবচেয়ে বন্ধুত্বপূর্ণ দলের অংশ।")}</p>
    <div class="actions">{get_app_button("btn btn-primary btn-big")}</div>
    <ul class="hero-m-trust">{trust_html}</ul>
  </div>
  <svg class="hero-m-wave" viewBox="0 0 1440 90" preserveAspectRatio="none" aria-hidden="true"><path d="M0 46C260 96 560 6 900 40c220 22 380 26 540-6v56H0z"/></svg>
</section>"""


def home_hero_poster():
    """The poster hero: one wide photo of friends round a phone at the ghat. Four chips sit where the
    photo's dashed lines lead (the same spots as in the original artwork, in % of the picture). Phones get a closer crop of the
    friends and no chips."""
    chips = [  # icon, English, Bengali, left %, top %, width %, height %
        ("people", "Find your people", "নিজের মানুষ খুঁজুন", 19.9, 17.6, 14.6, 10.1),
        ("cup", "Join an Adda Table", "আড্ডা টেবিলে যোগ দিন", 44.3, 11.4, 15.5, 9.5),
        ("star", "Host your own adda", "নিজেই আড্ডা বসান", 74.8, 23.6, 16.1, 9.8),
        ("badge", "Photo-verified members", "ছবি-যাচাই করা সদস্য", 4.8, 39.0, 16.7, 10.9),
    ]
    chips_html = "".join(
        f'<li style="left:{l}%;top:{t}%;width:{w}%;height:{h}%">{icon(i)}<span>{both(en, bn)}</span></li>'
        for i, en, bn, l, t, w, h in chips)
    return f"""<section class="hero-p">
  <div class="hero-p-frame">
    <picture>
      <source media="(max-width: 760px)" srcset="{asset("img/hero-poster-m.webp")}" width="890" height="691">
      <img src="{asset("img/hero-poster.webp")}" alt="Five friends laughing round a phone on the ghat steps at dusk, Howrah Bridge behind them"
           width="1672" height="941" fetchpriority="high">
    </picture>
    <ul class="hero-p-chips" aria-hidden="true">{chips_html}</ul>
    <!-- The picture speaks for itself (the header has the app button). The heading is for screen
         readers and search engines. -->
    <h1 class="sr-only">{both("Mon Mela: friends and adda meetups in West Bengal", "মনমেলা: পশ্চিমবঙ্গে বন্ধু আর আড্ডা")}</h1>
  </div>
  <svg class="hero-m-wave" viewBox="0 0 1440 90" preserveAspectRatio="none" aria-hidden="true"><path d="M0 46C260 96 560 6 900 40c220 22 380 26 540-6v56H0z"/></svg>
</section>"""


def home_hero_light():
    """The bright home page hero: the raw riverside photo (img/home-hero.webp, made by
    tools/make_home_photo.py), the big name and its line over a soft haze on the left, then the five
    round icons as a real HTML row under the picture, so they wrap to fit any screen."""
    # (icon file number, English, Bengali)
    icons = [
        ("people", "Find your<br>people", "নিজের<br>মানুষ খুঁজুন"),
        ("cup", "Join<br>addas", "আড্ডায়<br>যোগ দিন"),
        ("pin", "Explore<br>your city", "নিজের শহর<br>ঘুরে দেখুন"),
        ("badge", "Safe and<br>trusted", "নিরাপদ আর<br>ভরসার"),
        ("heart", "Feel at<br>home", "আপন<br>মনে হবে"),
    ]
    row = "".join(f'<li>{icon(i)}<span>{both(en, bn)}</span></li>' for i, en, bn in icons)
    return f"""<section class="hero-l">
  <div class="hero-l-frame">
    <picture>
      <source media="(max-width: 760px)" srcset="{asset("img/home-hero-m.webp")}" width="1080" height="647">
      <img src="{asset("img/home-hero.webp")}" alt="Five friends laughing round a phone on the grass by the river at sunset, Howrah Bridge behind them"
           width="1884" height="835" fetchpriority="high">
    </picture>
    <div class="hero-l-text">
      <h1>{both("Mon Mela", "মনমেলা")}</h1>
      <p>{both("Find your people, join addas, and be a part of Bengal's friendliest community.",
               "নিজের মানুষ খুঁজুন, আড্ডায় যোগ দিন, আর হয়ে উঠুন বাংলার সবচেয়ে বন্ধুত্বপূর্ণ দলের অংশ।")}{SWOOSH}</p>
    </div>
    <svg class="hero-l-wave" viewBox="0 0 1440 90" preserveAspectRatio="none" aria-hidden="true"><path d="M0 52C240 6 520 4 760 30c260 28 470 40 680 2v58H0z"/></svg>
  </div>
  <ul class="hero-l-row">{row}</ul>
</section>"""


PLAY_ICON = ('<svg class="play-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 2.5l11.2 9.5L4 21.5z" fill="#34A853"/>'
             '<path d="M4 2.5l14.5 8.2-3.3 1.3z" fill="#4285F4"/><path d="M4 21.5l14.5-8.2-3.3-1.3z" fill="#EA4335"/>'
             '<path d="M18.5 10.7l2.5 1.3-2.5 1.3-3.3-1.3z" fill="#FBBC04"/></svg>')


def festoon_svg():
    """A string of mela lights across the top of the hero: a wire with two dips and glowing bulbs.
    Drawn 1400 wide; CSS shows the middle slice on phones."""
    import math
    colours = ["#F5B023", "#FFF6E5", "#7FD8CC", "#FF8E78"]
    wire = "M0 8 Q350 78 700 14 Q1050 78 1400 8"
    bulbs = []
    for i in range(1, 36):
        t = i / 36
        x = 1400 * t
        local = (t * 2) % 1            # position inside its dip, 0..1
        y = 11 + 4 * 32 * local * (1 - local) - 2  # parabola that follows the wire
        c = colours[i % 4]
        bulbs.append(f'<circle cx="{x:.0f}" cy="{y+9:.0f}" r="10" fill="{c}" opacity=".18"/>'
                     f'<circle cx="{x:.0f}" cy="{y+9:.0f}" r="4.5" fill="{c}"/>')
    return (f'<svg class="hx-lights" viewBox="0 0 1400 70" preserveAspectRatio="xMidYMin slice" aria-hidden="true">'
            f'<path d="{wire}" fill="none" stroke="rgba(255,246,229,.28)" stroke-width="1.5"/>{"".join(bulbs)}</svg>')


HERO_LAYOUT = "b"   # hero layout: centred stack (picked 17 Dec 2026)


def home_hero_marigold():
    """The home page hero (redesign 16 Dec 2026): mela lights on top, a plain two-line headline, one line on
    what the app does, the Play button, three trust ticks; on the right the Ludo screen with three small
    app moments floating round it (a wave, a Teer rank, an adda seat). No faces."""
    ticks = "".join(f"<li>{both(en, bn)}</li>" for en, bn in [
        ("Every member photo-verified", "প্রত্যেক সদস্যের ছবি যাচাই করা"), ("Free, no ads", "বিনামূল্যে, বিজ্ঞাপন নেই")])
    moments = "".join(
        f'<div class="hx-moment m{i}"><span class="hx-ic" aria-hidden="true">{ic}</span>'
        f'<span class="hx-mt"><b>{both(t_en, t_bn)}</b><small>{both(s_en, s_bn)}</small></span></div>'
        for i, (ic, t_en, t_bn, s_en, s_bn) in enumerate([
            ("👋", "Riti waved at you", "রীতি আপনাকে হাত নেড়েছেন", "You both love Feluda and phuchka", "দুজনেরই প্রিয় ফেলুদা আর ফুচকা"),
            ("☕", "Adda at College Street", "কলেজ স্ট্রিটে আড্ডা", "Saturday 5 pm, 2 seats left", "শনিবার বিকেল ৫টা, ২টি সিট বাকি"),
            ("🎲", "Ludo with Ayan and Moumita", "অয়ন আর মৌমিতার সঙ্গে লুডো", "Your turn", "আপনার চাল"),
        ], 1))
    return f"""<section class="hero-mg hx hx--{HERO_LAYOUT}">
  {festoon_svg()}
  <div class="hx-inner">
    <div class="hx-text">
      <h1 class="hx-title">{both('<span class="hx-l1">Make the city</span> <span class="hx-l2">feel smaller.</span>', '<span class="hx-l1">শহরটা হোক</span> <span class="hx-l2">আরও কাছের।</span>')}</h1>
      <p class="hx-lede">{both("Play, chat and meet up with people near you.", "কাছের মানুষদের সঙ্গে খেলুন, চ্যাট করুন, দেখা করুন।")}</p>
      <div class="mg-actions">{get_app_button("btn btn-dark btn-big mg-play").replace('">', '">' + PLAY_ICON, 1)}</div>
      <ul class="hx-ticks">{ticks}</ul>
    </div>
    <figure class="hx-art">
      <div class="hx-phone"><img src="{asset("img/app-picks.webp")}" alt="People for you in the Mon Mela app: Riti from Howrah, 86% match"
           width="720" height="1560" fetchpriority="high"></div>
    </figure>
  </div>
</section>"""


# Game icons for the games strip and band (drawn, in the app's colours).
TEER_IC = '<svg viewBox="0 0 60 60"><g stroke="#FFF6E5" stroke-width="5" stroke-linecap="round" fill="none"><path d="M10 14h26"/><path d="M30 8l6 6-6 6"/><path d="M46 20v26"/><path d="M40 40l6 6 6-6"/></g><g stroke="#F5B023" stroke-width="5" stroke-linecap="round" fill="none"><path d="M36 50H12"/><path d="M18 44l-6 6 6 6"/></g></svg>'
XO_IC = '<svg viewBox="0 0 60 60"><g stroke="#F5B023" stroke-width="6" stroke-linecap="round"><path d="M8 8l16 16M24 8L8 24M38 38l16 16M54 38L38 54"/></g><circle cx="46" cy="16" r="9" fill="none" stroke="#FFF6E5" stroke-width="6"/><circle cx="16" cy="46" r="9" fill="none" stroke="#FFF6E5" stroke-width="6"/></svg>'
C4_IC = '<svg viewBox="0 0 60 60"><rect x="2" y="8" width="56" height="48" rx="10" fill="#1A6B60"/>' + ''.join(
    f'<circle cx="{11+i*13}" cy="{20+j*13}" r="5" fill="{ {"a":"#F5B023","b":"#FFF6E5",".":"#082B28"}[ch] }"/>' for j, row in enumerate(['..ab', '.bab', 'abba']) for i, ch in enumerate(row)) + '</svg>'
C4_IC = '<svg viewBox="0 0 60 60"><rect x="2" y="8" width="56" height="48" rx="10" fill="#1A6B60"/>' + ''.join(
    f'<circle cx="{11+i*13}" cy="{20+j*13}" r="5" fill="{ {"a":"#F5B023","b":"#FFF6E5",".":"#082B28"}[ch] }"/>' for j, row in enumerate(['..ab', '.bab', 'abba']) for i, ch in enumerate(row)) + '</svg>'


LUDO_IC = ('<svg viewBox="0 0 60 60"><rect x="2" y="2" width="28" height="28" rx="8" fill="#F5B023"/>'
           '<rect x="30" y="2" width="28" height="28" rx="8" fill="#2BB3A3"/><rect x="2" y="30" width="28" height="28" rx="8" fill="#6FA8FF"/>'
           '<rect x="30" y="30" width="28" height="28" rx="8" fill="#FF7A66"/><rect x="16" y="16" width="28" height="28" rx="7" fill="#FFF6E5"/>'
           '<g fill="#1C2626"><circle cx="23" cy="23" r="3"/><circle cx="37" cy="23" r="3"/><circle cx="30" cy="30" r="3"/>'
           '<circle cx="23" cy="37" r="3"/><circle cx="37" cy="37" r="3"/></g></svg>')

# Build 29 (20 Dec 2026): the two new games.
DOTS_IC = ('<svg viewBox="0 0 60 60"><rect x="2" y="2" width="56" height="56" rx="12" fill="#082B28"/>'
           '<rect x="12" y="12" width="18" height="18" rx="3" fill="#F5B023" fill-opacity=".35"/>'
           '<g stroke-width="4" stroke-linecap="round"><path d="M12 12h18v18H12z" stroke="#F5B023" fill="none"/>'
           '<path d="M30 30h18v18" stroke="#2BB3A3" fill="none"/></g>'
           '<g fill="#FFF6E5">' + ''.join(f'<circle cx="{x}" cy="{y}" r="3.2"/>' for y in (12, 30, 48) for x in (12, 30, 48)) +
           '</g></svg>')
# Build 35 (25 Dec 2026): Penalty Shootout, Hand Cricket, Stone Paper in, Gomoku out.
PENALTY_IC = ('<svg viewBox="0 0 60 60"><rect x="2" y="2" width="56" height="56" rx="12" fill="#1A6B60"/>'
              '<g stroke="#FFF6E5" stroke-opacity=".35" stroke-width="1.5">' + ''.join(f'<path d="M{x} 14v22"/>' for x in (18, 26, 34, 42)) +
              ''.join(f'<path d="M10 {y}h40"/>' for y in (21, 28)) + '</g>'
              '<path d="M10 37V14h40v23" fill="none" stroke="#FFF6E5" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
              '<circle cx="36" cy="46" r="8" fill="#F5B023"/><path d="M36 42.5l3.3 2.4-1.3 3.9h-4l-1.3-3.9z" fill="#082B28"/></svg>')
HC_IC = ('<svg viewBox="0 0 60 60"><rect x="2" y="2" width="56" height="56" rx="12" fill="#082B28"/>'
         '<g transform="rotate(-40 26 30)"><rect x="19" y="20" width="14" height="32" rx="5" fill="#E3B778"/>'
         '<rect x="23.5" y="8" width="5" height="14" rx="2.5" fill="#FFF6E5"/></g>'
         '<circle cx="43" cy="43" r="8" fill="#E0483E"/><path d="M38.5 38.5a7 7 0 0 1 0 9" fill="none" stroke="#FFF6E5" stroke-width="1.6"/></svg>')
SPS_IC = ('<svg viewBox="0 0 60 60"><rect x="2" y="2" width="56" height="56" rx="12" fill="#2B4A3A"/>'
          '<g transform="rotate(10 34 26)"><rect x="20" y="9" width="28" height="34" rx="4" fill="#FFF6E5"/>'
          '<g stroke="#9DB3A8" stroke-width="2" stroke-linecap="round"><path d="M26 18h16M26 24h16M26 30h12"/></g></g>'
          '<ellipse cx="22" cy="44" rx="14" ry="10" fill="#8FA39A"/><ellipse cx="17" cy="40" rx="5" ry="2.5" fill="#FFF6E5" fill-opacity=".4"/></svg>')
GOMOKU_IC = ('<svg viewBox="0 0 60 60"><rect x="2" y="2" width="56" height="56" rx="12" fill="#2B4A3A"/>'
             '<g stroke="#5E8270" stroke-width="1.5">' + ''.join(f'<path d="M{v} 8v44M8 {v}h44"/>' for v in (8, 19, 30, 41, 52)) +
             '</g>' + ''.join(f'<circle cx="{8 + 11 * i}" cy="{8 + 11 * i}" r="5" fill="#F5B023"/>' for i in range(5)) +
             ''.join(f'<circle cx="{x}" cy="{y}" r="5" fill="#FFF6E5"/>' for x, y in ((19, 8), (41, 30), (8, 41), (30, 52))) +
             '</svg>')


def home_games():
    """Games, right under the hero (locked 11 Dec, B + A; Ludo added with build 24, 15 Dec):
    a marigold strip of three games facts, then the dark green band with the locked headline.
    Games are with friends only; never "play with strangers"."""
    strip = "".join(f'<li><span class="gx-ic"{style}>{ic}</span><span><b>{both(t_en, t_bn)}</b> {both(d_en, d_bn)}</span></li>'
                    for ic, style, t_en, t_bn, d_en, d_bn in [
        (LUDO_IC, "", "Ludo", "লুডো", "with 2 to 4 friends, live", "২ থেকে ৪ জন বন্ধুর সঙ্গে, লাইভ"),
        (TEER_IC, "", "Teer", "তীর", "a daily puzzle for all of Bengal", "সারা বাংলার রোজের ধাঁধা"),
        ("🏆", ' style="font-size:22px"', "Top players", "সেরা খেলোয়াড়", "across Bengal", "সারা বাংলায়")])
    games = "".join(
        f'<li><span class="gx-ic">{ic}</span><div><b>{both(t_en, t_bn)}{tag}</b><small>{both(d_en, d_bn)}</small></div>'
        f'<span class="k">{both(k_en, k_bn)}</span></li>'
        for ic, t_en, t_bn, tag, d_en, d_bn, k_en, k_bn in [
            (LUDO_IC, "Ludo", "লুডো", "",
             "Live with your adda, a friend or a room code, with fair dice and one minute a turn",
             "আড্ডা, বন্ধু বা রুম কোডে লাইভ, সবার জন্য সমান ছক্কা, এক চালে এক মিনিট", "With friends", "বন্ধুদের সঙ্গে"),
            (TEER_IC, "Teer", "তীর", "",
             "One arrow puzzle a day, the same for all of Bengal, plus endless levels",
             "রোজ একটা তীরের ধাঁধা, সারা বাংলার জন্য এক, আর অগুনতি লেভেল", "Solo · daily", "একা · রোজ"),
            (XO_IC, "Tic-Tac-Toe", "কাটাকুটি", "", "Quick games inside any chat", "যেকোনো চ্যাটে ঝটপট খেলা",
             "With a friend", "বন্ধুর সঙ্গে"),
            (C4_IC, "Connect 4", "চার মেলাও", "", "Four in a row, 30 seconds a move", "চারটে এক লাইনে, এক চালে ৩০ সেকেন্ড",
             "With a friend", "বন্ধুর সঙ্গে")])
    return f"""<div class="gxb-strip"><ul>{strip}</ul></div>
<section class="gxa" aria-labelledby="gx-h">
<div class="gxa-in">
 <figure class="gxa-art">
  <div class="p2"><img src="{asset("img/app-games.webp")}" alt="" width="720" height="1560" loading="lazy"></div>
  <div class="p1"><img src="{asset("img/app-teer-solved.webp")}" alt="A solved Teer daily puzzle in the Mon Mela app" width="720" height="1560" loading="lazy"></div>
 </figure>
 <div>
  <h2 id="gx-h">{both("Bored? Play with your<br><em>Mon Mela friends.</em>", "বোর হচ্ছেন? <em>মনমেলার বন্ধুদের</em> সঙ্গে খেলুন।")}</h2>
  <p class="lede">{both("Play Ludo with your adda, challenge a friend in chat, and race all of Bengal in a new puzzle every day.",
                        "আড্ডার সঙ্গে লুডো খেলুন, চ্যাটে বন্ধুকে চ্যালেঞ্জ করুন, আর রোজ নতুন ধাঁধায় সারা বাংলার সঙ্গে পাল্লা দিন।")}</p>
  <ul class="gxa-list">{games}</ul>
  <p class="gxa-note">{both("🏆 Top players across Bengal, ranked by how often you win and updated every 5 minutes. Games with friends are for photo-verified members.",
                            "🏆 সারা বাংলার সেরা খেলোয়াড়, জয়ের হার দেখে, প্রতি ৫ মিনিটে আপডেট। বন্ধুদের সঙ্গে খেলা শুধু ছবি ভেরিফায়েড সদস্যদের জন্য।")}</p>
 </div>
</div></section>"""


def home_video():
    """'Mon Mela in 25 seconds': the story video. Only the poster loads with the page; the
    video downloads when someone taps play (preload="none"), so the page stays fast."""
    return f"""<section class="hv" aria-labelledby="hv-h">
    <div class="hv-text">
      <h2 id="hv-h">{both("Mon Mela in 25 seconds", "২৫ সেকেন্ডে মনমেলা")}</h2>
      <p>{both("Raj is new in the city. Watch how he finds friends who love what he loves, and his first adda.",
               "রাজ শহরে নতুন। দেখুন কীভাবে সে খুঁজে পেল মনের মতো বন্ধু, আর প্রথম আড্ডা।")}</p>
    </div>
    <div class="hv-player">
      <video id="hv-video" playsinline preload="none" width="720" height="1280"
             poster="{asset("video/mon-mela-story-poster.webp")}">
        <source src="{asset("video/mon-mela-story.mp4")}" type="video/mp4">
      </video>
      <button class="hv-play" type="button" aria-label="Play the video">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>
      </button>
    </div>
    <script>
      (() => {{
        // Tap the big button: play with sound and show the normal controls.
        const v = document.getElementById("hv-video"), b = v.nextElementSibling;
        b.addEventListener("click", () => {{ v.controls = true; v.play(); b.hidden = true; }});
      }})();
    </script>
  </section>"""


def home_journey_strip():
    """The marigold strip under the hero (17 Dec 2026): the whole idea in four words, in order.
    Each word jumps to its chapter in the story below."""
    items = "".join(
        f'<li><a href="#step-{n}"><span class="js-ic" aria-hidden="true">{ic}</span>{both(en, bn)}</a></li>'
        for n, (ic, en, bn) in enumerate([("✅", "Get verified", "ছবি যাচাই"), ("🔍", "Find people", "মানুষ খুঁজুন"), ("👋", "Wave", "হাত নাড়ুন"),
                                           ("🎲", "Play &amp; chat", "খেলা আর চ্যাট"), ("☕", "Meet at an adda", "আড্ডায় দেখা")], 1))
    return f'<nav class="js-strip" aria-label="{"From hello to adda"}"><ol>{items}</ol></nav>'


def story_head():
    """The head of From hello to adda (17 Dec 2026): the two ends of the journey as app chips,
    hello in marigold and adda in dusk, joined by a dotted line."""
    return f"""<div class="sh sh-chips">
        <h2 id="how-h"><span class="sh-row"><span class="l" lang="en">From </span><span class="sh-chip sh-hello"><i aria-hidden="true">👋</i>{both("hello", "হ্যালো")}</span><span class="l" lang="bn"> থেকে</span></span><span class="sh-path" aria-hidden="true"></span><span class="sh-row"><span class="l" lang="en">to </span><span class="sh-chip sh-adda"><i aria-hidden="true">☕</i>{both("adda", "আড্ডা")}</span></span></h2>
        <p class="hw-lede">{both("How a wave on Mon Mela becomes a real friendship, in five steps.", "মনমেলায় একটা হাত নাড়া থেকে সত্যিকারের বন্ধুত্ব, পাঁচ ধাপে।")}</p>
      </div>"""


def home_story():
    """From hello to adda (17 Dec 2026): the home page tells one story, in order.
    Find people near you, wave and become friends, play and chat, then meet at an adda in a public
    place. Each chapter: number, title, two short lines, one fact, and the real app screen."""
    games = "".join(f'<span class="st-game"><span class="gx-ic" aria-hidden="true">{ic}</span>{both(en, bn)}</span>'
                    for ic, en, bn in [(LUDO_IC, "Ludo", "লুডো"), (XO_IC, "Tic-Tac-Toe", "কাটাকুটি"),
                                       (C4_IC, "Connect 4", "চার মেলাও"), (DOTS_IC, "Dots & Boxes", "বিন্দু-ঘর"),
                                       (PENALTY_IC, "Penalty Shootout", "পেনাল্টি শুটআউট"),
                                       (HC_IC, "Hand Cricket", "হ্যান্ড ক্রিকেট"), (SPS_IC, "Stone Paper", "পাথর কাগজ")])
    chapters = [
        ("app-verify", "Get photo-verified", "ছবি যাচাই করান",
         "Add your photos and take a quick selfie. Our team checks it is really you, so everyone you meet here is real.",
         "ছবি দিন, একটা ঝটপট সেলফি তুলুন। আমাদের টিম দেখে নেয় এটা সত্যিই আপনি, তাই এখানে সবাই আসল মানুষ।",
         ("Takes 2 minutes", "২ মিনিট লাগে"), ""),
        ("app-picks", "Find people near you", "কাছের মানুষ খুঁজুন",
         "Every morning, a few new people near you, picked by what you both love.",
         "রোজ সকালে কাছের কয়েকজন নতুন মানুষ, দুজনের পছন্দ মিলিয়ে।",
         ("New every morning", "রোজ সকালে নতুন"), ""),
        ("app-chats", "Wave and become friends", "হাত নাড়ুন, বন্ধু হোন",
         "Wave at someone you like. When they wave back, you are friends and your chat opens.",
         "যাঁকে ভালো লাগে, তাঁকে হাত নাড়ুন। উনিও হাত নাড়লে আপনারা বন্ধু, চ্যাট খুলে যায়।",
         ("Chat opens only when both say yes", "দুজনেই রাজি হলে তবেই চ্যাট"), ""),
        ("app-ludo", "Play and chat together", "একসঙ্গে খেলুন, চ্যাট করুন",
         "Start a game right from your chat. Every game and every message brings you closer.",
         "চ্যাট থেকেই খেলা শুরু করুন। প্রতিটা খেলা, প্রতিটা কথায় বন্ধুত্ব আরও গাঢ় হয়।",
         None, f'<div class="st-games">{games}</div><p class="st-note">{both("Plus Teer, one arrow puzzle a day for all of Bengal.", "আর তীর, সারা বাংলার জন্য রোজ একটা ধাঁধা।")}</p>'),
        ("app-addas", "Meet at an adda", "আড্ডায় দেখা হোক",
         "When you are ready, start an adda or join one: 3 to 10 friends at a café, a phuchka stall or a park.",
         "তৈরি হলে আড্ডা বসান বা যোগ দিন: ক্যাফে, ফুচকার দোকান বা পার্কে ৩ থেকে ১০ জন বন্ধু।",
         ("Always in a public place", "সবসময় খোলা, সবার জায়গায়"), ""),
    ]
    rows = []
    for n, (img, t_en, t_bn, d_en, d_bn, fact, extra) in enumerate(chapters, 1):
        num = "০১২৩৪৫"[n]
        fact_html = f'<span class="hw-fact">{both(*fact)}</span>' if fact else ""
        rows.append(f"""<li class="st-ch" id="step-{n}">
        <div class="st-text">
          <span class="hw-n" aria-hidden="true"><span class="l" lang="en">{n}</span><span class="l" lang="bn">{num}</span></span>
          <h3>{both(t_en, t_bn)}</h3>
          <p>{both(d_en, d_bn)}</p>
          {fact_html}{extra}
        </div>
        <div class="st-shot"><img src="{asset(f"img/{img}.webp")}" alt="" width="720" height="{shot_height(f"img/{img}.webp")}" loading="lazy"></div>
      </li>""")
    return f"""<section class="st" id="how" aria-labelledby="how-h">
    <div class="hw-in">
      {story_head()}
      <ol class="st-list">{"".join(rows)}</ol>
    </div>
  </section>"""


def home_how_steps():
    """How Mon Mela works (redesign 17 Dec 2026): three numbered steps joined by a line, each with
    a short title, one plain sentence, one fact, and the top of the real app screen, upright.
    Phone: one row per step (words left, screen right). Desktop: three columns."""
    # (image, title en/bn, line en/bn, fact en/bn)
    steps = [
        ("app-verify", "Make your profile", "প্রোফাইল বানান",
         "Add a photo and take a quick selfie. Our team checks it's really you.",
         "ছবি দিন, একটা ঝটপট সেলফি তুলুন। আমাদের টিম দেখে নেয় এটা সত্যিই আপনি।",
         "Takes 2 minutes", "২ মিনিট লাগে"),
        ("app-picks", "Find people near you", "কাছের মানুষ খুঁজুন",
         "New people every morning, picked by what you both love. Wave, and the chat opens when both say yes.",
         "রোজ সকালে নতুন মানুষ, দুজনের পছন্দ মিলিয়ে। হাত নাড়ুন, দুজনেই রাজি হলে চ্যাট খোলে।",
         "New every morning", "রোজ সকালে নতুন"),
        ("app-addas", "Join an adda", "আড্ডায় যোগ দিন",
         "Meet 3 to 10 people at a café, a phuchka stall or a park. Every table has a verified host.",
         "ক্যাফে, ফুচকার দোকান বা পার্কে ৩ থেকে ১০ জনের আড্ডা। প্রতিটি টেবিলে যাচাই করা একজন আয়োজক।",
         "Free to join", "যোগ দেওয়া বিনামূল্যে"),
    ]
    items = []
    for n, (img, t_en, t_bn, d_en, d_bn, f_en, f_bn) in enumerate(steps, 1):
        num = "০১২৩"[n]
        items.append(f"""<li class="hw-step">
        <span class="hw-n" aria-hidden="true"><span class="l" lang="en">{n}</span><span class="l" lang="bn">{num}</span></span>
        <div class="hw-text">
          <h3>{both(t_en, t_bn)}</h3>
          <p>{both(d_en, d_bn)}</p>
          <span class="hw-fact">{both(f_en, f_bn)}</span>
        </div>
        <div class="hw-shot"><img src="{asset(f"img/{img}.webp")}" alt="" width="720" height="{shot_height(f"img/{img}.webp")}" loading="lazy"></div>
      </li>""")
    return f"""<section class="hw" id="how" aria-labelledby="how-h">
    <div class="hw-in">
      <h2 id="how-h">{both("How Mon Mela works", "মনমেলা কীভাবে চলে")}</h2>
      <p class="hw-lede">{both("From sign-up to your first adda, in three steps.", "সাইন আপ থেকে প্রথম আড্ডা, তিন ধাপে।")}</p>
      <ol class="hw-steps">{"".join(items)}</ol>
    </div>
  </section>"""


def home_match():
    """Matched by what you share: the words and a strip of common interests on the left, two
    profile cards with their match % on the right (img/match-cards.webp, a transparent picture),
    and the line that says what they share. Same dusk green as the story and the footer."""
    interests = [("book", "Bengali<br>books", "বাংলা<br>বই"), ("music", "Music &amp;<br>movies", "গান আর<br>সিনেমা"),
                 ("food", "Food<br>lovers", "খেতে<br>ভালোবাসি"), ("ball", "Football", "ফুটবল"),
                 ("travel", "Travel<br>in WB", "বাংলায়<br>ঘোরা")]
    chips = "".join(f"<li>{icon(i)}<span>{both(en, bn)}</span></li>" for i, en, bn in interests)
    return f"""<section class="match2" aria-labelledby="match-h">
    <img class="match2-city" src="{asset("img/match-city.webp")}" alt="" width="1080" height="686" loading="lazy">
    <div class="match2-inner">
      <div class="match2-text">
        <h2 id="match-h">{both("Matched by what you share", "মিল খুঁজে দেয় আপনার উত্তর")}{SWOOSH}</h2>
        <p>{both("From adda topics to favourite music, we find people in West Bengal who share your vibe. "
                 "Every suggestion shows a match % and what you have in common, so the first message is easy.",
                 "আড্ডার বিষয় থেকে প্রিয় গান, পশ্চিমবঙ্গে আপনার মনের মতো মানুষ খুঁজে দিই আমরা। প্রতিটি সাজেশনে "
                 "থাকে মিলের % আর কোথায় কোথায় মিল, তাই প্রথম মেসেজটা লেখা সহজ।")}</p>
        <div class="interests"><b>{both("Common <br>interests:", "যেসব <br>মিল খুঁজি:")}</b><ul>{chips}</ul></div>
      </div>
      <figure class="match2-art">
        <picture>
          <source media="(max-width: 760px)" srcset="{asset("img/match-cards-m.webp")}">
          <img src="{asset("img/match-cards.webp")}" width="1316" height="895" loading="lazy"
               alt="Two profile cards, Arka and Mousumi from Kolkata, with an 86% match between them">
        </picture>
        <figcaption><span class="pill">{both("You both love adda and Kolkata!",
                                 "আপনাদের দুজনেরই প্রিয় আড্ডা আর কলকাতা!")}</span></figcaption>
      </figure>
    </div>
  </section>"""


def home_how():
    """How it works in three steps, each with its drawing, over the green Kolkata skyline."""
    steps = [
        ("how-1", "Create your profile", "প্রোফাইল তৈরি করুন",
         "Tell us about yourself: your interests, city and more.", "নিজের কথা বলুন: আপনার শখ, শহর আর আরও অনেক কিছু।"),
        ("how-2", "Find and join addas", "আড্ডা খুঁজুন, যোগ দিন",
         "Join an Adda Table nearby, or host your own.", "কাছের আড্ডা টেবিলে যোগ দিন, বা নিজেই বসান।"),
        ("how-3", "Make new friends", "নতুন বন্ধু পান",
         "Chat, meet and enjoy great conversations.", "চ্যাট করুন, দেখা করুন, জমিয়ে আড্ডা দিন।"),
    ]
    lis = "".join(f"<li><div><h3>{both(t_en, t_bn)}</h3><p>{both(d_en, d_bn)}</p></div></li>"
                  for _, t_en, t_bn, d_en, d_bn in steps)
    return f"""<section class="how-l" id="how" aria-labelledby="how-h">
    <h2 id="how-h">{both("How Mon Mela works", "মনমেলা কীভাবে কাজ করে")}</h2>
    <ol>{lis}</ol>
    <img class="skyline-strip" src="{asset("img/skyline-strip.webp")}" alt="" loading="lazy" width="1672" height="103">
  </section>"""


def home_gives():
    """Five cards right under the hero: what the app gives you, each with a small drawing."""
    cards = [
        ("people", "lilac", "Find your people", "নিজের মানুষ খুঁজুন",
         "New people every morning, with a match % and why you click.",
         "প্রতিদিন সকালে নতুন মানুষ, সঙ্গে মিলের % আর কেন মিল।"),
        ("table", "haldi", "Join an Adda Table", "আড্ডা টেবিলে যোগ দিন",
         "Small meetups of 3 to 10 at a cafe, a park or a phuchka stall.",
         "ক্যাফে, পার্ক বা ফুচকার দোকানে ৩ থেকে ১০ জনের ছোট আড্ডা।"),
        ("stall", "peach", "Host your own adda", "নিজেই আড্ডা বসান",
         "Pick the topic, place and seats, and you choose who joins.",
         "বিষয়, জায়গা আর আসন ঠিক করুন, কে আসবেন তাও আপনি ঠিক করেন।"),
        ("shield", "mint", "Safe by design", "শুরু থেকেই নিরাপদ",
         "Photo-verified members, private meeting spots and two-tap reporting.",
         "ছবি-যাচাই করা সদস্য, গোপন দেখার জায়গা আর দু-ট্যাপে রিপোর্ট।"),
        ("phone", "rose", "Made for Bengal", "বাংলার জন্য তৈরি",
         "In Bengali and English, from Kolkata to Cooch Behar.",
         "বাংলা আর ইংরেজিতে, কলকাতা থেকে কোচবিহার।"),
    ]
    lis = "".join(
        f'<li class="gv-{tint}"><svg class="gv-art" viewBox="0 0 96 72" aria-hidden="true">{GIVES_ART[art]}</svg>'
        f"<h3>{both(t_en, t_bn)}</h3><p>{both(d_en, d_bn)}</p></li>"
        for art, tint, t_en, t_bn, d_en, d_bn in cards)
    return f"""<section class="gives" aria-labelledby="gives-h">
    <div class="gives-head">
      <h2 id="gives-h">{SPARK}<span>{both("What Mon Mela gives you", "মনমেলা আপনাকে যা দেয়")}</span>{SPARK}</h2>
      <p>{both("A whole city of addas, in your pocket.", "গোটা শহরের আড্ডা, আপনার পকেটে।")}</p>
    </div>
    <ul class="gives-row">{lis}</ul>
  </section>"""


def home_ready():
    """The closing band before the footer: skyline drawing, one line, the app button."""
    return f"""<section class="ready" aria-labelledby="ready-h">
    <div class="ready-inner">
      {SKYLINE}
      <div class="ready-text">
        <h2 id="ready-h">{both("Ready to be part of Mon Mela?", "মনমেলার অংশ হতে তৈরি?")}</h2>
        <p>{both("It's free. Find your adda near you.", "বিনামূল্যে। খুঁজে নিন কাছের আড্ডা।")}</p>
      </div>
      {get_app_button("btn btn-primary btn-big", label=("Download the app", "অ্যাপ ডাউনলোড করুন"))}
    </div>
  </section>"""


def with_home_brand(html):
    """The home page under HOME_BRAND's name (both languages); other pages keep Mon Mela."""
    if not HOME_BRAND:
        return html
    return html.replace("Mon Mela", HOME_BRAND[0]).replace("মনমেলা", HOME_BRAND[1])


# Home page safety points and questions (shared by the old and the Sage home, 24 Dec 2026).
HOME_SAFETY = [
    ("badge", "Every member is checked with a live selfie.", "প্রত্যেক সদস্য লাইভ সেলফিতে যাচাই করা।"),
    ("chat", "Chat opens only when both of you say yes.", "দুজনেই রাজি হলে তবেই চ্যাট।"),
    ("lock", "Screenshots are blocked in the app, so your photos and chats stay private.",
     "অ্যাপে স্ক্রিনশট নেওয়া যায় না, তাই আপনার ছবি আর চ্যাট থাকে নিরাপদে।"),
    ("pin", "Only your district and area are shown, never your exact location.",
     "শুধু আপনার জেলা আর এলাকা দেখা যায়, ঠিক কোথায় আছেন তা কখনও নয়।"),
    ("flag", "Block or report in two taps. Call 112 or 181 from any chat.", "দু-ট্যাপে ব্লক বা রিপোর্ট। যেকোনো চ্যাট থেকে ১১২ বা ১৮১-এ ফোন।"),
]

HOME_FAQ = [
    ("Is Mon Mela a dating app?", "মনমেলা কি ডেটিং অ্যাপ?",
     "No. It's for friendship: adda, study partners, travel buddies, people to go pandal hopping with.",
     "না। এটা বন্ধুত্বের জন্য: আড্ডা, পড়াশোনার সঙ্গী, ঘোরার সঙ্গী, পুজোয় ঠাকুর দেখার দল।"),
    ("What are Adda Tables?", "আড্ডা টেবিল কী?",
     "Small group meetups of 3 to 10 people at a café, phuchka stall, park or College Street. A photo-verified member hosts, you ask for a seat, and the host says yes. The exact spot and the group chat open only for the people at the table, and women can host women-only addas.",
     "৩ থেকে ১০ জনের ছোট আড্ডা, ক্যাফে, ফুচকার দোকান, পার্ক বা কলেজ স্ট্রিটে। ছবি-যাচাই করা কেউ আয়োজন করেন, আপনি জায়গা চান, আয়োজক রাজি হলে যোগ দিন। ঠিক জায়গা আর গ্রুপ চ্যাট শুধু আড্ডার মানুষদের জন্য, আর মহিলারা শুধু মহিলাদের আড্ডা বসাতে পারেন।"),
    ("Does it cost anything?", "এর জন্য কি টাকা লাগে?",
     "No. Mon Mela is free, with no ads, and we never sell your data.",
     "না। মনমেলা বিনামূল্যে, কোনো বিজ্ঞাপন নেই, আর আপনার তথ্য কখনও বিক্রি হয় না।"),
    ("Who can see my photos?", "আমার ছবি কারা দেখতে পান?",
     "Members who get you as a suggestion, your friends, people you have a request with, and people who joined from your invite link. On Top players, in Game Zone or in a Ludo room, others see only your first name and main photo (plus your age and area in Game Zone). Never anyone you block, and never the open internet.",
     "যাঁদের তালিকায় আপনি সাজেস্ট হন, আপনার বন্ধুরা, যাঁদের সঙ্গে রিকোয়েস্ট আছে, আর যাঁরা আপনার ইনভাইট লিংক থেকে যোগ দিয়েছেন। সেরা খেলোয়াড় তালিকায়, গেম জোনে বা লুডো রুমে অন্যরা শুধু আপনার নামের প্রথম অংশ আর মূল ছবি দেখেন (গেম জোনে বয়স আর এলাকাও)। যাঁদের ব্লক করেছেন তাঁরা কখনও নন, আর ইন্টারনেটে খোলা কখনও নয়।"),
    ("Who runs Mon Mela?", "মনমেলা কে চালান?",
     f'Mon Mela is run by Dhritisha Palmal in West Bengal, who is also our Grievance Officer. Write to <a href="mailto:{EMAIL}">{EMAIL}</a>.',
     f'মনমেলা পরিচালনা করেন পশ্চিমবঙ্গের Dhritisha Palmal, যিনি আমাদের অভিযোগ আধিকারিকও। লিখুন <a href="mailto:{EMAIL}">{EMAIL}</a>-এ।'),
]


def home():
    safety = HOME_SAFETY
    safety_html = "".join(f'<li>{icon(i)}<p>{both(en, bn)}</p></li>' for i, en, bn in safety)

    faq = HOME_FAQ
    # Questions as a chat with Mon Mela: each question is a message you tap, the answer is Mon Mela's
    # reply (motion.js shows it "typing" first). The first one starts open to show how it works.
    typing = '<span class="ask-typing" aria-hidden="true"><i></i><i></i><i></i></span>'
    faq_html = "".join(
        f'<details><summary>{both(q_en, q_bn)}</summary>{typing}<p>{both(a_en, a_bn)}</p></details>'
        for i, (q_en, q_bn, a_en, a_bn) in enumerate(faq))

    # Title and description: the words people actually search for (Bengali friendship app,
    # Kolkata, West Bengal, adda), in under ~60 and ~155 characters so Google shows them whole.
    html = f"""{head(HOME_TITLE_EN, HOME_TITLE_BN, HOME_DESCRIPTION, "", script("story.js") + script("motion.js") + home_schema(faq))}
<body class="home{" home-mg" if HERO_STYLE == "marigold" else ""}">
{header(on_home=True)}
{home_hero_marigold() if HERO_STYLE == "marigold" else home_hero_light() if HERO_STYLE == "light" else home_hero_poster() if HERO_STYLE == "poster" else home_hero()}
{home_journey_strip()}

<main class="home-main">
  {home_story()}



  <section class="safety" aria-labelledby="safe">
    <div class="safety-main">
      <div class="safety-head">
        <h2 id="safe">{both("Safe by design", "শুরু থেকেই নিরাপদ")}</h2>
      </div>
      <ul>{safety_html}</ul>
    </div>
    <div class="safety-shot" aria-hidden="true"><img src="{asset("img/app-safety.webp")}" alt="" width="720" height="{shot_height("img/app-safety.webp")}" loading="lazy"></div>
  </section>

  <section class="faq ask" aria-labelledby="qa">
    <div class="ask-head">
      <h2 id="qa">{both("Questions", "প্রশ্ন")}</h2>
    </div>
    <div class="ask-chat">{faq_html}</div>
  </section>

</main>
<a class="sticky-dl" href="{PLAY_URL or 'download.html'}" aria-hidden="true" tabindex="-1">{PLAY_ICON}{both("Download free on Google Play", "Google Play-তে ফ্রি ডাউনলোড")}</a>
<script>
  // Phones: a slim Download bar appears once the top section has scrolled away, and hides at the footer.
  document.addEventListener("DOMContentLoaded", () => {{
    const bar = document.querySelector(".sticky-dl"), hero = document.querySelector(".hero-mg"),
          foot = document.querySelector(".site-foot");
    if (!bar || !hero || !foot || !("IntersectionObserver" in window)) return;
    const seen = new Map();
    const io = new IntersectionObserver(es => {{
      es.forEach(e => seen.set(e.target, e.isIntersecting));
      bar.classList.toggle("on", !seen.get(hero) && !seen.get(foot));
    }});
    io.observe(hero); io.observe(foot);
  }});
</script>
{footer(on_home=True)}
</body>
</html>
"""
    (ROOT / "index.html").write_text(with_home_brand(html), encoding="utf-8")



# ------------------------------------------------------------ home page, Sage design (24 Dec 2026)
# Real numbers only, from Play Console / Play listing / Supabase. Update them before a build.
STAT_DOWNLOADS = 250      # Raja 24 Dec 2026
SHOW_DOWNLOADS_FROM = 1000  # Raja 30 Dec 2026: hide the downloads number until Play shows 1,000+
STAT_VERIFIED = 200       # photo-verified members, Raja 30 Dec 2026 (evening)
STAT_RATING = "4.8"       # the average shown on the Play listing
# Real Google Play reviews, word for word (Raja's screenshots, 24 Dec 2026). First name + initial only,
# a letter circle instead of their photo. Add new ones the same way; never edit what people wrote.
# A review longer than one line is cut with "…" on the page (Raja 24 Dec). No name yet → None
# ("Google Play user"), never a made-up name.
# (name or None, letter, circle colour class, date en, date bn, text)
PLAY_REVIEWS = [
    ("Krishna S.", "K", "rv-c5", "24 Dec 2026", "২৪ ডিসেম্বর ২০২৬", "best app to make real friends ❤️"),
    ("Suraj K.", "S", "rv-c3", "24 Dec 2026", "২৪ ডিসেম্বর ২০২৬", "very good application love it"),
    ("Lavkesh M.", "L", "rv-c1", "21 Dec 2026", "২১ ডিসেম্বর ২০২৬", "Great app with smooth experience."),
    ("Sarmistha D.", "S", "rv-c2", "20 Dec 2026", "২০ ডিসেম্বর ২০২৬", "must try ! unique idea."),
    ("Ayan P.", "A", "rv-c7", "20 Dec 2026", "২০ ডিসেম্বর ২০২৬",
     "⭐⭐⭐⭐⭐ Amazing App! ❤️ Really impressed with this app! The interface is smooth, user-friendly, and beautifully "
     "designed. It offers a great experience for people looking to connect, meet new people.The app has a lot of potential, "
     "and you can clearly see the effort and creativity behind it. Highly recommended to everyone👏❤️"),   # Raja 24 Dec: not family
    ("Suman M.", "S", "rv-c3", "19 Dec 2026", "১৯ ডিসেম্বর ২০২৬", "it's a Fantastic experience 💘"),
    ("Sameer R.", "S", "rv-c5", "18 Dec 2026", "১৮ ডিসেম্বর ২০২৬", "Awesome app!!"),
    # Play shows this one "Translated from Swedish"; if the original differs, use the original.
    ("Sunil V.", "S", "rv-c6", "10 Dec 2026", "১০ ডিসেম্বর ২০২৬", "NYC App"),
]
PERSON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="9" r="4" fill="#fff"/>'
          '<path d="M4.5 20c1.2-3.6 4-5.5 7.5-5.5s6.3 1.9 7.5 5.5" fill="#fff"/></svg>')
HOME_DESIGN = "sage"      # "sage": this page; "old": the marigold home below


def count(value, dec=0):
    """A number that counts up from 0 when it scrolls into view (home.js); the real value is in the HTML."""
    return f'<span class="nh-count" data-to="{value}" data-dec="{dec}">{value}</span>'


def nh_bubble(cls, en, bn, sub_en, sub_bn):
    return f'<div class="nh-bubble {cls}">{both(en, bn)}<small>{both(sub_en, sub_bn)}</small></div>'


def nh_shot(cls, title_en, title_bn, text_en, text_bn, img):
    """One way to meet: title, a line, and the whole app screen in a phone (Raja picked option B, 24 Dec)."""
    return (f'<article class="nh-shot {cls}"><h3>{both(title_en, title_bn)}</h3><p>{both(text_en, text_bn)}</p>'
            f'<div class="nh-shot-phone"><img src="{asset(img)}" alt="" loading="lazy" width="720" height="1560"></div></article>')


SAFETY_ICONS = {
    "badge": '<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/><path d="M9 12l2 2 4-4"/>',
    "chat": '<path d="M4 5h16v11H8l-4 4z"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "pin": '<path d="M12 21s7-6 7-11a7 7 0 0 0-14 0c0 5 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    "flag": '<path d="M5 21V4h11l-2 4 2 4H5"/>',
}
STAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l3 6.9 7.4.7-5.6 4.9 1.7 7.3L12 18l-6.5 3.8 1.7-7.3L1.6 9.6 9 8.9z"/></svg>'


def review_strip():
    """The Play reviews as a slow moving strip (Raja picked option C, 24 Dec). The set is repeated so
    the loop has no seam; the copies are hidden from screen readers, and from everyone who asks for
    reduced motion (they get one set to swipe instead)."""
    stars = f'<span class="rv-stars" role="img" aria-label="5 out of 5">{STAR * 5}</span>'
    def item(r, copy):
        name, letter, colour, d_en, d_bn, text = r
        hidden = ' aria-hidden="true"' if copy else ""
        who = name or both("Google Play user", "Google Play ব্যবহারকারী")
        return (f'<figure class="rs-item{" rs-copy" if copy else ""}"{hidden}>'
                f'<div class="rv-who"><span class="rv-av {colour}">{letter or PERSON}</span><span class="rv-name">{who}</span>{PLAY_ICON}</div>'
                f'<div class="rv-meta">{stars}<span>{both(d_en, d_bn)}</span></div><blockquote title="{text}">{text}</blockquote></figure>')
    sets = "".join(item(r, False) for r in PLAY_REVIEWS) + "".join(item(r, True) for _ in range(3) for r in PLAY_REVIEWS)
    # same slow speed whatever the number of reviews: about 18 s per review
    return f'<div class="rs" aria-label="Reviews on Google Play" style="--rs-time: {18 * len(PLAY_REVIEWS)}s"><div class="rs-track">{sets}</div></div>'


def home_sage():
    play = PLAY_URL or TEST_PLAY_URL or "download.html"
    dl = f'<a class="btn btn-primary nh-dl" href="{play}">{PLAY_ICON}{both("Download the app from Google Play", "Google Play থেকে অ্যাপ ডাউনলোড করুন")}</a>'
    reviews = f"{play}&amp;showAllReviews=true" if "?" in play else play

    ways = "".join([
        nh_shot("nh-shot-sun", "Adda Tables", "আড্ডা টেবিল",
               "Small meetups of 3–10 at a café, phuchka stall or park. Ask for a seat; the host says yes.",
               "৩–১০ জনের ছোট আড্ডা: ক্যাফে, ফুচকার দোকান বা পার্কে। জায়গা চান, আয়োজক রাজি হলে যোগ দিন।",
               "img/app-addas.webp"),
        nh_shot("nh-shot-pink", "Ludo &amp; games", "লুডো আর খেলা",
               "Live Ludo, Hand Cricket, Penalty Shootout and a daily puzzle.",
               "লাইভ লুডো, হ্যান্ড ক্রিকেট, পেনাল্টি শুটআউট আর রোজের ধাঁধা।", "img/app-ludo.webp"),
        nh_shot("nh-shot-mint", "Study partners", "পড়ার সঙ্গী",
               "Same exam, same subject: study together.",
               "একই পরীক্ষা, একই বিষয়: একসঙ্গে পড়ুন।", "img/app-looking-for.webp"),
        nh_shot("nh-shot-lav", "Learn every day", "রোজ একটু শেখা",
               "Speed Maths, an English word, puzzles and GK, a few minutes a day. Open to everyone.",
               "অঙ্কের দৌড়, ইংরেজি শব্দ, রিজনিং আর সাধারণ জ্ঞান, রোজ কয়েক মিনিট। সবার জন্য খোলা।", "img/app-learn.webp"),
    ])
    tags = [("Darjeeling", "দার্জিলিং"), ("Digha", "দিঘা"), ("Pandal hopping", "পুজোয় ঠাকুর দেখা"),
            ("Santiniketan", "শান্তিনিকেতন")]
    travel = f"""<article class="nh-trip">
        <div><h3>{both("Travel buddies", "ঘোরার সঙ্গী")}</h3>
        <p>{both("Hills, sea or pandal hopping: find someone to go with.", "পাহাড়, সমুদ্র বা পুজোয় ঠাকুর দেখা: সঙ্গী খুঁজে নিন।")}</p></div>
        <div class="nh-tags">{"".join(f"<span>{both(en, bn)}</span>" for en, bn in tags)}</div>
      </article>"""

    steps = [
        ("Sign up and take a selfie", "সাইন আপ আর সেলফি",
         "A quick live selfie lets our team check you are really you.",
         "একটা লাইভ সেলফিতে আমাদের টিম দেখে নেয় আপনি সত্যিই আপনি।"),
        ("Get people every day", "রোজ নতুন মানুষ",
         "See people near you who share your interests, language and plans.",
         "আপনার পছন্দ, ভাষা আর পরিকল্পনা মিলিয়ে কাছের মানুষদের দেখবেন।"),
        ("Chat when both say yes", "দুজনে রাজি হলে চ্যাট",
         "Chat opens only when both of you agree. No one can message you out of the blue.",
         "দুজনেই রাজি হলে তবেই চ্যাট খোলে। কেউ হঠাৎ মেসেজ করতে পারেন না।"),
    ]
    steps_html = "".join(f"<li><h3>{both(a, b)}</h3><p>{both(c, d)}</p></li>" for a, b, c, d in steps)

    def safe_card(ic, cls, t_en, t_bn, d_en, d_bn, extra=""):
        return (f'<article class="nh-sc {cls}"><i><svg viewBox="0 0 24 24" aria-hidden="true">{SAFETY_ICONS[ic]}</svg></i>'
                f'<h3>{both(t_en, t_bn)}</h3><p>{both(d_en, d_bn)}</p>{extra}</article>')
    # The selfie check as three steps and a badge (Raja picked option A, 24 Dec), not a screenshot:
    # the app screen was dark on dark, too small to read and half empty.
    cam = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/></svg>'
    shield = f'<svg viewBox="0 0 24 24" aria-hidden="true">{SAFETY_ICONS["badge"]}</svg>'
    selfie = f"""<ol class="nh-vs">
        <li><span class="nh-vs-ic">{cam}</span>{both("Take a live selfie", "একটা লাইভ সেলফি তুলুন")}</li>
        <li><span class="nh-vs-ic nh-vs-emoji">✌️</span>{both("Copy the hand sign we show", "যে ভঙ্গি দেখানো হয়, সেটা করুন")}</li>
        <li><span class="nh-vs-ic">{shield}</span>{both("A real person on our team checks it", "আমাদের টিমের একজন নিজে দেখে নেন")}</li>
      </ol>
      <span class="nh-vs-done">✓ {both("Photo-verified", "ছবি যাচাই করা")}</span>"""
    safety_html = "".join([
        safe_card("badge", "nh-sc-main", "Live selfie check", "লাইভ সেলফিতে যাচাই",
                  "Every member takes a live selfie, and our team checks it. So everyone here is real.",
                  "প্রত্যেক সদস্য লাইভ সেলফি দেন, আমাদের টিম নিজে দেখে নেয়। তাই এখানে সবাই আসল।", selfie),
        safe_card("chat", "nh-sc-sky", "Chat needs two yeses", "দুজনে রাজি হলে চ্যাট",
                  "No one can message you out of the blue.", "কেউ হঠাৎ মেসেজ করতে পারেন না।"),
        safe_card("lock", "nh-sc-lav", "Screenshots blocked", "স্ক্রিনশট বন্ধ",
                  "Your photos and chats stay private.", "আপনার ছবি আর চ্যাট থাকে নিরাপদে।"),
        safe_card("pin", "nh-sc-sun", "Only your area shows", "শুধু এলাকা দেখা যায়",
                  "Never your exact location.", "ঠিক কোথায় আছেন, কখনও নয়।"),
        safe_card("flag", "nh-sc-coral", "Block or report in two taps", "দু-ট্যাপে ব্লক বা রিপোর্ট",
                  "Call 112 or 181 from any chat.", "যেকোনো চ্যাট থেকে ১১২ বা ১৮১-এ ফোন।"),
    ])
    faq_html = "".join(f"<details{' open' if i == 0 else ''}><summary>{both(q_en, q_bn)}</summary><p>{both(a_en, a_bn)}</p></details>"
                       for i, (q_en, q_bn, a_en, a_bn) in enumerate(HOME_FAQ))

    html = f"""{head(HOME_TITLE_EN, HOME_TITLE_BN, HOME_DESCRIPTION, "", script("home.js") + home_schema(HOME_FAQ))}
<body class="nh">
{header(on_home=True)}
<main>
  <section class="nh-hero">
    <div class="nh-hero-text">
      <h1>{both('Make real friends<br class="nh-br"> in Bengal.', 'বাংলায় নতুন বন্ধু,<br class="nh-br"> সত্যিকারের।')}</h1>
      <p class="nh-sub">{both("Adda, study partners and travel buddies. Play online games with verified people near you.",
                              "আড্ডা, পড়ার সঙ্গী আর ঘোরার সঙ্গী। কাছের যাচাই করা মানুষদের সঙ্গে অনলাইন গেম খেলুন।")}</p>
      <div class="nh-cta">{dl}</div>
    </div>
    <div class="nh-art" aria-hidden="true">
      {nh_bubble("nh-b1", "Adda this evening?", "আজ সন্ধ্যায় আড্ডা হবে?", "Riti · Howrah", "রিতি · হাওড়া")}
      <div class="nh-phone"><img src="{asset("img/app-picks.webp")}" alt="" width="720" height="1560"></div>
      {nh_bubble("nh-b3", "Ludo after work?", "অফিসের পর এক দান লুডো?", "Ayan opened a room", "আয়ান ঘর খুলেছেন")}
    </div>
    <div class="nh-stats{"" if STAT_DOWNLOADS >= SHOW_DOWNLOADS_FROM else " nh-stats-2"}">
      {f'<div><b>{count(STAT_DOWNLOADS)}<i>+</i></b>{both("downloads", "ডাউনলোড")}</div>' if STAT_DOWNLOADS >= SHOW_DOWNLOADS_FROM else ""}
      <div><b>{count(STAT_VERIFIED)}<i>+</i></b>{both("verified members", "যাচাই করা সদস্য")}</div>
      <div><b>{count(STAT_RATING, 1)}<em>★</em></b>{both("on Google Play", "Google Play-তে")}</div>
    </div>
  </section>

  <section class="nh-sec">
    <div class="nh-head">
      <h2>{both("Meet the way you like", "যেভাবে চান, সেভাবে আলাপ")}</h2>
      <p>{both("Not just chat. Small addas, studying together, games, learning and trips.", "শুধু চ্যাট নয়। ছোট আড্ডা, একসঙ্গে পড়া, খেলা, শেখা আর ঘোরা।")}</p>
    </div>
    <div class="nh-shots">{ways}</div>
    {travel}
  </section>

  <section class="nh-sec nh-band" id="how">
    <div class="nh-head"><h2>{both("Start in three steps", "তিন ধাপে শুরু")}</h2></div>
    <ol class="nh-steps">{steps_html}</ol>
  </section>

  <section class="nh-sec nh-safe" id="safe">
    <div class="nh-head">
      <h2>{both("Safe by design", "শুরু থেকেই নিরাপদ")}</h2>
      <p>{both("Made so everyone, especially women, feels at ease.", "সবাই, বিশেষ করে মহিলারা, যাতে নিশ্চিন্তে থাকতে পারেন।")}</p>
    </div>
    <div class="nh-safe-grid">{safety_html}</div>
  </section>

  <section class="nh-sec nh-rating">
    <div>
      <div class="nh-score">{both(STAT_RATING, bn_num(STAT_RATING))}</div>
      <div class="nh-stars" role="img" aria-label="{STAT_RATING} out of 5">{STAR * 5}</div>
      <div class="nh-of">{both("on Google Play", "Google Play-তে")}</div>
    </div>
    <div>
      <h2>{both(f"Rated {STAT_RATING} by the people using it", f"যাঁরা ব্যবহার করছেন, তাঁদের রেটিং {bn_num(STAT_RATING)}")}</h2>
      <p>{both("Mon Mela is free. No ads, and we never sell your data.", "মনমেলা বিনামূল্যে। কোনো বিজ্ঞাপন নেই, আর আপনার তথ্য কখনও বিক্রি হয় না।")}</p>
      <a class="nh-link" href="{reviews}">{both("Read the reviews on Google Play", "Google Play-তে রিভিউ পড়ুন")}</a>
    </div>
    {review_strip()}
  </section>

  <section class="nh-sec nh-band nh-faq" id="qa">
    <h2>{both("Questions", "প্রশ্ন")}</h2>
    <div>{faq_html}<p class="nh-more"><a href="help.html">{both("More answers in Help", "আরও উত্তর সাহায্যে")}</a></p></div>
  </section>

  <section class="nh-closing">
    <h2>{both("Make the city feel smaller", "শহরটাকে আপন করে নিন")}</h2>
    <div>{get_app_button("btn btn-primary nh-dl")}</div>
  </section>
</main>
<a class="sticky-dl" href="{play}" aria-hidden="true" tabindex="-1">{PLAY_ICON}{both("Download free on Google Play", "Google Play-তে ফ্রি ডাউনলোড")}</a>
{footer(on_home=True)}
</body>
</html>
"""
    (ROOT / "index.html").write_text(html, encoding="utf-8")


# ------------------------------------------------------------ app download

HOME_TITLE_EN = "Mon Mela (মনমেলা) – Bengali Friendship App for Kolkata &amp; West Bengal"
HOME_TITLE_BN = "মনমেলা – কলকাতা ও পশ্চিমবঙ্গের বন্ধুত্বের অ্যাপ"
HOME_DESCRIPTION = ("Mon Mela (মনমেলা) is a free Bengali friendship app for Kolkata and West Bengal. "
                    "Find friends nearby who love what you love, and join adda meetups. Not a dating app.")


def strip_tags(html):
    """Plain text of an HTML snippet (for structured data, which must not contain markup)."""
    return re.sub(r"<[^>]+>", "", html)


def home_schema(faq):
    """Structured data (schema.org JSON-LD) for the home page, so Google understands what
    Mon Mela is: the organisation, the website, the Android app (free) and the FAQ.
    Only facts that are true on the page; no ratings (we don't have public ones yet)."""
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Organization",
                "@id": f"{SITE}/#org",
                "name": "Mon Mela",
                "alternateName": ["মনমেলা", "Monmela", "Mon Mela app"],
                "url": f"{SITE}/",
                "logo": f"{SITE}/icon-512.png",
                "email": EMAIL,
                "areaServed": "West Bengal, India",
                # every official profile: helps Google join them into one "Mon Mela" (and a knowledge panel)
                "sameAs": [url for url in (PLAY_URL, INSTAGRAM_URL, FACEBOOK_URL, YOUTUBE_URL, LINKEDIN_URL) if url],
            },
            {
                "@type": "WebSite",
                "@id": f"{SITE}/#website",
                "name": "Mon Mela",
                "alternateName": "মনমেলা",
                "url": f"{SITE}/",
                "inLanguage": ["en", "bn"],
                "publisher": {"@id": f"{SITE}/#org"},
            },
            {
                "@type": "MobileApplication",
                "name": "Mon Mela",
                "alternateName": ["মনমেলা", "Monmela"],
                "operatingSystem": "Android",
                "applicationCategory": "SocialNetworkingApplication",
                "description": HOME_DESCRIPTION,
                "url": f"{SITE}/",
                "downloadUrl": PLAY_URL or f"{SITE}/download",
                "installUrl": PLAY_URL or f"{SITE}/download",
                "inLanguage": ["bn", "en"],
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"},
                "publisher": {"@id": f"{SITE}/#org"},
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q_en,
                     "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a_en)}}
                    for q_en, _q_bn, a_en, _a_bn in faq
                ],
            },
        ],
    }
    # "</" can't appear inside a <script> block; JSON allows it escaped as "<\/".
    return ('<script type="application/ld+json">'
            + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>")


def sitemap():
    """sitemap.xml: every public page with today's date, so Google finds and re-reads them.
    The URLs match each page's canonical link."""
    today = datetime.date.today().isoformat()
    paths = ["", "download", "join", "ambassador", "partners", "creators", "host", "help.html", "contact.html", "privacy.html", "terms.html", "delete-account.html", "child-safety.html"]
    urls = "".join(f"  <url><loc>{SITE}/{p}</loc><lastmod>{today}</lastmod></url>\n" for p in paths)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n",
        encoding="utf-8")
    # robots.txt: crawling stays allowed even with NOINDEX, because Google must read the pages to see
    # the noindex tag and drop them (a blocked page can stay in search). No sitemap while NOINDEX.
    robots = "User-agent: *\nAllow: /\n" if NOINDEX else f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n"
    (ROOT / "robots.txt").write_text(robots, encoding="utf-8")


def get_app_button(cls="btn btn-primary", short=False, label=None):
    """The site's one download button, to Google Play. Says "Download": the word people look for.
    `label` (en, bn) overrides the text, e.g. for the closing band."""
    play = PLAY_URL or TEST_PLAY_URL
    if play:
        label = label or (("Download", "ডাউনলোড") if short else
                          ("Download free on Google Play", "Google Play-তে ফ্রি ডাউনলোড"))
        return f'<a class="{cls}" href="{play}">{both(*label)}</a>'
    label = ("Download", "ডাউনলোড") if short else ("Download for Android", "অ্যান্ড্রয়েডে ডাউনলোড করুন")
    return f'<a class="{cls}" href="download.html">{both(*label)}</a>'


def qr_svg(url):
    """QR code (inline SVG) so people on a computer can open the download page on their phone."""
    import qrcode
    import qrcode.image.svg
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, border=2)
    svg = img.to_string(encoding="unicode")
    return svg[svg.index("<svg"):]  # drop the <?xml ...?> line


# iPhone waitlist (24 Dec 2026): Download page only (Raja: not on the home page), email only.
# waitlist.js calls public.join_ios_waitlist (app repo migration 20261228000000_ios_waitlist.sql).
# The publishable key is the public one the app also ships with (never the secret/service key).
# Empty key: the form is left out and the page keeps its "comes later" line.
SUPABASE_URL = "https://jcbhxvbdpxjaqjkbglci.supabase.co"
SUPABASE_PUBLISHABLE_KEY = ""


def ios_waitlist():
    if not SUPABASE_PUBLISHABLE_KEY:
        return f'<p class="dl-meta">{both("On iPhone? The iPhone version comes later.", "iPhone? iPhone ভার্সন পরে আসবে।")}</p>'
    return f"""<form class="ios-wait" id="ios-wait" novalidate data-url="{SUPABASE_URL}" data-key="{SUPABASE_PUBLISHABLE_KEY}">
        <h2>{both("On iPhone?", "iPhone ব্যবহার করেন?")}</h2>
        <p>{both("Mon Mela is on Android for now. Leave your email and we'll write once, when it's on the App Store.",
                 "মনমেলা এখন শুধু Android-এ। ইমেল দিন, App Store-এ এলে একবার জানিয়ে দেব।")}</p>
        <div class="ios-row">
          <input type="email" name="email" required autocomplete="email" inputmode="email" placeholder="you@gmail.com" aria-label="Email">
          <input type="text" name="website" class="ios-hp" tabindex="-1" autocomplete="off" aria-hidden="true">
          <button class="btn btn-primary" type="submit">{both("Notify me", "জানিয়ে দিন")}</button>
        </div>
        <p class="ios-small">{both('Used only for that one email. <a href="privacy.html">Privacy</a>',
                                   'শুধু ওই একটা ইমেলের জন্য। <a href="privacy.html">প্রাইভেসি</a>')}</p>
        <p class="ios-msg ios-ok" role="status" hidden>{both("Done! We'll email you when Mon Mela is on iPhone.", "হয়ে গেছে! iPhone-এ এলে আপনাকে ইমেল করব।")}</p>
        <p class="ios-msg ios-bad" role="alert" hidden>{both("Please check the email address.", "ইমেল ঠিকানাটা একবার দেখে নিন।")}</p>
        <p class="ios-msg ios-fail" role="alert" hidden>{both("Couldn't save it just now. Please try again in a minute.", "এখন রাখা গেল না। এক মিনিট পরে আবার চেষ্টা করুন।")}</p>
      </form>"""


def download():
    """monmela.in/download: the address to share everywhere. Its target changes, the link never does."""
    page_url = f"{SITE}/download"

    if PLAY_URL:  # after launch: a real page with the Google Play button (Google can list it; a redirect it would drop)
        points = [
            ("Free, no ads", "বিনামূল্যে, বিজ্ঞাপন নেই"),
            ("Every member photo-verified with a live selfie", "প্রত্যেক সদস্য লাইভ সেলফিতে ছবি-যাচাই করা"),
            ("Chat opens only when both say yes", "দুজনে রাজি হলে তবেই চ্যাট"),
            ("বাংলা and English", "বাংলা আর English"),
            ("Android 7 or newer", "Android 7 বা তার নতুন"),
        ]
        ticks = "".join(f"<li>{both(en, bn)}</li>" for en, bn in points)
        html = f"""{head("Download Mon Mela – Free Bengali Friendship App on Google Play",
                        "মনমেলা ডাউনলোড – Google Play-তে বিনামূল্যে",
                        "Download Mon Mela (মনমেলা), the free Bengali friendship app for Kolkata and West Bengal, from Google Play. "
                        "Photo-verified people near you. Friendship, not dating.", "download", script("waitlist.js"))}
<body class="home dl">
{header()}
<section class="intro">
  {festoon()}
  <div class="intro-inner">
    <div>
      <h1>{both("Download Mon Mela", "মনমেলা ডাউনলোড করুন")}</h1>
      <p class="lede">{both(
          "The free Bengali friendship app for Kolkata and West Bengal. Meet photo-verified people near you who love what you love.",
          "কলকাতা আর পশ্চিমবঙ্গের বিনামূল্যের বাঙালি বন্ধুত্বের অ্যাপ। কাছের ছবি-যাচাই করা মানুষের সঙ্গে আলাপ করুন, যাঁদের সঙ্গে পছন্দ মেলে।")}</p>
      <a class="btn btn-primary btn-big" href="{PLAY_URL}" rel="noopener">{both("Download free on Google Play", "Google Play থেকে ফ্রি ডাউনলোড")}</a>
      <ul class="dl-ticks">{ticks}</ul>
      {ios_waitlist()}
    </div>
  </div>
</section>
{footer()}
</body>
</html>
"""
        (ROOT / "download.html").write_text(html, encoding="utf-8")
        return

    steps = [
        ('Tap "Download APK". If Chrome says the file might be harmful, tap "Download anyway".',
         '"ডাউনলোড APK" চাপুন। Chrome যদি বলে ফাইলটি ক্ষতিকর হতে পারে, "Download anyway" চাপুন।'),
        ("Open the file: tap the download notification, or go to Files, then Downloads, then mon-mela.apk.",
         "ফাইলটি খুলুন: ডাউনলোডের নোটিফিকেশনে চাপুন, অথবা Files, তারপর Downloads, তারপর mon-mela.apk।"),
        ('If your phone asks, turn on "Allow from this source" for Chrome (or Files), then go back.',
         'ফোন জিজ্ঞেস করলে Chrome (বা Files)-এর জন্য "Allow from this source" চালু করে ফিরে আসুন।'),
        ('Tap "Install". If Play Protect shows a warning, tap "More details", then "Install anyway".',
         '"Install" চাপুন। Play Protect সতর্ক করলে "More details", তারপর "Install anyway" চাপুন।'),
        ("Open Mon Mela and sign in with Google.", "মনমেলা খুলে Google দিয়ে লগইন করুন।"),
    ]
    steps_html = "".join(f"<li><p>{both(en, bn)}</p></li>" for en, bn in steps)

    # Google Play test (while TEST_JOIN_URL is set): two steps, ONE big button at a time.
    # Without JavaScript both steps show their own button; download.js turns this into a guided
    # flow: the big button does step 1, then becomes step 2, and remembers where you were.
    play_flow = ""
    if TEST_PLAY_URL:  # testers: one button, straight to the app on Google Play
        play_flow = f"""<a class="btn btn-primary btn-big" href="{TEST_PLAY_URL}">{both("Open in Google Play", "Google Play-তে খুলুন")}</a>
        <p class="dl-meta">{both(
            "Use the Gmail you joined the Mon Mela test with.",
            "যে Gmail দিয়ে মনমেলা টেস্টে যোগ দিয়েছেন, সেটাই ব্যবহার করুন।")}</p>"""
    elif TEST_JOIN_URL:
        play_flow = f"""<div class="flow" id="flow">
        <ol class="play-steps">
          <li id="step1"><span>{both("Join the Mon Mela testers group", "মনমেলা টেস্টার গ্রুপে যোগ দিন")}</span>
            <a class="btn btn-primary step-btn" href="{TEST_GROUP_URL}" target="_blank" rel="noopener">{both("Join group", "গ্রুপে যোগ দিন")}</a></li>
          <li id="step2"><span>{both("Become a tester, then install from Google Play", "টেস্টার হন, তারপর Google Play থেকে ইনস্টল করুন")}</span>
            <a class="btn btn-primary step-btn" href="{TEST_JOIN_URL}" target="_blank" rel="noopener">{both("Become a tester", "টেস্টার হন")}</a></li>
        </ol>
        <!-- download.js shows this single button instead of the two above -->
        <a class="btn btn-primary btn-big" id="flow-btn" href="{TEST_GROUP_URL}" target="_blank" rel="noopener" hidden
           data-group="{TEST_GROUP_URL}" data-join="{TEST_JOIN_URL}">
          <span class="l" lang="en" data-en1="Step 1: Join the testers group" data-en2="Step 2: Become a tester"
                data-en3="Open the tester page again">Step 1: Join the testers group</span><span class="l" lang="bn"
                data-bn1="ধাপ ১: টেস্টার গ্রুপে যোগ দিন" data-bn2="ধাপ ২: টেস্টার হন"
                data-bn3="টেস্টার পেজ আবার খুলুন">ধাপ ১: টেস্টার গ্রুপে যোগ দিন</span></a>
        <p class="dl-meta" id="flow-hint">{both(
            "Use the same Gmail as your phone's Play Store. It takes about a minute.",
            "ফোনের Play Store-এ যে Gmail আছে সেটাই ব্যবহার করুন। মিনিটখানেক লাগে।")}</p>
        <p class="dl-meta" id="flow-done" hidden>{both(
            'On the tester page, tap "Download it on Google Play" and install. Not working yet? Wait 15 minutes after joining the group, then try again.',
            'টেস্টার পেজে "Download it on Google Play" চেপে ইনস্টল করুন। কাজ না করলে গ্রুপে যোগ দেওয়ার ১৫ মিনিট পরে আবার চেষ্টা করুন।')}
          <button type="button" class="link-btn" id="flow-restart">{both("Start again", "আবার শুরু করুন")}</button></p>
      </div>"""

    # The APK: during the Play test it's folded away under "Can't use Google Play?" with its own
    # install steps; without a Play test it's the main, big button and the steps get a section.
    on_play = bool(TEST_PLAY_URL or TEST_JOIN_URL)
    apk_button_cls = "btn-ghost" if on_play else "btn-primary btn-big"
    apk_button = (f'<a class="btn {apk_button_cls}" id="apk" href="{APK_FILE}" download="mon-mela.apk">'
                  f'{both("Download APK", "ডাউনলোড APK")}</a>'
                  f'<p class="dl-meta">{both("Android app", "অ্যান্ড্রয়েড অ্যাপ")}<span id="apk-size"></span></p>')
    if on_play:
        apk_block = f"""<details class="apk-more" id="get">
        <summary>{both("Can't use Google Play? Download the APK instead", "Google Play চালাতে পারছেন না? APK ডাউনলোড করুন")}</summary>
        {apk_button}
        <ol class="apk-steps">{steps_html}</ol>
      </details>"""
        steps_section = ""
    else:
        apk_block = f'<div id="get">{apk_button}</div>'
        steps_section = f"""<section class="steps" aria-labelledby="install">
    <h2 id="install">{both("Installing the APK", "APK কীভাবে ইনস্টল করবেন")}</h2>
    <ol>{steps_html}</ol>
  </section>
"""

    help_items = [
        ("Google Play says the app isn't available", "Google Play বলছে অ্যাপটি পাওয়া যাচ্ছে না",
         "Mon Mela is in a closed test, so only testers can install it. Check that your phone's Play Store uses "
         f"the Gmail you joined the test with. Not a tester yet? Write to us at {EMAIL}.",
         "মনমেলা এখন ক্লোজড টেস্টে, তাই শুধু টেস্টাররাই ইনস্টল করতে পারেন। ফোনের Play Store-এ সেই Gmail আছে কি না দেখুন, "
         f"যেটা দিয়ে টেস্টে যোগ দিয়েছেন। এখনও টেস্টার নন? আমাদের লিখুন: {EMAIL}।"),
        ("Chrome says the file might be harmful", "Chrome বলছে ফাইলটি ক্ষতিকর হতে পারে",
         'Chrome says this about every app downloaded outside the Play Store. Tap "Download anyway".',
         'Play Store-এর বাইরে থেকে নামানো সব অ্যাপের ক্ষেত্রেই Chrome এটা বলে। "Download anyway" চাপুন।'),
        ("Nothing happens when I tap Download", "ডাউনলোড চাপলে কিছু হচ্ছে না",
         f"You may be inside Instagram, Facebook or another app's browser, which often blocks downloads. "
         f"Open <strong>monmela.in/download</strong> in Chrome and try again.",
         f"আপনি হয়তো Instagram, Facebook বা অন্য কোনো অ্যাপের ভেতরের ব্রাউজারে আছেন, যেখানে ডাউনলোড প্রায়ই আটকে যায়। "
         f"Chrome-এ <strong>monmela.in/download</strong> খুলে আবার চেষ্টা করুন।"),
        ('"App not installed" or "problem parsing the package"', '"App not installed" বা "problem parsing the package"',
         "The download probably didn't finish. Delete mon-mela.apk from Downloads and download it again on Wi-Fi "
         "or a steady connection. Mon Mela needs Android 7 or newer and some free space.",
         "সম্ভবত ডাউনলোড পুরো হয়নি। Downloads থেকে mon-mela.apk মুছে Wi-Fi বা ভালো নেটওয়ার্কে আবার ডাউনলোড করুন। "
         "মনমেলা চালাতে Android 7 বা তার নতুন ভার্সন আর কিছুটা ফাঁকা জায়গা লাগে।"),
        ('"Conflicts with an existing package"', '"Conflicts with an existing package"',
         "An older copy of Mon Mela from somewhere else is on your phone. Uninstall it, then install this one. "
         "Your account and chats are safe: they're stored online, not on the phone.",
         "অন্য জায়গা থেকে নেওয়া মনমেলার পুরোনো কপি ফোনে আছে। সেটা আনইনস্টল করে এটা ইনস্টল করুন। "
         "আপনার অ্যাকাউন্ট আর চ্যাট নিরাপদ: সেগুলো অনলাইনে রাখা থাকে, ফোনে নয়।"),
        ("How do I update the app?", "অ্যাপ আপডেট করব কীভাবে?",
         "Download it again from this page and install it over the old one. Nothing is lost. "
         "Once Mon Mela is on Google Play, you can update it there.",
         "এই পেজ থেকে আবার ডাউনলোড করে পুরোনোটার ওপরেই ইনস্টল করুন। কিছুই হারাবে না। "
         "মনমেলা Google Play-তে এলে সেখান থেকেই আপডেট করতে পারবেন।"),
    ]
    help_html = "".join(
        f'<details><summary>{both(q_en, q_bn)}</summary><p>{both(a_en, a_bn)}</p></details>'
        for q_en, q_bn, a_en, a_bn in help_items)

    html = f"""{head("Download Mon Mela for Android", "অ্যান্ড্রয়েডে মনমেলা ডাউনলোড",
                    "Download the Mon Mela app for Android: free, Bengali-first friendship app for West Bengal.",
                    "download", script("download.js"))}
<body class="home dl">
{header()}
<section class="intro">
  {festoon()}
  <div class="intro-inner">
    <div>
      <h1>{both("Mon Mela for your Android phone", "আপনার অ্যান্ড্রয়েড ফোনে মনমেলা")}</h1>
      <p class="lede">{both(
          "Free. For Mon Mela testers: tap the button to open the app on Google Play and install or update it.",
          "বিনামূল্যে। মনমেলা টেস্টারদের জন্য: বোতাম চাপলেই Google Play-তে অ্যাপটি খুলবে, সেখান থেকে ইনস্টল বা আপডেট করুন।")}</p>

      <!-- Shown by download.js inside Instagram/Facebook-style in-app browsers -->
      <div class="dl-note" id="inapp" hidden>
        <p>{both("Downloads often fail inside Instagram, Facebook and similar apps. Open this page in your browser first.",
                 "Instagram, Facebook-এর মতো অ্যাপের ভেতরে ডাউনলোড প্রায়ই আটকে যায়। আগে পেজটা ব্রাউজারে খুলুন।")}</p>
        <div class="actions">
          <a class="btn btn-primary" href="intent://monmela.in/download#Intent;scheme=https;end">{both("Open in browser", "ব্রাউজারে খুলুন")}</a>
          <button type="button" class="btn btn-ghost" id="copy">{both("Copy link", "লিংক কপি করুন")}</button>
        </div>
        <input id="page-link" readonly value="{page_url}" aria-label="Page link">
      </div>

      <!-- Shown by download.js on iPhone and iPad -->
      <div class="dl-note" id="ios" hidden>
        <p>{both("Mon Mela is on Android for now. The iPhone version comes later.",
                 "মনমেলা এখন শুধু অ্যান্ড্রয়েডে। iPhone ভার্সন পরে আসবে।")}</p>
      </div>

      {play_flow}
      {apk_block}
      <!-- Shown by download.js if the APK isn't on the site yet, instead of a broken button -->
      <p class="dl-note" id="soon" hidden>{both("The download will be ready very soon. Please check back in a day.",
                                               "ডাউনলোড খুব শিগগিরই তৈরি হবে। একদিন পরে আবার দেখুন।")}</p>
      <p class="not-dating">{both("For friendship, not dating. Adults 18+ only.", "বন্ধুত্বের জন্য, ডেটিংয়ের জন্য নয়। শুধু ১৮+।")}</p>
    </div>

    <div class="dl-visual">
      {phone("welcome", lazy=False)}
      <!-- Computers only (CSS): scan to open this page on the phone -->
      <figure class="dl-qr">
        {qr_svg(page_url)}
        <figcaption>{both("On a computer? Scan with your phone's camera to open this page there.",
                          "কম্পিউটারে আছেন? ফোনের ক্যামেরায় স্ক্যান করে পেজটা ফোনে খুলুন।")}</figcaption>
      </figure>
    </div>
  </div>
</section>

<main class="home-main">
  {steps_section}
  <section class="faq" aria-labelledby="help">
    <h2 id="help">{both("If something goes wrong", "সমস্যা হলে")}</h2>
    {help_html}
  </section>
</main>
{footer()}
</body>
</html>
"""
    (ROOT / "download.html").write_text(html, encoding="utf-8")


def adda():
    """monmela.in/adda?id=…: where a shared Adda Table link lands when the app can't open it
    (no app yet, iPhone, computer). With the app on Android, the link opens the table in the app
    directly (App Links: .well-known/assetlinks.json) and this page never shows.
    GitHub Pages serves adda.html at /adda. Not in the sitemap and noindex: it has no content of its own."""
    get_url = PLAY_URL or TEST_PLAY_URL or f"{SITE}/download"  # people without the app
    html = f"""{head("You're invited to an adda", "আপনাকে একটা আড্ডায় ডাকা হয়েছে",
                    "Someone shared an Adda Table on Mon Mela. Open it in the app to see who's going.",
                    "adda", '<meta name="robots" content="noindex">' + chr(10) + script("adda.js"))}
<body class="home dl">
{header()}
<section class="intro">
  {festoon()}
  <div class="intro-inner">
    <div>
      <h1>{both("You're invited to an adda", "আপনাকে একটা আড্ডায় ডাকা হয়েছে")}</h1>
      <p class="lede">{both(
          "Someone shared an Adda Table with you. Open it in the Mon Mela app to see the topic, "
          "who's going, and ask for a seat.",
          "কেউ আপনার সঙ্গে একটা আড্ডা টেবিল শেয়ার করেছেন। বিষয়, কারা যাচ্ছেন দেখতে আর জায়গা চাইতে "
          "মনমেলা অ্যাপে খুলুন।")}</p>

      <!-- adda.js shows this on Android when the link has a table id. Without the app installed,
           Android opens get_url instead. -->
      <div class="actions" id="open" hidden>
        <a class="btn btn-primary btn-big" id="open-btn" href="{get_url}"
           data-host="monmela.in" data-fallback="{get_url}">{both("Open in the app", "অ্যাপে খুলুন")}</a>
      </div>
      <p class="dl-meta" id="open-hint" hidden>{both(
          "Don't have the app yet? The button takes you to Google Play.",
          "অ্যাপ নেই? বোতামটা আপনাকে Google Play-তে নিয়ে যাবে।")}</p>

      <div class="actions" id="get">
        <a class="btn btn-ghost" href="{get_url}">{both("Download the app", "অ্যাপ ডাউনলোড করুন")}</a>
      </div>

      <!-- Shown by adda.js on iPhone and iPad -->
      <div class="dl-note" id="ios" hidden>
        <p>{both("Mon Mela is on Android for now. The iPhone version comes later.",
                 "মনমেলা এখন শুধু অ্যান্ড্রয়েডে। iPhone ভার্সন পরে আসবে।")}</p>
      </div>
      <p class="not-dating">{both("For friendship, not dating. Adults 18+ only.", "বন্ধুত্বের জন্য, ডেটিংয়ের জন্য নয়। শুধু ১৮+।")}</p>
    </div>

    <div class="dl-visual">
      {phone("welcome", lazy=False)}
    </div>
  </div>
</section>
{footer()}
</body>
</html>
"""
    (ROOT / "adda.html").write_text(html, encoding="utf-8")


def ludo():
    """monmela.in/ludo?code=K7Q2XD (build 32 Ludo rooms): where a shared room link lands when the
    app can't open it (no app yet, iPhone, computer). With the app on Android the link opens the
    room in the app (App Links) and this page never shows. ludo.js puts the code on the page,
    points "Open in Mon Mela" at the room, and adds the sharer's invite code (&ref=…) to the
    Google Play link so the install counts for them. noindex, not in the sitemap."""
    get_url = PLAY_URL or TEST_PLAY_URL or f"{SITE}/download"
    html = f"""{head("You're invited to play Ludo", "আপনাকে লুডো খেলতে ডাকা হয়েছে",
                    "A friend made a Ludo room on Mon Mela. Join with the code in the app.",
                    "ludo", '<meta name="robots" content="noindex">' + chr(10) + script("ludo.js") + chr(10) +
                    '<style>.room-code{margin:20px 0 4px;font:800 44px/1.1 var(--display,inherit);letter-spacing:.18em;'
                    'color:#F5B023;}</style>')}
<body class="home dl">
{header()}
<section class="intro">
  {festoon()}
  <div class="intro-inner">
    <div>
      <h1>{both("You're invited to play Ludo", "আপনাকে লুডো খেলতে ডাকা হয়েছে")}</h1>
      <p class="lede">{both(
          "A friend made a Ludo room on Mon Mela, the friendship app for Bengal. Open it in the app "
          "to join. Everyone playing is photo-verified.",
          "মনমেলায়, বাংলার বন্ধুত্বের অ্যাপে, এক বন্ধু লুডো রুম বানিয়েছেন। যোগ দিতে অ্যাপে খুলুন। "
          "যাঁরা খেলেন, সবার ছবি যাচাই করা।")}</p>

      <!-- ludo.js fills the code in (only a valid 6-letter code from the link). -->
      <div class="room-code" id="code" hidden aria-label="Room code"></div>

      <div class="actions" id="open" hidden>
        <a class="btn btn-primary btn-big" id="open-btn" href="{get_url}"
           data-host="monmela.in" data-fallback="{get_url}">{both("Open in Mon Mela", "মনমেলায় খুলুন")}</a>
      </div>
      <div class="actions" id="get">
        <a class="btn btn-ghost" id="get-btn" href="{get_url}">{both("Get it free on Google Play", "Google Play থেকে ফ্রি নিন")}</a>
      </div>
      <p class="dl-meta">{both(
          "New here? After a quick selfie check, open Games, then Ludo, then Join with code.",
          "নতুন? ছোট্ট সেলফি যাচাইয়ের পর গেমস → লুডো → কোড দিয়ে যোগ দিন খুলুন।")}</p>

      <div class="dl-note" id="ios" hidden>
        <p>{both("Mon Mela is on Android for now. The iPhone version comes later.",
                 "মনমেলা এখন শুধু অ্যান্ড্রয়েডে। iPhone ভার্সন পরে আসবে।")}</p>
      </div>
      <p class="not-dating">{both("For friendship, not dating. Adults 18+ only.", "বন্ধুত্বের জন্য, ডেটিংয়ের জন্য নয়। শুধু ১৮+।")}</p>
    </div>

    <div class="dl-visual">
      {phone("welcome", lazy=False)}
    </div>
  </div>
</section>
{footer()}
</body>
</html>
"""
    (ROOT / "ludo.html").write_text(html, encoding="utf-8")


def get_link():
    """monmela.in/get: the short download link for Instagram and posts (23 Dec 2026). Sends phones
    straight to the Play listing (Android opens the Play Store app); iPhones go to the download page,
    which explains the app is Android-only for now. ?s=whatsapp (or any word) changes the source
    Play Console shows under acquisition; without it the source is instagram."""
    play = PLAY_URL
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Get Mon Mela on Google Play</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="https://monmela.in/download">
<script>
(function () {{
  var ua = navigator.userAgent || '';
  var ios = /iPhone|iPad|iPod/i.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  if (ios) {{ location.replace('download'); return; }}
  var s = (new URLSearchParams(location.search).get('s') || 'instagram').replace(/[^a-z0-9_-]/gi, '').slice(0, 30) || 'instagram';
  var ref = encodeURIComponent('utm_source=' + s + '&utm_medium=social&utm_campaign=get_link');
  location.replace('{play}&referrer=' + ref);
}})();
</script>
<meta http-equiv="refresh" content="1; url={play}">
<style>body{{font-family:sans-serif;background:#0B3B37;color:#FFF6E5;display:flex;min-height:100vh;
align-items:center;justify-content:center;margin:0;text-align:center}}a{{color:#F5B023;font-size:20px}}</style>
</head>
<body>
<p>Opening Google Play…<br><br><a href="{play}">Get Mon Mela on Google Play</a></p>
</body>
</html>
"""
    (ROOT / "get.html").write_text(html, encoding="utf-8")


def assetlinks():
    """.well-known/assetlinks.json: proves to Android that this site belongs to the app, so
    /adda links open the app without asking. Needs the app's SHA-256 signing fingerprints
    (Play Console → App integrity). Written only once APP_SHA256 is filled in."""
    if not APP_SHA256:
        return
    data = [{"relation": ["delegate_permission/common.handle_all_urls"],
             "target": {"namespace": "android_app", "package_name": APP_ID,
                        "sha256_cert_fingerprints": APP_SHA256}}]
    folder = ROOT / ".well-known"
    folder.mkdir(exist_ok=True)
    (folder / "assetlinks.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def form_link(role, body):
    """The join form with this role pre-picked; until the form exists, an e-mail to us with the questions."""
    label = ROLES[role]
    if JOIN_FORM_URL:
        prefill = f"?usp=pp_url&{JOIN_FORM_ROLE_ENTRY}={quote(label)}" if JOIN_FORM_ROLE_ENTRY else ""
        return JOIN_FORM_URL + prefill, ' target="_blank" rel="noopener"'
    return f"mailto:{EMAIL}?subject={quote(label + ' - Mon Mela')}&body={quote(body)}", ""


def bullet_list(items):
    """A plain list of (English, Bengali) lines, marigold markers."""
    return "<ul>" + "".join(f"<li>{both(en, bn)}</li>" for en, bn in items) + "</ul>"


def icon_list(items):
    """Icon + title + line items (the "What you get" style)."""
    return "<ul>" + "".join(f"<li>{icon(i)}<div><h3>{both(t_en, t_bn)}</h3><p>{both(d_en, d_bn)}</p></div></li>"
                            for i, t_en, t_bn, d_en, d_bn in items) + "</ul>"


def join_page(file, path, title, description, intro, art, main):
    """Shared frame of the ambassador and partner pages: dusk intro with an Adda Table card pair, then sections."""
    h1_en, h1_bn, lede_en, lede_bn, button, meta = intro
    html = f"""{head(*title, description, path)}
<body class="home join">
{header()}
<section class="intro">
  {festoon()}
  <div class="intro-inner">
    <div>
      <h1>{both(h1_en, h1_bn)}</h1>
      <p class="lede">{both(lede_en, lede_bn)}</p>
      <div class="actions">{button}</div>
      <p class="dl-meta">{both(*meta)}</p>
    </div>
    <div class="adda-art join-art" aria-hidden="true">{art}</div>
  </div>
</section>
<main class="home-main">
{main}
</main>
{footer()}
</body>
</html>
"""
    (ROOT / file).write_text(html, encoding="utf-8")


def steps_list(items):
    """A numbered run of steps (the download page's dashed-line style), each with a title and a line."""
    lis = "".join(f"<li><h3>{both(t_en, t_bn)}</h3><p>{both(d_en, d_bn)}</p></li>" for t_en, t_bn, d_en, d_bn in items)
    return f"<ol>{lis}</ol>"


def ambassador():
    """monmela.in/ambassador: the Founding Ambassador programme for college students.
    28 Dec 2026 (Raja): made easy (share your invite link; hosting an adda is a bonus), rewards as a
    ladder, a certificate preview at the top, apply by Instagram message, share on WhatsApp."""
    mail_href, mail_target = form_link("ambassador",
                                       "Name:\nCollege:\nCourse and year:\nAge:\nPhone / WhatsApp:\nInstagram (optional):\n")
    dm = "https://ig.me/m/" + INSTAGRAM_HANDLE.lstrip("@")
    apply_btn = (f'<a class="btn btn-primary btn-big amb-apply" href="{dm}" target="_blank" rel="noopener">'
                 f'{INSTAGRAM_ICON}{both("Apply on Instagram", "Instagram-এ আবেদন করুন")}</a>')
    how_to_apply = both(
        f'Message us “Ambassador” with your name and college. No Instagram? <a href="{mail_href}"{mail_target}>Email us</a>.',
        f'আপনার নাম আর কলেজের নাম দিয়ে “Ambassador” লিখে মেসেজ করুন। Instagram নেই? <a href="{mail_href}"{mail_target}>ইমেইল করুন</a>।')

    page = f"{SITE}/ambassador"
    share_en = quote(f"Mon Mela is looking for Campus Ambassadors at every college. Thought of you! {page}")
    share_bn = quote(f"মনমেলা প্রতিটা কলেজে Campus Ambassador খুঁজছে। তোমার কথা মনে পড়ল! {page}")
    share = both(
        f'Know someone perfect for this? <a class="amb-share" href="https://wa.me/?text={share_en}" target="_blank" rel="noopener">Share on WhatsApp</a>',
        f'এর জন্য একদম ঠিক কাউকে চেনেন? <a class="amb-share" href="https://wa.me/?text={share_bn}" target="_blank" rel="noopener">WhatsApp-এ শেয়ার করুন</a>')

    steps = steps_list([
        ("Join and get the ✓", "যোগ দিন, ✓ পান",
         "Install Mon Mela, finish your profile and take the quick selfie. Our team checks it and you get the ✓.",
         "মনমেলা ইনস্টল করুন, প্রোফাইল শেষ করুন আর ছোট্ট সেলফিটা তুলুন। আমাদের টিম দেখে নিলেই ✓ পাবেন।"),
        ("Share your invite link", "নিজের ইনভাইট লিংক শেয়ার করুন",
         "In the app, open Me → Invite friends and share your link in your college WhatsApp groups and on your Insta story. "
         "About 10 minutes a week.",
         "অ্যাপে Me → Invite friends খুলে লিংকটা কলেজের WhatsApp গ্রুপ আর Insta story-তে শেয়ার করুন। "
         "সপ্তাহে মোটে ১০ মিনিট।"),
        ("Bonus: host one campus adda", "বোনাস: ক্যাম্পাসে একটা আড্ডা বসান",
         "If you like, open an Adda Table for a cha adda after class or a fest-prep meetup, in a public place, "
         "and welcome the people who join.",
         "চাইলে ক্লাসের পর চায়ের আড্ডা বা ফেস্টের প্রস্তুতির জন্য একটা আড্ডা টেবিল খুলুন, খোলা জায়গায়, "
         "আর যাঁরা আসেন তাঁদের স্বাগত জানান।"),
    ])

    # Rewards, in the order they come: a ladder.
    ladder = [
        ("Day 1", "প্রথম দিন", "🌱 Founding member badge", "🌱 ফাউন্ডিং মেম্বার ব্যাজ",
         "On your Mon Mela profile as soon as you join the programme.",
         "প্রোগ্রামে যোগ দিলেই আপনার মনমেলা প্রোফাইলে।"),
        ("After 30 days", "৩০ দিন পরে", "Founding Ambassador certificate", "ফাউন্ডিং অ্যাম্বাসাডর সার্টিফিকেট",
         "Signed by the founder. Good for your CV.",
         "প্রতিষ্ঠাতার সই করা। আপনার CV-তে কাজে লাগবে।"),
        ("Host an adda", "আড্ডা বসালে", "LinkedIn recommendation", "LinkedIn-এ সুপারিশ",
         "From the founder, for the adda you hosted.",
         "আপনার বসানো আড্ডার জন্য, প্রতিষ্ঠাতার কাছ থেকে।"),
        ("Most active", "সবচেয়ে সক্রিয় হলে", "City Lead", "সিটি লিড",
         "Lead the next campuses in your city, with your name and college on this page "
         "and a shout-out on our Instagram, if you agree.",
         "নিজের শহরের পরের ক্যাম্পাসগুলোর দায়িত্ব নিন। আপনি রাজি থাকলে এই পেজে কলেজের নাম সহ আপনার নাম, "
         "আর আমাদের Instagram-এ উল্লেখ।"),
        ("Always", "সবসময়", "Free premium for life, and a real say", "আজীবন ফ্রি প্রিমিয়াম, আর আপনার কথার দাম",
         "Every premium feature we ever add stays free for you. Talk to the founder directly and try new features first.",
         "ভবিষ্যতের সব প্রিমিয়াম ফিচার আপনার জন্য ফ্রি। সরাসরি প্রতিষ্ঠাতার সঙ্গে কথা বলুন, নতুন ফিচার সবার আগে চালান।"),
    ]
    ladder_html = "".join(
        f'<li><span class="amb-when">{both(w_en, w_bn)}</span><div><h3>{both(t_en, t_bn)}</h3><p>{both(d_en, d_bn)}</p></div></li>'
        for w_en, w_bn, t_en, t_bn, d_en, d_bn in ladder)

    def bullets(items):
        return "<ul>" + "".join(f"<li>{both(en, bn)}</li>" for en, bn in items) + "</ul>"

    who = bullets([
        ("College students in West Bengal, 18 or older", "পশ্চিমবঙ্গের কলেজ পড়ুয়া, বয়স ১৮ বা তার বেশি"),
        ("In a few college groups: your class, hostel, club or fest team",
         "কলেজের কয়েকটা গ্রুপে আছেন: ক্লাস, হস্টেল, ক্লাব বা ফেস্ট টিম"),
        ("An Android phone", "একটা অ্যান্ড্রয়েড ফোন"),
    ])
    know = bullets([
        ("This is an unpaid volunteer role. There's no stipend, salary or job offer.",
         "এটা অবৈতনিক স্বেচ্ছাসেবী ভূমিকা। কোনো স্টাইপেন্ড, বেতন বা চাকরির প্রস্তাব নেই।"),
        ("Addas happen in public places only, like cafes, canteens and sports grounds.",
         "আড্ডা হয় শুধু সবার জন্য খোলা জায়গায়, যেমন ক্যাফে, ক্যান্টিন আর খেলার মাঠ।"),
        ("We never ask you to add people to groups or to share anyone's number.",
         "আমরা কখনও কাউকে গ্রুপে যোগ করতে বা কারও নম্বর দিতে বলি না।"),
        ("After you message us, we reply with the next steps.",
         "মেসেজ করার পর আমরা পরের ধাপগুলো জানিয়ে দেব।"),
    ])

    # A sample certificate with the badge, at the top (decorative).
    cert = f"""<div class="amb-cert">
      <div class="amb-cert-in">
        <div class="amb-cert-brand">{LOGO}{both("Mon Mela", "মনমেলা")}</div>
        <p class="amb-cert-k">{both("Certificate", "সার্টিফিকেট")}</p>
        <p class="amb-cert-title">{both("Founding Ambassador", "ফাউন্ডিং অ্যাম্বাসাডর")}</p>
        <p class="amb-cert-to">{both("awarded to", "প্রাপক")}</p>
        <p class="amb-cert-name">{both("Your name", "আপনার নাম")}</p>
        <p class="amb-cert-college">{both("Your college", "আপনার কলেজ")}</p>
        <div class="amb-cert-foot">
          <span class="amb-cert-sign"><svg viewBox="0 0 120 34"><path d="M4 26c10-14 18-20 22-16s-8 16-2 16 14-20 20-18-4 14 2 14 10-10 16-12 6 8 12 6 10-6 18-8 14 2 22-2"/></svg>
            {both("Founder, Mon Mela", "প্রতিষ্ঠাতা, মনমেলা")}</span>
          <span class="amb-cert-seal">{icon("award")}</span>
        </div>
      </div>
      <span class="amb-badge">{both("🌱 Founding member", "🌱 ফাউন্ডিং মেম্বার")}</span>
    </div>"""

    main = f"""  <section class="steps" aria-labelledby="do">
    <h2 id="do">{both("What you'll do", "আপনার কাজ")}</h2>
    {steps}
  </section>
  <section class="perks amb-rewards" aria-labelledby="get">
    <h2 id="get">{both("What you get", "আপনি যা পাবেন")}</h2>
    <ol class="amb-ladder">{ladder_html}</ol>
  </section>
  <section class="fit">
    <div><h2>{both("Who can apply", "কারা আবেদন করতে পারেন")}</h2>{who}</div>
    <div><h2>{both("Good to know", "জেনে রাখুন")}</h2>{know}</div>
  </section>
  <section class="cta-band">
    {festoon()}
    <h2>{both("Your campus, your adda", "আপনার ক্যাম্পাস, আপনার আড্ডা")}</h2>
    <p>{both("Every college can have ambassadors. Apply in a minute and start this week.",
             "প্রতিটা কলেজেই অ্যাম্বাসাডর হতে পারে। এক মিনিটে আবেদন করুন, এই সপ্তাহেই শুরু করুন।")}</p>
    <div class="actions">{apply_btn}</div>
    <p class="amb-note">{how_to_apply}</p>
    <p class="amb-note">{share}</p>
  </section>"""

    join_page("ambassador.html", "ambassador",
              ("Campus Ambassador programme | Mon Mela", "ক্যাম্পাস অ্যাম্বাসাডর প্রোগ্রাম | মনমেলা"),
              "Become a Founding Ambassador of Mon Mela: share the app at your college, about 10 minutes a week, "
              "and get a certificate, a badge and free premium for life.",
              ("Bring adda back to your campus", "ক্যাম্পাসে আবার আড্ডা জমান",
               "Become a Founding Ambassador of Mon Mela. Share the app with your college in about 10 minutes a week, "
               "and get a certificate for your CV, a badge on your profile and free premium for life.",
               "মনমেলার ফাউন্ডিং অ্যাম্বাসাডর হোন। সপ্তাহে মোটে ১০ মিনিটে কলেজের সবার সঙ্গে অ্যাপটা শেয়ার করুন, "
               "আর পান CV-র জন্য সার্টিফিকেট, প্রোফাইলে ব্যাজ আর আজীবন ফ্রি প্রিমিয়াম।",
               apply_btn,
               ("An unpaid 30-day volunteer role for college students aged 18 and over.",
                "১৮ বা তার বেশি বয়সী কলেজ পড়ুয়াদের জন্য ৩০ দিনের অবৈতনিক স্বেচ্ছাসেবী ভূমিকা।")),
              cert,
              main)


def partners():
    """monmela.in/partners: cafes, sports venues, college fests and communities that host our addas
    (tried here first, then moved to monmela.in)."""
    href, target = form_link("partner",
                             "Name of your place or group:\nType (cafe, restaurant, sports venue, fest, club, community):\n"
                             "Area:\nContact person:\nPhone:\nQuiet days and hours:\nA perk you could offer groups:\n")
    interest = both("I'm interested", "আমি আগ্রহী")
    interest_btn = lambda cls: f'<a class="btn {cls}" href="{href}"{target}>{interest}</a>'
    mail_btn = f'<a class="btn btn-ghost" href="mailto:{EMAIL}">{both("Write to us", "আমাদের লিখুন")}</a>'

    kinds = [
        ("cup", "Cafes and restaurants", "ক্যাফে আর রেস্তোরাঁ",
         "Groups on slow weekday evenings, and a mention on our Instagram",
         "সপ্তাহের ফাঁকা সন্ধেয় দল, আর আমাদের Instagram-এ উল্লেখ",
         "A table you can keep for a group, and a small perk, like a free cha refill",
         "একটা দলের জন্য একটা টেবিল, আর ছোট একটা সুবিধা, যেমন আরেক কাপ চা ফ্রি"),
        ("ball", "Sports venues", "খেলার জায়গা",
         "Players for empty off-peak slots at your turf, court or club",
         "আপনার টার্ফ, কোর্ট বা ক্লাবের ফাঁকা স্লটে খেলোয়াড়",
         "A group rate in those slots", "সেই স্লটে দলের জন্য কম দাম"),
        ("fest", "College fests and clubs", "কলেজ ফেস্ট আর ক্লাব",
         "An ice-breaker corner where students meet new people, and help with promotion",
         "নতুন মানুষের সঙ্গে আলাপের একটা কর্নার, আর প্রচারে সাহায্য",
         "A small space at your event, and our name on your posters",
         "অনুষ্ঠানে একটু জায়গা, আর পোস্টারে আমাদের নাম"),
        ("book", "Communities", "কমিউনিটি",
         "Book clubs, running groups, quiz clubs: an easy way to bring new members to your meetups",
         "বইয়ের ক্লাব, দৌড়ের দল, কুইজ ক্লাব: আপনার মিটআপে নতুন সদস্য আনার সহজ উপায়",
         "One open Mon Mela meetup a month", "মাসে একটা সবার জন্য খোলা মনমেলা মিটআপ"),
    ]
    cards = "".join(f"""<li>{icon(i)}<h3>{both(t_en, t_bn)}</h3>
      <dl><dt>{both("You get", "আপনি পাবেন")}</dt><dd>{both(g_en, g_bn)}</dd>
      <dt>{both("We ask", "আমরা চাই")}</dt><dd>{both(a_en, a_bn)}</dd></dl></li>"""
                    for i, t_en, t_bn, g_en, g_bn, a_en, a_bn in kinds)

    steps = steps_list([
        ("Tell us about your place", "আপনার জায়গার কথা বলুন",
         "Your quiet days and hours, and what you can offer a group.",
         "কোন দিন আর কখন ফাঁকা থাকে, আর একটা দলকে কী দিতে পারেন।"),
        ("We point hosts to you", "আয়োজকদের আপনার কাছে পাঠাই",
         "When members plan an adda nearby, we suggest your place.",
         "কাছাকাছি কেউ আড্ডার পরিকল্পনা করলে আমরা আপনার জায়গার কথা বলি।"),
        ("Groups arrive", "দল আসে",
         "Small groups of photo-verified members come in, and with your permission we share the best moments on Instagram.",
         "ছবি-যাচাই করা সদস্যদের ছোট দল আসে, আর আপনার অনুমতি নিয়ে সেরা মুহূর্তগুলো আমরা Instagram-এ দিই।"),
    ])

    main = f"""  <section class="partner-kinds" aria-labelledby="who">
    <h2 id="who">{both("Who we work with", "কাদের সঙ্গে কাজ করি")}</h2>
    <ul>{cards}</ul>
  </section>
  <section class="steps" aria-labelledby="how">
    <h2 id="how">{both("How it works", "কীভাবে হয়")}</h2>
    {steps}
  </section>
  <section class="cta-band">
    {festoon()}
    <h2>{both("Let's talk", "চলুন কথা বলি")}</h2>
    <p>{both("Fill in a short form or write to us, and we'll get back to you within two days.",
             "একটা ছোট ফর্ম ভরুন বা আমাদের লিখুন, দু'দিনের মধ্যে উত্তর দেব।")}</p>
    <div class="actions">{interest_btn("btn-primary btn-big")}{mail_btn}</div>
  </section>"""

    join_page("partners.html", "partners",
              ("Partner with Mon Mela", "মনমেলার পার্টনার হোন"),
              "Cafes, sports venues, college fests and communities: host small Mon Mela meetups and welcome new groups.",
              ("Host addas with us", "আমাদের সঙ্গে আড্ডা জমান",
               "Mon Mela brings small, friendly groups of 3 to 10 people together at real places. "
               "Welcome them in your quiet hours, and we'll help them find you.",
               "মনমেলা ৩ থেকে ১০ জনের ছোট, বন্ধুত্বপূর্ণ দলকে আসল জায়গায় একসঙ্গে আনে। "
               "আপনার ফাঁকা সময়ে তাঁদের স্বাগত জানান, আর আমরা তাঁদের আপনার কাছে পৌঁছে দেব।",
               interest_btn("btn-primary btn-big"),
               ("No fees and no contracts. It starts with a conversation.",
                "কোনো ফি নেই, কোনো চুক্তি নেই। শুরুটা শুধু একটু কথা দিয়ে।")),
              adda_card("back", "Badminton and adda, Salt Lake", "ব্যাডমিন্টন আর আড্ডা, সল্টলেক",
                        "Sunday, 7 am", "রবিবার, সকাল ৭টা", 3, 4, full=False)
              + adda_card("front", "Board games and cha, a cafe near you", "বোর্ড গেম আর চা, কাছের ক্যাফেতে",
                          "Thursday, 6:30 pm", "বৃহস্পতিবার, সন্ধে ৬:৩০", 4, 6,
                          tag=("Partner cafe", "পার্টনার ক্যাফে")),
              main)


def card_picture(story_file):
    """A join card's picture: our own photo img/join-<n>.webp when it's there (n = the story picture's
    number), otherwise the home page story picture."""
    own = story_file.replace("story-", "join-")
    return own if (ROOT / own).exists() else story_file


def join_hub():
    """monmela.in/join: every way to be part of Mon Mela, one card each. Linked from the header
    and footer ("Join us"). Tried here first, then moved to monmela.in."""
    roles = [
        ("cap", "img/join-4.webp", "Campus ambassador", "ক্যাম্পাস অ্যাম্বাসাডর",
         "College students who want to start addas on their campus.",
         "যে কলেজ পড়ুয়ারা নিজের ক্যাম্পাসে আড্ডা শুরু করতে চান।", "ambassador.html", None),
        ("cup", "img/story-3.webp", "Venue or event partner", "জায়গা বা অনুষ্ঠানের পার্টনার",
         "Cafes, restaurants, sports venues and college fests that welcome our groups.",
         "ক্যাফে, রেস্তোরাঁ, খেলার জায়গা আর কলেজ ফেস্ট, যাঁরা আমাদের দলকে স্বাগত জানান।", "partners.html", None),
        ("star", "img/story-2.webp", "Creator", "ক্রিয়েটর",
         "Bengali creators on Instagram, YouTube and meme pages.",
         "Instagram, YouTube আর মিম পেজের বাঙালি ক্রিয়েটর।", "creators.html", None),
        ("people", "img/join-5.webp", "Adda host", "আড্ডার হোস্ট",
         "Club leads, group admins and hobby groups who bring people together.",
         "ক্লাবের দায়িত্বে থাকা মানুষ, গ্রুপ অ্যাডমিন আর শখের দল, যাঁরা মানুষকে একসঙ্গে আনেন।", "host.html", None),
    ]
    # Picture cards: the picture fills the card, a dusk shade rises from the bottom under the words,
    # the icon sits in a white disc top left. The pictures are decorative (alt=""): the words say it all.
    cards = "".join(
        f"""<li><a class="role" href="{link}"{tgt or ""}>
      <img src="{asset(card_picture(img))}" alt="" loading="lazy">
      {icon(i)}<span class="role-text"><h3>{both(t_en, t_bn)}</h3><p>{both(d_en, d_bn)}</p></span></a></li>"""
        for i, img, t_en, t_bn, d_en, d_bn, link, tgt in roles)
    main = f"""  <section class="roles" aria-labelledby="ways">
    <h2 id="ways">{both("Choose your way in", "কীভাবে যুক্ত হবেন, বেছে নিন")}</h2>
    <ul>{cards}</ul>
    <p class="roles-note">{both(
        f'Want to help some other way? Write to us at <a href="mailto:{EMAIL}">{EMAIL}</a>.',
        f'অন্যভাবে সাহায্য করতে চান? লিখুন <a href="mailto:{EMAIL}">{EMAIL}</a>-এ।')}</p>
  </section>"""
    join_page("join.html", "join",
              ("Join Mon Mela", "মনমেলায় যুক্ত হোন"),
              "Campus ambassadors, partner venues, creators and adda hosts: the ways to be part of Mon Mela.",
              ("Be part of Mon Mela", "মনমেলার অংশ হোন",
               "Mon Mela is being built by the people who use it. Start addas on your campus, welcome groups "
               "at your cafe, make content with us, or host your club's meetups.",
               "মনমেলা গড়ে উঠছে এর মানুষদের হাতেই। নিজের ক্যাম্পাসে আড্ডা শুরু করুন, আপনার ক্যাফেতে দলকে "
               "স্বাগত জানান, আমাদের সঙ্গে কনটেন্ট বানান, বা নিজের ক্লাবের মিটআপ বসান।",
               f'<a class="btn btn-primary btn-big" href="#ways">{both("See the ways to join", "যুক্ত হওয়ার উপায় দেখুন")}</a>',
               ("Free to join. Volunteer roles are unpaid.", "যুক্ত হতে টাকা লাগে না। স্বেচ্ছাসেবী ভূমিকাগুলো অবৈতনিক।")),
              adda_card("back", "Quiz night, Jadavpur", "কুইজ নাইট, যাদবপুর",
                        "Friday, 7 pm", "শুক্রবার, সন্ধে ৭টা", 5, 6, full=False)
              + adda_card("front", "Trek planning adda, Gariahat", "ট্রেকের পরিকল্পনা আড্ডা, গড়িয়াহাট",
                          "Sunday, 11 am", "রবিবার, সকাল ১১টা", 3, 6,
                          tag=("Founding host", "ফাউন্ডিং হোস্ট")),
              main)


def creators():
    """monmela.in/creators: Bengali creators join a list now; paid collaborations open after launch."""
    href, target = form_link("creator",
                             "Name:\nInstagram / YouTube / page link:\nFollowers:\nAverage views on your last 10 posts:\n"
                             "Share of your audience in West Bengal (from your insights):\nWhat you make content about:\n"
                             "Phone or e-mail:\n")
    apply_btn = f'<a class="btn btn-primary btn-big" href="{href}"{target}>{both("Join the creator list", "ক্রিয়েটর তালিকায় নাম দিন")}</a>'
    main = f"""  <section class="fit">
    <div><h2>{both("What we look for", "আমরা যা খুঁজি")}</h2>{bullet_list([
        ("Most of your audience lives in West Bengal", "আপনার দর্শকদের বেশিরভাগ পশ্চিমবঙ্গের"),
        ("You make content in Bengali or Benglish", "আপনি বাংলা বা বাংলা-ইংরেজি মিশিয়ে কনটেন্ট বানান"),
        ("Real views and comments matter more to us than follower count",
         "ফলোয়ার সংখ্যার চেয়ে আসল ভিউ আর কমেন্ট আমাদের কাছে বেশি দামি"),
        ("Friendly content that's fine for a general audience", "সবার দেখার মতো, বন্ধুত্বপূর্ণ কনটেন্ট"),
    ])}</div>
    <div><h2>{both("Good to know", "জেনে রাখুন")}</h2>{bullet_list([
        ("Paid work starts after the app's public launch. Before that, nothing is paid.",
         "টাকার কাজ শুরু হবে অ্যাপ সবার জন্য খোলার পর। তার আগে কোনো পেমেন্ট নেই।"),
        ("Every fee and date is agreed in writing before you post.", "পোস্টের আগে ফি আর তারিখ লিখিতভাবে ঠিক হয়।"),
        ("Every paid post is marked as a paid partnership, as Indian advertising rules require.",
         "ভারতের বিজ্ঞাপনের নিয়ম মেনে প্রতিটা টাকার পোস্টে পেইড পার্টনারশিপ লেখা থাকে।"),
        ("We never pay for followers, likes or fake engagement.", "ফলোয়ার, লাইক বা ভুয়ো এনগেজমেন্টের জন্য আমরা কখনও টাকা দিই না।"),
    ])}</div>
  </section>
  <section class="perks" aria-labelledby="get">
    <h2 id="get">{both("What you get", "আপনি যা পাবেন")}</h2>
    {icon_list([
        ("award", "Paid collaborations", "টাকার বিনিময়ে কাজ",
         "After launch, selected creators get a paid brief, usually a reel and stories.",
         "লঞ্চের পর বাছাই করা ক্রিয়েটররা টাকার বিনিময়ে কাজ পাবেন, সাধারণত একটা রিল আর কয়েকটা স্টোরি।"),
        ("spark", "Early access", "সবার আগে অ্যাপ",
         "Try the app before everyone else, and tell us what your audience would love.",
         "সবার আগে অ্যাপ চালান, আর বলুন আপনার দর্শকদের কী ভালো লাগবে।"),
        ("cup", "First invites to our addas", "আমাদের আড্ডায় প্রথম আমন্ত্রণ",
         "Come to our first meetups and events in Kolkata, and film them if you like.",
         "কলকাতায় আমাদের প্রথম মিটআপ আর অনুষ্ঠানে আসুন, চাইলে ভিডিও করুন।"),
        ("people", "Work that lasts", "লম্বা সম্পর্ক",
         "If your audience loves Mon Mela, we come back to you first.",
         "আপনার দর্শকদের মনমেলা ভালো লাগলে, পরের বারও আমরা আগে আপনার কাছেই আসব।"),
    ])}
  </section>
  <section class="steps" aria-labelledby="how">
    <h2 id="how">{both("How it works", "কীভাবে হয়")}</h2>
    {steps_list([
        ("Join the list", "তালিকায় নাম দিন",
         "Send us your page, followers, average views and how much of your audience is in West Bengal.",
         "আপনার পেজ, ফলোয়ার, গড় ভিউ আর দর্শকদের কতটা পশ্চিমবঙ্গে, তা আমাদের পাঠান।"),
        ("We look at your posts", "আমরা আপনার পোস্ট দেখি", "We reply within a week.", "এক সপ্তাহের মধ্যে উত্তর দিই।"),
        ("After launch, a brief", "লঞ্চের পর কাজের বিবরণ",
         "What to make, the fee and the date, agreed in writing.", "কী বানাবেন, ফি আর তারিখ, লিখিতভাবে ঠিক হয়।"),
        ("You post", "আপনি পোস্ট করেন", "Marked as a paid partnership, with a link to the app.",
         "পেইড পার্টনারশিপ লেখা, সঙ্গে অ্যাপের লিংক।"),
    ])}
  </section>
  <section class="cta-band">
    {festoon()}
    <h2>{both("Make your audience's next adda", "আপনার দর্শকদের পরের আড্ডা জমান")}</h2>
    <p>{both("It takes two minutes to join the list.", "তালিকায় নাম দিতে দু'মিনিট লাগে।")}</p>
    <div class="actions">{apply_btn}</div>
  </section>"""
    join_page("creators.html", "creators",
              ("Creators | Mon Mela", "ক্রিয়েটর | মনমেলা"),
              "Bengali creators: join the Mon Mela creator list now. Paid collaborations open after the public launch.",
              ("Create with Mon Mela", "মনমেলার সঙ্গে কনটেন্ট বানান",
               "We're looking for Bengali creators whose followers love adda, food, books, football and their city. "
               "Join our creator list now. Paid collaborations open after the public launch.",
               "আমরা এমন বাঙালি ক্রিয়েটর খুঁজছি যাঁদের দর্শকেরা আড্ডা, খাওয়াদাওয়া, বই, ফুটবল আর নিজের শহর ভালোবাসেন। "
               "এখনই ক্রিয়েটর তালিকায় নাম দিন। টাকার কাজ শুরু হবে অ্যাপ সবার জন্য খোলার পর।",
               apply_btn,
               ("Instagram, YouTube, meme pages and blogs. Every size is welcome.",
                "Instagram, YouTube, মিম পেজ আর ব্লগ। ছোট-বড় সবাইকে স্বাগত।")),
              adda_card("back", "Phuchka crawl, Vivekananda Park", "ফুচকা অভিযান, বিবেকানন্দ পার্ক",
                        "Saturday, 6 pm", "শনিবার, সন্ধে ৬টা", 4, 6, full=False)
              + adda_card("front", "Creators' adda, College Street", "ক্রিয়েটরদের আড্ডা, কলেজ স্ট্রিট",
                          "Sunday, 4 pm", "রবিবার, বিকেল ৪টে", 4, 6,
                          tag=("Creator meetup", "ক্রিয়েটর মিটআপ")),
              main)


def host():
    """monmela.in/host: club leads, group admins and hobby groups become Founding Hosts of Adda Tables."""
    href, target = form_link("host",
                             "Name:\nYour club, group or community (with a link if it has one):\nWhat kind of meetups you run:\n"
                             "Area:\nHow many people usually come:\nPhone or e-mail:\n")
    apply_btn = f'<a class="btn btn-primary btn-big" href="{href}"{target}>{both("Become a Founding Host", "ফাউন্ডিং হোস্ট হোন")}</a>'
    main = f"""  <section class="perks" aria-labelledby="tools">
    <h2 id="tools">{both("What the app does for you", "অ্যাপ আপনার জন্য যা করে")}</h2>
    {icon_list([
        ("people", "You choose who joins", "কে আসবেন, আপনি ঠিক করেন",
         "People ask for a seat, and you say yes or no. You set the number of seats.",
         "মানুষ জায়গা চান, আপনি হ্যাঁ বা না বলেন। কতগুলো জায়গা, তাও আপনি ঠিক করেন।"),
        ("pin", "The exact spot stays private", "ঠিক জায়গা গোপন থাকে",
         "Only the people you accept see where you're meeting.", "শুধু যাঁদের আপনি নেন, তাঁরাই জানেন কোথায় দেখা হবে।"),
        ("badge", "Women-only and verified-only tables", "শুধু মহিলাদের আর শুধু যাচাই করা সদস্যদের টেবিল",
         "Hosts are photo verified, and you can open a table to women only or verified members only.",
         "হোস্টরা ছবি-যাচাই করা, আর আপনি টেবিল শুধু মহিলাদের বা শুধু যাচাই করা সদস্যদের জন্য খুলতে পারেন।"),
        ("chat", "A group chat for every adda", "প্রতিটা আড্ডার গ্রুপ চ্যাট",
         "It opens for the people at your table, without sharing phone numbers.",
         "টেবিলের মানুষদের জন্য খোলে, কারও ফোন নম্বর না দিয়েই।"),
    ])}
  </section>
  <section class="fit">
    <div><h2>{both("Who it's for", "কাদের জন্য")}</h2>{bullet_list([
        ("Club and society leads in colleges", "কলেজের ক্লাব আর সোসাইটির দায়িত্বে থাকা মানুষ"),
        ("Admins of local Facebook and WhatsApp groups", "পাড়ার বা শহরের Facebook আর WhatsApp গ্রুপের অ্যাডমিন"),
        ("Hobby groups: trekking, photography, books, music, board games, running",
         "শখের দল: ট্রেকিং, ফটোগ্রাফি, বই, গান, বোর্ড গেম, দৌড়"),
        ("Anyone who loves bringing people together, 18 or older",
         "মানুষকে একসঙ্গে আনতে ভালোবাসেন এমন যে কেউ, বয়স ১৮ বা তার বেশি"),
    ])}</div>
    <div><h2>{both("What we ask", "আমরা যা চাই")}</h2>{bullet_list([
        ("Host at least 2 addas in the first month after launch", "লঞ্চের পর প্রথম মাসে অন্তত ২টো আড্ডা বসান"),
        ("Meet in public places only: cafes, parks, sports grounds", "দেখা শুধু সবার জন্য খোলা জায়গায়: ক্যাফে, পার্ক, খেলার মাঠ"),
        ("No selling, recruiting or paid entry at addas", "আড্ডায় কিছু বিক্রি, লোক টানা বা টাকা নিয়ে ঢোকানো চলবে না"),
        ("Tell us what works and what doesn't", "কী ভালো চলছে আর কী নয়, আমাদের জানান"),
    ])}</div>
  </section>
  <section class="perks paper" aria-labelledby="get">
    <h2 id="get">{both("As a Founding Host", "ফাউন্ডিং হোস্ট হিসেবে")}</h2>
    {icon_list([
        ("spark", "Try it before launch", "লঞ্চের আগেই চালান",
         "We add you to the test, so your first tables are ready on day one.",
         "আমরা আপনাকে টেস্টে যোগ করব, যাতে প্রথম দিনেই আপনার টেবিল তৈরি থাকে।"),
        ("star", "Get featured", "আমাদের পেজে আপনি", "We introduce you and your group on our Instagram.",
         "আমাদের Instagram-এ আপনাকে আর আপনার দলকে পরিচয় করিয়ে দিই।"),
        ("chat", "A direct line to us", "সরাসরি আমাদের সঙ্গে কথা", "Ask for the features your group needs, and we listen.",
         "আপনার দলের যা দরকার, সেই ফিচার চান, আমরা শুনি।"),
        ("award", "Free premium for life", "সারাজীবন বিনামূল্যে প্রিমিয়াম", "Whatever premium features come later, you never pay.",
         "পরে যে প্রিমিয়াম ফিচারই আসুক, আপনাকে টাকা দিতে হবে না।"),
    ])}
  </section>
  <section class="cta-band">
    {festoon()}
    <h2>{both("Bring your people along", "আপনার মানুষদের সঙ্গে নিয়ে আসুন")}</h2>
    <p>{both("We're picking our first hosts in Kolkata and around West Bengal.",
             "কলকাতা আর পশ্চিমবঙ্গ জুড়ে আমরা প্রথম হোস্টদের বেছে নিচ্ছি।")}</p>
    <div class="actions">{apply_btn}</div>
  </section>"""
    join_page("host.html", "host",
              ("Host an adda | Mon Mela", "আড্ডা বসান | মনমেলা"),
              "Club leads, group admins and hobby groups: become a Founding Host and run your meetups as Adda Tables.",
              ("Host addas your way", "নিজের মতো আড্ডা বসান",
               "Run a book club, a trekking group, a board-game night or a local community? Bring it to Mon Mela "
               "as a Founding Host, and fill your meetups with people who share your interests.",
               "বইয়ের ক্লাব, ট্রেকিংয়ের দল, বোর্ড গেমের সন্ধে বা পাড়ার কোনো কমিউনিটি চালান? ফাউন্ডিং হোস্ট হয়ে "
               "মনমেলায় নিয়ে আসুন, আর একই শখের মানুষে ভরিয়ে তুলুন আপনার মিটআপ।",
               apply_btn,
               ("For club leads, group admins and anyone who brings people together. 18+ only.",
                "ক্লাবের দায়িত্বে থাকা মানুষ, গ্রুপ অ্যাডমিন আর যাঁরা মানুষকে একসঙ্গে আনেন, তাঁদের জন্য। শুধু ১৮+।")),
              adda_card("back", "Book club, College Street", "বইয়ের ক্লাব, কলেজ স্ট্রিট",
                        "Sunday, 11 am", "রবিবার, সকাল ১১টা", 4, 8, full=False)
              + adda_card("front", "Board-game night, Salt Lake", "বোর্ড গেমের সন্ধে, সল্টলেক",
                          "Saturday, 7 pm", "শনিবার, সন্ধে ৭টা", 5, 8,
                          tag=("Founding host", "ফাউন্ডিং হোস্ট")),
              main)


(ROOT / "img" / "alpana.svg").write_text(alpana_tile(), encoding="utf-8")
home_sage() if HOME_DESIGN == "sage" else home()
download()
page("privacy.html", "Privacy Policy", "প্রাইভেসি পলিসি",
     f"Last updated: {UPDATED_EN}", f"সর্বশেষ আপডেট: {UPDATED_BN}",
     load("privacy.en.html"), load("privacy.bn.html"))
page("terms.html", "Terms of Use", "ব্যবহারের শর্তাবলি",
     f"Last updated: {UPDATED_EN}", f"সর্বশেষ আপডেট: {UPDATED_BN}",
     load("terms.en.html"), load("terms.bn.html"))
page("delete-account.html", "Delete your account", "অ্যাকাউন্ট মুছে ফেলুন",
     "How to delete your Mon Mela account and data", "মনমেলা অ্যাকাউন্ট ও তথ্য কীভাবে মুছবেন",
     load("delete.en.html"), load("delete.bn.html"))
page("child-safety.html", "Child Safety Standards", "শিশু সুরক্ষা নীতি",
     f"Last updated: {UPDATED_EN}", f"সর্বশেষ আপডেট: {UPDATED_BN}",
     load("child.en.html"), load("child.bn.html"))
help_page()
contact_page()
adda()
ludo()
get_link()
join_hub()
ambassador()
partners()
creators()
host()
assetlinks()
sitemap()
print("built")
