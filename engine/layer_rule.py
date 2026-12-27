"""The layer rule: until the owner defines layers, no world may declare them.

The rule is one inventory row in docs/life-plan-design.md, "تعريف طبقات العالم", undecided, with its
owner and stage UNASSIGNED. This module is the check the acceptance test exercises. It is deliberately
small: one refusal, one exact message, and one switch that turns the rule off so the test can show what
happens to a world when the rule is removed.
"""
import os

REFUSAL = "الطبقات مش معرّفة: القاعدة غير مقررة ومالكها غير مسند، فعالم بيعلن طبقات بيترفض"


def refusal(world, rule_status, rule_owner):
    """Return the refusal message, or None when the world may proceed."""
    if os.environ.get("LAYER_RULE_OFF") == "1":
        # the rule removed, so the same world would sail through: this is what the breaking test proves
        return None
    layers = world.get("layers") or []
    if not layers:
        return None
    if str(rule_status).startswith("غير مقرر") or str(rule_owner).strip() == "UNASSIGNED":
        return REFUSAL
    return None
