"""Hard 2-channel production lock enforced across all legacy dispatchers and uploaders.

ONLY these two channels are permitted to run or accept YouTube API writes:
  - UCxrDLzcim9lzFuFF_F3Bjbw (@AncientHumanLab-d6r) — US English
  - UC1KiVEq_2by7V091FpUNBbA (@neuralvortex_ai)     — Hinglish (hi-IN)

All 5 paused/retired channels are unconditionally blocked.
"""
from __future__ import annotations

ALLOWED_CHANNEL_IDS: frozenset[str] = frozenset({
    "UCxrDLzcim9lzFuFF_F3Bjbw",  # @AncientHumanLab-d6r
    "UC1KiVEq_2by7V091FpUNBbA",  # @neuralvortex_ai
})

PAUSED_CHANNEL_IDS: frozenset[str] = frozenset({
    "UCiQ6RK9uI5G5elayucSsC4A",  # @BharatItihasLab
    "UC7i9vxGBOyjTYWTD1aSdJOA",  # @CyberShieldIN
    "UCBgkmSQxK17tZTCLJTXsChg",  # @AISystemsLab-p5s
    "UCoi1bx98YVMCo_UbAWRHKYA",  # @nehalkurve1559
    "UC8PY0rkde8w2Ui7ksaW6o7w",  # @aisystemslabhq
})

ALLOWED_ALIASES: frozenset[str] = frozenset({
    "us1",
    "in1",
    "ch1_ancient_body",
    "in1_neuralvortex_ai",
    "ancient_human_lab",
    "neuralvortex_ai",
})


def assert_channel_allowed(channel_id: str = "", alias: str = "") -> None:
    """Raise RuntimeError if target channel_id or alias is paused or outside the 2-channel lock."""
    cid = (channel_id or "").strip()
    al = (alias or "").strip().lower()

    if cid in PAUSED_CHANNEL_IDS:
        raise RuntimeError(
            f"CHANNEL_LOCK_BLOCKED: Channel ID '{cid}' is permanently paused/disabled."
        )
    if cid and cid not in ALLOWED_CHANNEL_IDS:
        raise RuntimeError(
            f"CHANNEL_LOCK_BLOCKED: Channel ID '{cid}' is NOT in ALLOWED_CHANNEL_IDS {sorted(ALLOWED_CHANNEL_IDS)}."
        )
    if al and al not in ALLOWED_ALIASES:
        raise RuntimeError(
            f"CHANNEL_LOCK_BLOCKED: Channel alias '{al}' is NOT in ALLOWED_ALIASES {sorted(ALLOWED_ALIASES)}."
        )
