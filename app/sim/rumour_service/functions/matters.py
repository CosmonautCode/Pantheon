"""What a line is about, as far as rumours go: a theft, a fight, a promise, a love. Two texts speak
of the same thing when they share a matter. Only plain words count, and not ones with other everyday
meanings ("kind", "mean", "hurt").
"""

from __future__ import annotations

import re

__all__ = ["claim", "of"]

_MATTERS = {  # matter: (the part of a reputation it speaks to, for or against, its words)
    "theft": ("honest", -1, "steal steals stole stolen stealing thief thieves theft rob robs "
                            "robbed robbing robbery burglar burgled"),
    "deceit": ("honest", -1, "lied liar lies lying cheat cheats cheated cheating bribe bribes "
                             "bribed corrupt crook crooked fraud swindled"),
    "blackmail": ("honest", -1, "blackmail blackmailed blackmailing threatens threatened"),
    "promise": ("honest", -1, "promise promised promises"),
    "contraband": ("honest", -1, "contraband smuggled smuggling alley"),
    "violence": ("peaceful", -1, "kill killed kills killer murder murdered murderer violent punch "
                                 "punched attacked attack beat shoved fight fought"),
    "fire": ("peaceful", -1, "arson arsonist torched burned"),
    "giving": ("generous", 1, "gave gives gift gifts fed donated"),
    "greed": ("generous", -1, "greedy selfish stingy miser"),
    "skill": ("capable", 1, "skilled expert talented brilliant mastered"),
    "neglect": ("capable", -1, "lazy useless incompetent careless clumsy"),
    "love": ("", 0, "love loves lover lovers affair kissed kissing romance sweetheart seeing"),
}  # fmt: skip
_BY_WORD = {word: matter for matter, (_, _, words) in _MATTERS.items() for word in words.split()}
_WORD = re.compile(r"[a-z]+")


def of(text: str) -> set[str]:
    """The matters ``text`` speaks of."""
    return {_BY_WORD[word] for word in _WORD.findall(text.lower()) if word in _BY_WORD}


def claim(text: str) -> tuple[str, int] | None:
    """What ``text`` says about someone's character, or ``None``: ("honest", -1)."""
    found = next((_MATTERS[m] for m in _MATTERS if m in of(text) and _MATTERS[m][0]), None)
    return (found[0], found[1]) if found else None
