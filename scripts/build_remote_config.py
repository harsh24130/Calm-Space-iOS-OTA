#!/usr/bin/env python3
"""Validate Calm Space GitHub OTA config and build GitHub Pages site.

The published config is public. It must contain only design/settings,
never passwords, secret keys, tokens, or personal data.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

MAX_BYTES = 128 * 1024
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
SECRET_PATTERNS = [
    re.compile(r"service[_-]?role", re.I),
    re.compile(r"\bsbp_[A-Za-z0-9_-]{10,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b(password|secret|token|api[_-]?key)\s*[:=]\s*\S+", re.I),
    re.compile(r"\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\."),
]

ALLOWED_ICONS = {
    "house", "house.fill", "person.2", "person.2.fill", "person.3",
    "person.3.fill", "chart.bar", "chart.bar.fill", "gearshape",
    "gearshape.fill", "calendar", "message", "message.fill",
    "lifepreserver", "lifepreserver.fill", "shield", "shield.fill",
    "heart", "heart.fill", "leaf", "leaf.fill", "sparkles", "bell",
    "bell.fill", "book.closed", "book.closed.fill", "books.vertical",
    "books.vertical.fill", "paintpalette", "paintpalette.fill", "wind",
    "moon", "moon.fill", "moon.stars", "sun.max", "sun.max.fill",
    "person", "person.fill", "person.crop.circle",
    "person.crop.circle.fill", "timer", "hand.raised", "figure.walk",
    "pencil.and.outline", "music.note", "exclamationmark.triangle",
    "exclamationmark.triangle.fill", "megaphone", "megaphone.fill",
    "link", "globe", "questionmark.circle", "doc.text", "lock.shield",
    "arrow.right", "play.fill", "pause.fill", "eye", "ear",
    "checkmark.circle", "checkmark.circle.fill", "star", "star.fill",
    "flame", "flame.fill", "square.and.pencil", "photo",
    "square.and.arrow.up", "paintbrush", "circle", "square",
    "triangle", "line.diagonal", "eraser", "arrow.down.circle",
    "wrench.and.screwdriver",
}

THEME_KEYS = {
    "bg", "ink", "sub", "accent", "lavender", "blush", "blushInk",
    "indigoTint", "indigoInk", "amberBg", "amberInk", "peach", "mint",
    "mintInk", "rose", "card", "flame", "breathMid", "chevron",
    "pageTint", "deepInk", "linkViolet", "mutedSoft", "success",
    "successInk", "infoBlue", "pinkAccent", "bgPink", "bgLavender",
    "bgLilac", "bgBlue", "bgPale", "pastelTray", "moodTints",
    "moodInks", "moodNames",
}

DESIGN_RANGES = {
    "fontScale": (0.85, 1.25), "greetingFontSize": (28, 52),
    "heroFontSize": (20, 36), "sectionFontSize": (15, 26),
    "tileFontSize": (15, 26), "ledeFontSize": (12, 20),
    "ctaFontSize": (12, 20), "subFontSize": (10, 17),
    "chipFontSize": (10, 17), "tabFontSize": (9, 15),
    "cardRadiusScale": (0.4, 1.8), "spacingScale": (0.7, 1.5),
    "screenPadding": (10, 28), "sectionSpacing": (8, 32),
    "shadowOpacity": (0, 0.25), "shadowRadius": (0, 30),
    "cardOpacity": (0.45, 1), "borderOpacity": (0, 0.35),
    "borderWidth": (0, 3), "ambientOpacity": (0, 1),
    "tabBarHeight": (56, 82), "tabBarHorizontalPadding": (6, 28),
    "tabBarBottomPadding": (0, 24), "tabIconSize": (17, 28),
    "tabBarOpacity": (0.35, 1), "tabLensOpacity": (0.25, 1),
    "buttonHeight": (44, 68), "buttonRadius": (8, 34),
    "fieldHeight": (44, 68), "fieldRadius": (8, 30),
    "tileMinHeight": (96, 170), "tileIconSize": (34, 60),
    "logoSize": (32, 72), "pressScale": (0.9, 1),
    "pressOpacity": (0.55, 1), "animationDuration": (0, 0.6),
}
DESIGN_BOOLS = {"ambientEnabled", "showTabLabels", "hapticsEnabled"}

HOME_IDS = {
    "mood", "affirmation", "breathing", "duo", "grid", "quick_links",
    "announcements", "notifications", "sos",
}
TOOLKIT_IDS = {
    "breathing", "focus", "grounding", "movement", "mandala", "doodle",
    "playlists", "journal", "gratitude",
}
SUPPORT_IDS = {
    "messages", "bookings", "library", "emergency", "help",
    "notifications",
}
TAB_IDS = {
    "student": {"home", "community", "stats", "settings"},
    "peer": {"panel", "clients", "schedule", "settings"},
    "expert": {"home", "sessions", "clients", "settings"},
    "admin": {"home", "messages", "support", "moderation", "settings"},
}
FEATURES = {
    "community", "announcements", "notifications", "breathing",
    "reflect_create", "your_space", "toolkit", "library", "booking",
    "journal", "chat", "support", "stats", "avatar", "mandala",
    "doodle", "focus", "movement", "playlists", "gratitude",
    "grounding", "mood_checkin", "streak", "messages", "experts",
    "peers", "help", "learning",
}
TEXT_KEYS = {
    "app_name", "auth_welcome_subtitle", "auth_login_button",
    "auth_create_account", "auth_help_signing_in", "auth_terms",
    "auth_privacy", "toolkit_title", "toolkit_subtitle", "support_title",
    "support_subtitle", "support_directory_title",
    "support_more_help_title", "support_experts_label",
    "support_peers_label", "support_empty_experts",
    "support_empty_peers", "library_title", "library_subtitle",
    "library_empty", "journal_title", "journal_subtitle",
    "journal_empty", "journal_write_button", "gratitude_title",
    "gratitude_subtitle", "gratitude_empty", "breathing_title",
    "announcements_title", "announcements_subtitle",
    "announcements_empty", "notifications_title", "focus_title",
    "focus_subtitle", "grounding_title", "grounding_subtitle",
    "doodle_title", "doodle_subtitle", "avatar_title",
    "maintenance_title", "maintenance_message", "update_title",
    "update_button",
}
LINK_KEYS = {"support_url", "help_url", "privacy_url", "terms_url", "website_url"}
BREATHING_IDS = {"box", "star", "circle", "orb"}
ROLES = {"student", "peer", "expert", "admin"}
# Per-profile override sections. Jo section yahan nahi hai woh
# jaan-bujh kar global hai: enabled (kill switch), schemaVersion,
# revision/commit/publishedAt (workflow), update/force-update
# (poori app ka build gate). limits ke andar polling/cache bhi
# global hain (neeche GLOBAL_ONLY_LIMITS) kyunki woh login se pehle
# aur role pata chalne se pehle chalte hain.
OVERRIDE_SECTIONS = {
    "theme", "design", "home", "tabs", "features", "toolkit",
    "support", "content", "breathing", "limits", "banner",
    "maintenance",
}
GLOBAL_ONLY_LIMITS = {"pollingIntervalSeconds", "cacheTTLHours"}


class ConfigError(ValueError):
    pass


def fail(message: str) -> None:
    raise ConfigError(message)


def is_bool(value) -> bool:
    return isinstance(value, bool)


def is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def check_keys(obj, allowed, path):
    if not isinstance(obj, dict):
        fail(f"{path} must be an object")
    unknown = set(obj) - set(allowed)
    if unknown:
        fail(f"{path} has unknown keys: {sorted(unknown)}")


def check_string(value, path, max_len, allow_empty=True):
    if value is None:
        return
    if not isinstance(value, str):
        fail(f"{path} must be a string")
    if len(value) > max_len:
        fail(f"{path} is longer than {max_len} characters")
    if not allow_empty and not value.strip():
        fail(f"{path} must not be empty")


def check_https(value, path, allow_empty=True):
    if value is None or (allow_empty and value == ""):
        return
    check_string(value, path, 500, allow_empty=False)
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        fail(f"{path} must be an HTTPS URL")


def check_icon(value, path):
    if value is None:
        return
    if value not in ALLOWED_ICONS:
        fail(f"{path} is not an allowlisted SF Symbol: {value!r}")


def scan_secrets(value, path="config"):
    if isinstance(value, str):
        for pattern in SECRET_PATTERNS:
            if pattern.search(value):
                fail(f"{path} looks like a secret/token; public OTA config me secret kabhi mat rakho")
    elif isinstance(value, dict):
        for key, item in value.items():
            scan_secrets(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            scan_secrets(item, f"{path}[{index}]")


def validate_items(items, allowed_ids, path, protected=(), fields=None):
    if not isinstance(items, list):
        fail(f"{path} must be a list")
    seen = set()
    for index, item in enumerate(items):
        item_path = f"{path}[{index}]"
        check_keys(item, fields or {"id", "visible", "title", "subtitle", "icon"}, item_path)
        item_id = item.get("id")
        if item_id not in allowed_ids:
            fail(f"{item_path}.id is unknown: {item_id!r}")
        if item_id in seen:
            fail(f"{path} has duplicate id: {item_id}")
        seen.add(item_id)
        if "visible" in item and not is_bool(item["visible"]):
            fail(f"{item_path}.visible must be true/false")
        if item_id in protected and item.get("visible") is False:
            fail(f"{item_path} ({item_id}) remotely hide nahi ho sakta")
        check_string(item.get("title"), f"{item_path}.title", 60)
        check_string(item.get("subtitle"), f"{item_path}.subtitle", 120)
        check_icon(item.get("icon"), f"{item_path}.icon")
        check_https(item.get("url"), f"{item_path}.url")


def validate_string_list(values, path, max_items, max_len, exact=None):
    if values is None:
        return
    if not isinstance(values, list) or not values:
        fail(f"{path} must be a non-empty list")
    if len(values) > max_items:
        fail(f"{path} has more than {max_items} items")
    if exact is not None and len(values) != exact:
        fail(f"{path} must have exactly {exact} items")
    for index, value in enumerate(values):
        check_string(value, f"{path}[{index}]", max_len, allow_empty=False)


def deep_merge(base, override):
    """Objects deep-merge, arrays/scalars replace. Inputs badle nahi jate."""
    if isinstance(base, dict) and isinstance(override, dict):
        merged = copy.deepcopy(base)
        for key, value in override.items():
            merged[key] = deep_merge(merged[key], value) if key in merged \
                else copy.deepcopy(value)
        return merged
    return copy.deepcopy(override)


def effective_config(config: dict, role: str) -> dict:
    """Ek profile ka effective config: global base + usi role ka override.

    Dusri profile ka override yahan kabhi nahi ghusta, isliye ek
    profile ka change dusri profile ko chhu hi nahi sakta.
    """
    if role not in ROLES:
        fail(f"unknown role: {role!r}")
    base = {key: copy.deepcopy(value) for key, value in config.items()
            if key != "roleOverrides"}
    override = (config.get("roleOverrides") or {}).get(role) or {}
    for section, value in override.items():
        if section == "tabs":
            # Override me tabs sirf is role ki list hai; base me
            # tabs role-wise object hai.
            tabs = base.setdefault("tabs", {})
            if not isinstance(tabs, dict):
                fail("tabs must be an object")
            tabs[role] = copy.deepcopy(value)
        else:
            base[section] = deep_merge(base.get(section), value) \
                if section in base else copy.deepcopy(value)
    return base


def validate_role_overrides(config: dict) -> None:
    overrides = config.get("roleOverrides")
    if overrides is None:
        return
    if not isinstance(overrides, dict):
        fail("roleOverrides must be an object")
    unknown_roles = set(overrides) - ROLES
    if unknown_roles:
        fail(f"roleOverrides has unknown roles: {sorted(unknown_roles)}")
    for role, override in overrides.items():
        path = f"roleOverrides.{role}"
        if not isinstance(override, dict):
            fail(f"{path} must be an object")
        unknown = set(override) - OVERRIDE_SECTIONS
        if unknown:
            fail(f"{path} me ye sections per-profile nahi ho sakti "
                 f"(global hain): {sorted(unknown)}")
        for section, value in override.items():
            if section == "tabs":
                if not isinstance(value, list):
                    fail(f"{path}.tabs must be a list (sirf {role} ke tabs)")
            elif not isinstance(value, dict):
                fail(f"{path}.{section} must be an object")
        limits = override.get("limits") or {}
        global_limits = set(limits) & GLOBAL_ONLY_LIMITS
        if global_limits:
            fail(f"{path}.limits me {sorted(global_limits)} global hai; "
                 "per-profile override me mat rakho")
        texts = (override.get("content") or {}).get("texts") or {}
        if isinstance(texts, dict):
            auth_keys = sorted(k for k in texts if k.startswith("auth_"))
            if auth_keys:
                fail(f"{path}.content.texts me {auth_keys} login screen ke "
                     "hain; role login ke baad pata chalta hai, isliye ye "
                     "sirf global content me rakho")
        # Override ko global base par merge karke poora effective
        # config wahi saare rules se validate karo jo global par
        # lagte hain (hex, icon, link, range, protected SOS/tabs,
        # unknown field). Isse override koi safety rule nahi tod sakta.
        try:
            validate_config(effective_config(config, role),
                            _check_overrides=False)
        except ConfigError as error:
            fail(f"{path} invalid hai: {error}")


def validate_config(config: dict, _check_overrides: bool = True) -> None:
    if not isinstance(config, dict):
        fail("config root must be an object")
    scan_secrets(config)
    check_keys(config, {
        "schemaVersion", "revision", "commit", "publishedAt", "enabled",
        "theme", "design", "home", "tabs", "features", "toolkit",
        "support", "content", "breathing", "limits", "banner",
        "maintenance", "update", "roleOverrides",
    }, "config")
    if _check_overrides:
        validate_role_overrides(config)
    if config.get("schemaVersion") != 1:
        fail("schemaVersion must be 1")
    if "revision" in config and (
        not isinstance(config["revision"], int)
        or isinstance(config["revision"], bool)
        or config["revision"] < 0
    ):
        fail("revision must be a non-negative integer (workflow publish par badlega)")
    if "enabled" in config and not is_bool(config["enabled"]):
        fail("enabled must be true/false")

    theme = config.get("theme", {})
    check_keys(theme, THEME_KEYS, "theme")
    for key, value in theme.items():
        if key in {"pastelTray", "moodTints", "moodInks"}:
            if not isinstance(value, list):
                fail(f"theme.{key} must be a list of hex colors")
            if key == "pastelTray" and not (4 <= len(value) <= 16):
                fail("theme.pastelTray must have 4-16 colors")
            if key != "pastelTray" and len(value) != 5:
                fail(f"theme.{key} must have exactly 5 colors")
            for index, color in enumerate(value):
                if not isinstance(color, str) or not HEX.match(color):
                    fail(f"theme.{key}[{index}] must be #RRGGBB")
        elif key == "moodNames":
            validate_string_list(value, "theme.moodNames", 5, 24, exact=5)
        elif value is not None and (not isinstance(value, str) or not HEX.match(value)):
            fail(f"theme.{key} must be #RRGGBB")

    design = config.get("design", {})
    check_keys(design, set(DESIGN_RANGES) | DESIGN_BOOLS, "design")
    for key, value in design.items():
        if key in DESIGN_BOOLS:
            if not is_bool(value):
                fail(f"design.{key} must be true/false")
        else:
            low, high = DESIGN_RANGES[key]
            if not is_number(value) or not (low <= value <= high):
                fail(f"design.{key} must be between {low} and {high}")

    home = config.get("home", {})
    if not isinstance(home, dict):
        fail("home must be an object")
    home_string_limits = {
        "greetingMorning": 40, "greetingAfternoon": 40,
        "greetingEvening": 40, "greetingNight": 40, "subtitle": 220,
        "moodTitle": 80, "moodPrompt": 160, "breathingTitle": 90,
        "breathingSubtitle": 100, "breathingCTA": 40,
        "reflectTitle": 40, "reflectSubtitle": 90, "createTitle": 40,
        "createSubtitle": 90, "yourSpaceTitle": 60, "toolkitTitle": 40,
        "toolkitSubtitle": 90, "calmSupportTitle": 40,
        "calmSupportSubtitle": 90, "libraryTitle": 40,
        "librarySubtitle": 90, "messagesTitle": 40,
        "messagesSubtitle": 90, "announcementsTitle": 60,
        "announcementsSeeAll": 30, "announcementsEmpty": 240,
        "notificationsTitle": 50, "notificationsSubtitle": 100,
        "sosTitle": 60, "sosSubtitle": 140, "affirmationTitle": 60,
        "quickLinksTitle": 60,
    }
    home_icons = {
        "breathingIcon", "reflectIcon", "createIcon", "toolkitIcon",
        "calmSupportIcon", "libraryIcon", "messagesIcon",
    }
    check_keys(home, {"sections", "showLogo", "showDate", "showStreak"}
               | set(home_string_limits) | home_icons, "home")
    validate_items(home.get("sections", []), HOME_IDS, "home.sections", protected={"sos"}, fields={"id", "visible"})
    for key in ("showLogo", "showDate", "showStreak"):
        if key in home and not is_bool(home[key]):
            fail(f"home.{key} must be true/false")
    for key, limit in home_string_limits.items():
        check_string(home.get(key), f"home.{key}", limit)
    for key in home_icons:
        check_icon(home.get(key), f"home.{key}")

    tabs = config.get("tabs", {})
    if not isinstance(tabs, dict):
        fail("tabs must be an object")
    unknown_roles = set(tabs) - set(TAB_IDS)
    if unknown_roles:
        fail(f"tabs has unknown roles: {sorted(unknown_roles)}")
    for role, items in tabs.items():
        if not isinstance(items, list):
            fail(f"tabs.{role} must be a list")
        seen = set()
        for index, item in enumerate(items):
            path = f"tabs.{role}[{index}]"
            check_keys(item, {"id", "title", "icon", "filledIcon", "visible"}, path)
            if item.get("id") not in TAB_IDS[role]:
                fail(f"{path}.id is unknown for {role}: {item.get('id')!r}")
            if item["id"] in seen:
                fail(f"tabs.{role} has duplicate id: {item['id']}")
            seen.add(item["id"])
            if item["id"] in {"home", "panel", "settings"} and item.get("visible") is False:
                fail(f"{path} ({item['id']}) remotely hide nahi ho sakta")
            if "visible" in item and not is_bool(item["visible"]):
                fail(f"{path}.visible must be true/false")
            check_string(item.get("title"), f"{path}.title", 24)
            check_icon(item.get("icon"), f"{path}.icon")
            check_icon(item.get("filledIcon"), f"{path}.filledIcon")

    features = config.get("features", {})
    if not isinstance(features, dict):
        fail("features must be an object")
    unknown_features = set(features) - FEATURES
    if unknown_features:
        fail(f"features has unknown keys: {sorted(unknown_features)}")
    for key, value in features.items():
        if not is_bool(value):
            fail(f"features.{key} must be true/false")

    toolkit = config.get("toolkit", {})
    check_keys(toolkit, {"items"}, "toolkit")
    validate_items(toolkit.get("items", []), TOOLKIT_IDS, "toolkit.items")

    support = config.get("support", {})
    check_keys(support, {"items"}, "support")
    validate_items(support.get("items", []), SUPPORT_IDS, "support.items",
                   protected={"emergency"})

    content = config.get("content", {})
    check_keys(content, {"texts", "links", "affirmations", "reflectPrompts",
                         "gratitudePrompts", "groundingPrompts", "quickLinks"},
               "content")
    texts = content.get("texts", {})
    if not isinstance(texts, dict):
        fail("content.texts must be an object")
    unknown_texts = set(texts) - TEXT_KEYS
    if unknown_texts:
        fail(f"content.texts has unknown keys: {sorted(unknown_texts)}")
    for key, value in texts.items():
        check_string(value, f"content.texts.{key}", 300)
    links = content.get("links", {})
    if not isinstance(links, dict):
        fail("content.links must be an object")
    unknown_links = set(links) - LINK_KEYS
    if unknown_links:
        fail(f"content.links has unknown keys: {sorted(unknown_links)}")
    for key, value in links.items():
        check_https(value, f"content.links.{key}")
    validate_string_list(content.get("affirmations"), "content.affirmations", 31, 180)
    validate_string_list(content.get("reflectPrompts"), "content.reflectPrompts", 31, 180)
    validate_string_list(content.get("gratitudePrompts"), "content.gratitudePrompts", 12, 140)
    validate_string_list(content.get("groundingPrompts"), "content.groundingPrompts", 5, 160, exact=5)
    quick_links = content.get("quickLinks", [])
    if not isinstance(quick_links, list) or len(quick_links) > 8:
        fail("content.quickLinks must be a list of at most 8 links")
    seen_links = set()
    for index, item in enumerate(quick_links):
        path = f"content.quickLinks[{index}]"
        check_keys(item, {"id", "visible", "title", "subtitle", "icon", "url"}, path)
        check_string(item.get("id"), f"{path}.id", 48, allow_empty=False)
        if item["id"] in seen_links:
            fail(f"content.quickLinks has duplicate id: {item['id']}")
        seen_links.add(item["id"])
        if "visible" in item and not is_bool(item["visible"]):
            fail(f"{path}.visible must be true/false")
        check_string(item.get("title"), f"{path}.title", 60, allow_empty=False)
        check_string(item.get("subtitle"), f"{path}.subtitle", 120)
        check_icon(item.get("icon"), f"{path}.icon")
        check_https(item.get("url"), f"{path}.url", allow_empty=False)

    breathing = config.get("breathing", {})
    check_keys(breathing, {"presets", "defaultPattern", "soundDefault",
                           "targetCycles", "tip"}, "breathing")
    presets = breathing.get("presets", [])
    if not isinstance(presets, list):
        fail("breathing.presets must be a list")
    seen_presets = set()
    visible_presets = []
    for index, preset in enumerate(presets):
        path = f"breathing.presets[{index}]"
        check_keys(preset, {"id", "visible", "label", "detail", "inhale",
                            "hold", "exhale", "holdAfterExhale"}, path)
        if preset.get("id") not in BREATHING_IDS:
            fail(f"{path}.id is unknown: {preset.get('id')!r}")
        if preset["id"] in seen_presets:
            fail(f"breathing.presets has duplicate id: {preset['id']}")
        seen_presets.add(preset["id"])
        if preset.get("visible", True):
            visible_presets.append(preset["id"])
        if "visible" in preset and not is_bool(preset["visible"]):
            fail(f"{path}.visible must be true/false")
        check_string(preset.get("label"), f"{path}.label", 32)
        check_string(preset.get("detail"), f"{path}.detail", 220)
        for key in ("inhale", "exhale"):
            if key in preset and (
                not isinstance(preset[key], int)
                or isinstance(preset[key], bool)
                or not (1 <= preset[key] <= 30)
            ):
                fail(f"{path}.{key} must be an integer between 1 and 30")
        for key in ("hold", "holdAfterExhale"):
            if key in preset and (
                not isinstance(preset[key], int)
                or isinstance(preset[key], bool)
                or not (0 <= preset[key] <= 30)
            ):
                fail(f"{path}.{key} must be an integer between 0 and 30")
    if presets and not visible_presets:
        fail("breathing.presets me kam se kam ek visible preset rakho")
    if breathing.get("defaultPattern") is not None and visible_presets \
            and breathing["defaultPattern"] not in visible_presets:
        fail("breathing.defaultPattern visible preset hona chahiye")
    if "soundDefault" in breathing and not is_bool(breathing["soundDefault"]):
        fail("breathing.soundDefault must be true/false")
    if "targetCycles" in breathing and (
        not isinstance(breathing["targetCycles"], int)
        or isinstance(breathing["targetCycles"], bool)
        or not (1 <= breathing["targetCycles"] <= 50)
    ):
        fail("breathing.targetCycles must be an integer between 1 and 50")
    check_string(breathing.get("tip"), "breathing.tip", 260)

    limits = config.get("limits", {})
    limit_ranges = {
        "pollingIntervalSeconds": (30, 3600), "cacheTTLHours": (1, 720),
        "bannerDismissHours": (1, 720), "announcementPreviewCount": (1, 10),
        "homeUnreadPollSeconds": (15, 600), "focusDefaultMinutes": (1, 180),
        "gratitudeInitialCount": (1, 5), "journalPreviewLines": (1, 12),
        "libraryPreviewCount": (5, 100),
    }
    check_keys(limits, set(limit_ranges) | {"focusPresetsMinutes"}, "limits")
    for key, (low, high) in limit_ranges.items():
        if key in limits and (
            not isinstance(limits[key], int)
            or isinstance(limits[key], bool)
            or not (low <= limits[key] <= high)
        ):
            fail(f"limits.{key} must be an integer between {low} and {high}")
    focus_presets = limits.get("focusPresetsMinutes")
    if focus_presets is not None:
        if not isinstance(focus_presets, list) or not focus_presets \
                or len(focus_presets) > 8:
            fail("limits.focusPresetsMinutes must be a list of 1-8 values")
        for value in focus_presets:
            if not isinstance(value, int) or isinstance(value, bool) \
                    or not (1 <= value <= 180):
                fail("limits.focusPresetsMinutes values must be integers between 1 and 180")
        if limits.get("focusDefaultMinutes") is not None \
                and limits["focusDefaultMinutes"] not in focus_presets:
            fail("limits.focusDefaultMinutes focusPresetsMinutes me hona chahiye")

    banner = config.get("banner")
    if banner is not None:
        check_keys(banner, {"id", "title", "message", "visible", "icon",
                            "actionTitle", "actionURL", "dismissible"}, "banner")
        check_string(banner.get("id"), "banner.id", 64)
        check_string(banner.get("title"), "banner.title", 80)
        check_string(banner.get("message"), "banner.message", 300)
        if "visible" in banner and not is_bool(banner["visible"]):
            fail("banner.visible must be true/false")
        if "dismissible" in banner and not is_bool(banner["dismissible"]):
            fail("banner.dismissible must be true/false")
        check_icon(banner.get("icon"), "banner.icon")
        check_string(banner.get("actionTitle"), "banner.actionTitle", 32)
        check_https(banner.get("actionURL"), "banner.actionURL")
        if banner.get("actionTitle") and not banner.get("actionURL"):
            fail("banner.actionTitle ke saath HTTPS actionURL bhi rakho")

    maintenance = config.get("maintenance")
    if maintenance is not None:
        check_keys(maintenance, {"enabled", "title", "message", "allowDismiss"},
                   "maintenance")
        for key in ("enabled", "allowDismiss"):
            if key in maintenance and not is_bool(maintenance[key]):
                fail(f"maintenance.{key} must be true/false")
        check_string(maintenance.get("title"), "maintenance.title", 80)
        check_string(maintenance.get("message"), "maintenance.message", 400)

    update = config.get("update")
    if update is not None:
        check_keys(update, {"minBuild", "title", "message", "buttonTitle",
                            "url", "dismissible", "force"}, "update")
        if update.get("minBuild") is not None and (
            not isinstance(update["minBuild"], int)
            or isinstance(update["minBuild"], bool)
            or not (1 <= update["minBuild"] <= 100000)
        ):
            fail("update.minBuild must be an integer between 1 and 100000")
        check_string(update.get("title"), "update.title", 80)
        check_string(update.get("message"), "update.message", 400)
        check_string(update.get("buttonTitle"), "update.buttonTitle", 32)
        check_https(update.get("url"), "update.url")
        for key in ("dismissible", "force"):
            if key in update and not is_bool(update[key]):
                fail(f"update.{key} must be true/false")


def load_config(path: Path) -> dict:
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        fail(f"config {len(raw)} bytes hai; limit {MAX_BYTES} bytes hai")
    try:
        config = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        fail(f"config JSON valid nahi hai: {error}")
    validate_config(config)
    return config


def build_site(config: dict, output_dir: Path, revision: int,
               commit: str, published_at: str) -> Path:
    published = dict(config)
    published["revision"] = revision
    published["commit"] = commit
    published["publishedAt"] = published_at
    validate_config(published)
    output_dir.mkdir(parents=True, exist_ok=True)
    config_path = output_dir / "remote-config.json"
    config_path.write_text(
        json.dumps(published, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (output_dir / ".nojekyll").write_text("", encoding="utf-8")
    (output_dir / "index.html").write_text(
        "<!doctype html><title>Calm Space OTA</title>"
        "<p>Calm Space remote design config is published at "
        "<a href=\"remote-config.json\">remote-config.json</a>.</p>\n",
        encoding="utf-8")
    return config_path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="ota/remote-config.json")
    parser.add_argument("--output-dir", default="ota-site")
    parser.add_argument("--revision", type=int, default=1)
    parser.add_argument("--commit", default="local")
    parser.add_argument("--published-at", default=None)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()

    try:
        config = load_config(Path(args.config))
        if args.validate_only:
            print(f"OK: {args.config} valid hai")
            return 0
        if args.revision <= 0:
            fail("published revision positive hona chahiye")
        published_at = args.published_at or datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ")
        output = build_site(config, Path(args.output_dir), args.revision,
                            args.commit, published_at)
        print(f"OK: {output} revision {args.revision} ke saath ban gaya")
        return 0
    except ConfigError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
