"""10 Thai voice personas built from Edge TTS base voices + pitch/rate adjustments.

Edge TTS Thai voice pool (as of 2025):
  - th-TH-NiwatNeural      (Male)
  - th-TH-PremwadeeNeural  (Female)
  - th-TH-AcharaNeural     (Female, alternative)

Each persona combines a base voice with pitch (Hz) and rate (%) modifiers
to create a distinct character. The `tier` field gates access by pricing plan.
"""

from models import VoicePersona

VOICE_PERSONAS: list[VoicePersona] = [
    # ── Free tier (2 voices) ──────────────────────────────────────
    VoicePersona(
        id="salesman_male",
        name="推销员男声",
        name_en="Salesman (Male)",
        voice_id="th-TH-NiwatNeural",
        pitch="+8Hz",
        rate="+20%",
        description="充满活力的销售男性声音，语速较快有说服力",
        category="professional",
        icon="🎯",
        tier="free",
    ),
    VoicePersona(
        id="saleswoman_female",
        name="销售员女声",
        name_en="Saleswoman (Female)",
        voice_id="th-TH-PremwadeeNeural",
        pitch="+5Hz",
        rate="+15%",
        description="亲切热情的销售女性声音，适合客户沟通",
        category="professional",
        icon="🛍️",
        tier="free",
    ),
    # ── Pro tier (5 more → 7 total) ──────────────────────────────
    VoicePersona(
        id="anchor_male",
        name="主持人男声",
        name_en="Anchor (Male)",
        voice_id="th-TH-NiwatNeural",
        pitch="+0Hz",
        rate="+0%",
        description="沉稳专业的新闻主播男声，标准播音腔",
        category="professional",
        icon="🎤",
        tier="pro",
    ),
    VoicePersona(
        id="anchor_female",
        name="主持人女声",
        name_en="Anchor (Female)",
        voice_id="th-TH-PremwadeeNeural",
        pitch="+0Hz",
        rate="+0%",
        description="端庄大气的主持女声，清晰专业",
        category="professional",
        icon="🎙️",
        tier="pro",
    ),
    VoicePersona(
        id="gentle_female",
        name="温柔女声",
        name_en="Gentle (Female)",
        voice_id="th-TH-PremwadeeNeural",
        pitch="-3Hz",
        rate="-10%",
        description="柔和缓慢的温柔女声，适合情感故事类内容",
        category="emotional",
        icon="🌸",
        tier="pro",
    ),
    VoicePersona(
        id="deep_male",
        name="深沉男声",
        name_en="Deep (Male)",
        voice_id="th-TH-NiwatNeural",
        pitch="-8Hz",
        rate="-5%",
        description="低沉浑厚富有磁性的男声，适合纪录片解说",
        category="professional",
        icon="🎭",
        tier="pro",
    ),
    VoicePersona(
        id="lively_female",
        name="活泼女声",
        name_en="Lively (Female)",
        voice_id="th-TH-PremwadeeNeural",
        pitch="+10Hz",
        rate="+25%",
        description="轻快活泼的女声，适合年轻向娱乐短视频",
        category="casual",
        icon="✨",
        tier="pro",
    ),
    # ── Business tier (3 more → 10 total) ────────────────────────
    VoicePersona(
        id="elderly_male",
        name="老年男声",
        name_en="Elderly (Male)",
        voice_id="th-TH-NiwatNeural",
        pitch="-12Hz",
        rate="-15%",
        description="缓慢稳重的老年男声，适合长辈角色",
        category="character",
        icon="👴",
        tier="business",
    ),
    VoicePersona(
        id="elderly_female",
        name="老年女声",
        name_en="Elderly (Female)",
        voice_id="th-TH-PremwadeeNeural",
        pitch="-5Hz",
        rate="-15%",
        description="慈祥和蔼的老年女声，适合母亲角色",
        category="character",
        icon="👵",
        tier="business",
    ),
    VoicePersona(
        id="cute_cartoon",
        name="可爱卡通声",
        name_en="Cute Cartoon",
        voice_id="th-TH-PremwadeeNeural",
        pitch="+15Hz",
        rate="+30%",
        description="高亢可爱的卡通风格，适合动画儿童配音",
        category="character",
        icon="🎪",
        tier="business",
    ),
]

# Lookup helper
VOICE_MAP: dict[str, VoicePersona] = {v.id: v for v in VOICE_PERSONAS}
