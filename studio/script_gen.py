"""High-retention US English script, storyboard, and YouTube SEO pack generator."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import dataclass, asdict
from typing import Any

# High-RPM evergreen USA niches with built-in zero-cost topic banks
TOPIC_BANK: dict[str, list[str]] = {
    "finance": [
        "Why 70% of Americans Stay Broke Even on a Good Salary",
        "The 50-30-20 Money Rule Explained in 45 Seconds",
        "3 Silent Credit Card Traps Banks Hope You Never Notice",
        "How Compound Interest Turns $5 a Day Into Real Wealth",
        "Renting vs Buying a Home in the USA: The Hidden Math",
        "5 Boring Habits That Quietly Build a $100K Net Worth",
        "Why Emergency Funds Beat High-Risk Investing First",
    ],
    "tech_ai": [
        "3 Free AI Tools Replacing $100/Month Software in 2026",
        "Why Everyone Is Switching to AI Agents Right Now",
        "5 Hidden Smartphone Settings Draining Your Battery Daily",
        "How One Prompt Can Automate an Entire Workday",
        "The Biggest Mistake Beginners Make When Using AI",
        "Local AI vs Cloud AI: Which One Actually Wins?",
    ],
    "psychology": [
        "The 3-Second Trick That Makes People Instantly Respect You",
        "Why Your Brain Procrastinates on Things You Actually Care About",
        "5 Subtle Signs Someone Is Quietly Manipulating You",
        "The Spotlight Effect: Why Nobody Is Judging You as Much as You Think",
        "How Dopamine Detox Resets Your Focus in 48 Hours",
    ],
    "history": [
        "The Forgotten $7.2 Million Deal That Built Modern America",
        "How One Tiny Mistake Changed World History Forever",
        "The Secret Tunnel System Hidden Beneath New York City",
        "Why the Ancient Roman Concrete Outlasts Modern Highways",
        "The Strangest Cold-Case Mystery From 1950s America",
    ],
    "facts": [
        "5 Shocking Everyday Facts About the USA Most People Don't Know",
        "Why Airplane Windows Are Round (And What Happened Before)",
        "The Real Reason Grocery Stores Put Milk in the Back",
        "3 Mind-Blowing Time Facts That Break Your Brain",
        "Why Some US States Have Completely Different Laws Next Door",
    ],
}

NICHE_TAGS: dict[str, list[str]] = {
    "finance": ["personal finance", "money tips", "credit score", "investing for beginners", "usa finance", "wealth building"],
    "tech_ai": ["ai tools", "artificial intelligence", "tech news", "productivity", "automation", "ai agents"],
    "psychology": ["psychology facts", "human behavior", "mindset", "self improvement", "confidence tips"],
    "history": ["history facts", "american history", "untold history", "did you know", "historical mysteries"],
    "facts": ["amazing facts", "usa facts", "daily facts", "curiosity", "did you know"],
}


@dataclass
class Scene:
    index: int
    label: str
    narration: str
    caption: str
    visual_query: str
    duration_sec: float


@dataclass
class VideoPackage:
    slug: str
    topic: str
    niche: str
    format: str
    title: str
    hook: str
    description: str
    tags: list[str]
    hashtags: list[str]
    pinned_comment: str
    thumbnail_text: str
    full_narration: str
    scenes: list[dict[str, Any]]
    script_engine: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return cleaned[:56] or "usa-video"


def _make_thumbnail_text(topic: str) -> str:
    words = [w.upper() for w in re.findall(r"[A-Za-z0-9$%]+", topic) if len(w) > 2]
    skip = {"THE", "AND", "FOR", "WITH", "THAT", "YOU", "YOUR", "ARE", "MOST", "ABOUT", "FROM", "INTO"}
    picked = [w for w in words if w not in skip][:4]
    return " ".join(picked) if picked else "WATCH THIS"


def _try_groq_script(topic: str, niche: str, video_format: str) -> dict[str, Any] | None:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return None
    target_words = "120-150" if video_format == "shorts" else "450-650"
    prompt = (
        f"Write a high-retention US English YouTube {video_format} script for topic: '{topic}' "
        f"(niche: {niche}). Target {target_words} spoken words. Return ONLY valid JSON with keys: "
        "title (<=68 chars curiosity hook), hook, thumbnail_text (2-4 bold words), pinned_comment, "
        "scenes (array of 4-6 objects with label, narration, caption, visual_query, duration_sec)."
    )
    body = json.dumps(
        {
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {"role": "system", "content": "You are a top USA YouTube scriptwriter. Output strict JSON only."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
            "response_format": {"type": "json_object"},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        content = payload["choices"][0]["message"]["content"]
        return json.loads(content)
    except Exception:
        return None


def _build_template_scenes(topic: str, niche: str, video_format: str) -> list[Scene]:
    short_mode = video_format == "shorts"
    d_hook = 5.0 if short_mode else 8.0
    d_mid = 9.0 if short_mode else 22.0
    d_cta = 6.0 if short_mode else 10.0

    niche_angle = {
        "finance": "Most people work hard for their paycheck, yet one small decision quietly leaks thousands of dollars every single year.",
        "tech_ai": "While most people are still doing things the slow manual way, a tiny shift in workflow is saving hours every single week.",
        "psychology": "Once you understand how the human mind reacts in the first few seconds, everyday conversations completely change.",
        "history": "What history textbooks skip is often the exact moment that reshaped the entire modern world.",
        "facts": "We walk past this every day without noticing — until you hear the real story behind how it actually works.",
    }.get(niche, "Here is the part almost nobody talks about, broken down in plain English.")

    return [
        Scene(
            index=1,
            label="HOOK",
            narration=f"Stop scrolling — {topic}. Here is what almost nobody tells you.",
            caption=f"STOP SCROLLING: {topic}",
            visual_query=f"{niche} dramatic dark background cinematic",
            duration_sec=d_hook,
        ),
        Scene(
            index=2,
            label="THE REALITY",
            narration=niche_angle,
            caption="Why Most People Miss This",
            visual_query=f"usa city lifestyle {niche} vertical",
            duration_sec=d_mid,
        ),
        Scene(
            index=3,
            label="KEY INSIGHT #1",
            narration=(
                f"First, look at the pattern behind {topic}. "
                "Small daily choices compound way faster than big one-time efforts."
            ),
            caption="Rule #1: Small Daily Choices Compound",
            visual_query=f"{niche} concept minimal motion",
            duration_sec=d_mid,
        ),
        Scene(
            index=4,
            label="KEY INSIGHT #2",
            narration=(
                "Second, simplify your system. Write down the exact rule, "
                "automate what repeats, and remove the friction that makes you quit."
            ),
            caption="Rule #2: Automate & Remove Friction",
            visual_query="modern workspace productivity laptop focus",
            duration_sec=d_mid,
        ),
        Scene(
            index=5,
            label="TAKEAWAY",
            narration=(
                "Try this single change for the next 7 days and watch what shifts. "
                "Subscribe for daily USA-focused breakdowns, and tell me your take in the comments."
            ),
            caption="Subscribe for Daily Breakdowns",
            visual_query="sunset skyline america cinematic",
            duration_sec=d_cta,
        ),
    ]


def generate_video_package(
    topic: str,
    niche: str = "finance",
    video_format: str = "shorts",
    default_hashtags: list[str] | None = None,
) -> VideoPackage:
    clean_topic = topic.strip()
    if not clean_topic:
        raise ValueError("Topic cannot be empty.")

    llm_data = _try_groq_script(clean_topic, niche, video_format)
    engine = "groq-llama-3.3-70b" if llm_data else "builtin-us-template"

    if llm_data and isinstance(llm_data.get("scenes"), list) and llm_data["scenes"]:
        scenes: list[Scene] = []
        for idx, sc in enumerate(llm_data["scenes"], start=1):
            scenes.append(
                Scene(
                    index=idx,
                    label=str(sc.get("label") or f"SCENE {idx}"),
                    narration=str(sc.get("narration") or clean_topic),
                    caption=str(sc.get("caption") or clean_topic[:48]),
                    visual_query=str(sc.get("visual_query") or f"{niche} cinematic"),
                    duration_sec=max(3.0, float(sc.get("duration_sec") or 8.0)),
                )
            )
        title = str(llm_data.get("title") or clean_topic)[:95]
        hook = str(llm_data.get("hook") or scenes[0].narration)
        thumb_text = str(llm_data.get("thumbnail_text") or _make_thumbnail_text(clean_topic))
        pinned_comment = str(
            llm_data.get("pinned_comment")
            or f"What do you think about '{clean_topic}'? Drop your honest take below!"
        )
    else:
        scenes = _build_template_scenes(clean_topic, niche, video_format)
        title = f"{clean_topic} #Shorts" if video_format == "shorts" and len(clean_topic) < 88 else clean_topic[:95]
        hook = scenes[0].narration
        thumb_text = _make_thumbnail_text(clean_topic)
        pinned_comment = f"Have you experienced this? Comment YES or NO — and follow for daily US updates!"

    tags = list(dict.fromkeys(NICHE_TAGS.get(niche, ["usa", "facts", "daily"]) + [niche, "shorts" if video_format == "shorts" else "explainer"]))
    hashtags = list(dict.fromkeys((default_hashtags or ["#Shorts", "#USA"]) + [f"#{niche.replace('_', '')}"]))
    full_narration = " ".join(s.narration.strip() for s in scenes)

    disclaimer = (
        "Disclaimer: This video is for educational and informational purposes only "
        "and does not constitute financial, legal, or professional advice."
        if niche == "finance"
        else "Disclaimer: Educational and informational content only."
    )
    description = (
        f"{hook}\n\n"
        f"In this {video_format} breakdown, we cover: {clean_topic}.\n\n"
        f"Subscribe for daily USA-focused insights!\n"
        f"{' '.join(hashtags)}\n\n"
        f"{disclaimer}"
    )

    return VideoPackage(
        slug=slugify(clean_topic),
        topic=clean_topic,
        niche=niche,
        format=video_format,
        title=title,
        hook=hook,
        description=description,
        tags=tags[:15],
        hashtags=hashtags[:8],
        pinned_comment=pinned_comment,
        thumbnail_text=thumb_text,
        full_narration=full_narration,
        scenes=[asdict(s) for s in scenes],
        script_engine=engine,
    )
