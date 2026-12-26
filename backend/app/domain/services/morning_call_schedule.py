"""Regras determinísticas de agenda e estado de sessão do Morning Call Original (Africa/Luanda — WAT, UTC+1)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

LUANDA_TZ_OFFSET_HOURS = 1  # WAT = UTC+1 (sem horário de verão)
MORNING_CALL_START_MIN = 8 * 60       # 08:00 WAT
MORNING_CALL_END_MIN = 9 * 60 + 15    # 09:15 WAT
MORNING_CALL_WHATSAPP = "+244944199133"
MORNING_CALL_DEFAULT_YOUTUBE_URL = "https://www.youtube.com/@BatalhaEconomics"
MORNING_CALL_DEFAULT_LINKEDIN_URL = "https://www.linkedin.com/in/lu%C3%ADs-j-j-batalha-035036169/"
MORNING_CALL_DEFAULT_FACEBOOK_URL = "https://www.facebook.com/viabilizaafrica"
MORNING_CALL_CHAPTERS_PT = [
    "Bolsa (BODIVA)",
    "Petróleo & Gás",
    "Dívida Pública",
    "Câmbio",
    "Agenda",
    "Nossa Leitura",
]


def compute_morning_call_session_state(now_utc: datetime | None = None) -> dict[str, Any]:
    """Calcula estado determinístico do Morning Call Original em Africa/Luanda (UTC+1)."""
    ref_utc = now_utc or datetime.now(timezone.utc)
    if ref_utc.tzinfo is None:
        ref_utc = ref_utc.replace(tzinfo=timezone.utc)
    wat_tz = timezone(timedelta(hours=LUANDA_TZ_OFFSET_HOURS))
    local_now = ref_utc.astimezone(wat_tz)

    wd = local_now.weekday()  # 0=Seg .. 6=Dom
    cur_min = local_now.hour * 60 + local_now.minute
    is_weekday = wd < 5

    if is_weekday and MORNING_CALL_START_MIN <= cur_min < MORNING_CALL_END_MIN:
        state = "live"
        next_start = local_now.replace(hour=8, minute=0, second=0, microsecond=0)
        countdown_seconds = 0
    else:
        if is_weekday and cur_min < MORNING_CALL_START_MIN:
            state = "pre_market"
            next_start = local_now.replace(hour=8, minute=0, second=0, microsecond=0)
        else:
            state = "post_market" if is_weekday else "weekend"
            next_day = local_now + timedelta(days=1)
            while next_day.weekday() >= 5:
                next_day += timedelta(days=1)
            next_start = next_day.replace(hour=8, minute=0, second=0, microsecond=0)
        countdown_seconds = max(0, int((next_start - local_now).total_seconds()))

    return {
        "state": state,
        "timezone": "Africa/Luanda",
        "tz_label": "WAT",
        "schedule_label": "08:00 – 09:15 WAT",
        "wat_iso": local_now.isoformat(),
        "wat_time_label": local_now.strftime("%H:%M:%S WAT"),
        "air_date": next_start.date().isoformat() if state != "live" else local_now.date().isoformat(),
        "next_start_iso": next_start.isoformat(),
        "countdown_seconds": countdown_seconds,
    }
