"""The kinds of occasion: where and when each is held, what being there gives, and what it asks of
each who speaks (plan 39, feature 5)."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["KINDS", "Kind"]


@dataclass(frozen=True)
class Kind:
    place: str  # empty: the place it is about
    hour: int
    notice: int  # hours between the cause and the occasion, at least
    title: str
    mood: int  # what being there gives
    social: int
    leader: str  # what each is asked to do there
    host: str
    guest: str
    ties: bool = True  # the hosts think better of who comes, and worse of who would not


KINDS = {
    "wedding": Kind("square", 14, 16, "the wedding of {who}", 12, 15,
                    "You lead the wedding. Welcome everyone, say what these two are to each other, "
                    "and ask them for their vows",
                    "This is your wedding. Make your vow, in your own words",
                    "You are a guest. Wish the couple well, or say what they mean to you"),
    "funeral": Kind("graveyard", 16, 2, "the funeral of {who}", 6, 12,
                    "You lead the funeral. Say who they were, and what the island has lost",
                    "You were close to them. Say your goodbye",
                    "You came to say goodbye. Share one memory, or comfort someone"),
    "opening": Kind("", 12, 3, "the opening of {who}", 8, 10,
                    "You open it. Say what it is for, and thank those who built it",
                    "You helped to make this happen. Say a few words",
                    "You are a guest. Say what you think of it, or what it should do for you"),
    "inauguration": Kind("square", 11, 3, "the inauguration of {who}", 5, 10,
                         "You take office today. Say what you will do for the village",
                         "Say a few words to the village",
                         "Congratulate the governor, or tell them what you expect of them"),
    "feast": Kind("square", 18, 3, "a feast for the whole village", 12, 15,
                  "You host the feast. Welcome everyone and raise a glass to something",
                  "You are at the head of the table. Say a few words",
                  "Enjoy it: talk to someone, tell a story or make a toast"),
    "debate": Kind("square", 17, 3, "a debate between {who}", 3, 10,
                   "You speak first. Say why it should be you, and answer the other",
                   "Answer them. Say why it should be you",
                   "Ask one of them a question, or say whose side you are on"),
    "contest": Kind("port", 10, 3, "a fishing contest", 8, 12,
                    "You run the contest. Explain it, and cheer people on",
                    "Boast a little, and cast your line",
                    "Boast a little, cheer, or tease someone"),
    "protest": Kind("square", 12, 2, "a protest about {who}", 3, 8,
                    "You lead the protest. Say what is wrong and what the governor must do",
                    "Say what this has cost you",
                    "Say why you came, or argue against them", ties=False),
    "trial": Kind("town_hall", 15, 2, "the trial of {who}", 0, 3,
                  "You bring the charge. Say what happened",
                  "You are accused. Answer the charge: deny it, explain it or own up",
                  "Say what you know about it", ties=False),
}  # fmt: skip
