from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable, Mapping

from .titles import find_title_collisions
from .topic_history import find_topic_collisions


@dataclass(frozen=True)
class TutorLessonAngle:
    """A concrete A1 role-play seed used only when open generation repeats history."""

    angle_id: str
    setting: str
    speaker_a: str
    speaker_b: str
    practical_goal: str
    vocabulary_focus: str
    grammar_boundary: str = "short present-tense statements and simple polite questions"

    @property
    def history_probe(self) -> str:
        return " | ".join(
            (
                self.setting,
                self.speaker_a,
                self.speaker_b,
                self.practical_goal,
                self.vocabulary_focus,
            )
        )

    @property
    def title_probe(self) -> str:
        return f"{self.practical_goal} at {self.setting} in German"

    def as_prompt_record(self, asset_pair: str) -> dict[str, str]:
        return {"asset_pair": asset_pair, **asdict(self)}


# These are tutor-quality recovery seeds, not a fixed publishing curriculum. Open generation remains
# the normal path. The catalogue is consulted only after a deterministic title/topic collision, and
# the tracker filter removes any angle that is already represented. Each angle has stable roles, one
# observable outcome and a small semantic field suitable for an A1 input -> practice -> role-play
# lesson. This prevents a model from "solving" a collision with another cosmetic title paraphrase.
TUTOR_RECOVERY_ANGLES: tuple[TutorLessonAngle, ...] = (
    TutorLessonAngle(
        "laundromat-start-machine", "a self-service laundromat", "a new customer",
        "a helpful attendant", "start a washing machine and confirm the correct programme",
        "machine, detergent, programme",
    ),
    TutorLessonAngle(
        "shoe-shop-size", "a shoe shop", "a customer", "a shop assistant",
        "ask for the correct shoe size and try on one pair", "size, pair, try on",
    ),
    TutorLessonAngle(
        "pharmacy-bandage", "a pharmacy counter", "a customer", "a pharmacist",
        "ask for a simple bandage and understand how many are in the packet",
        "bandage, packet, small",
    ),
    TutorLessonAngle(
        "flower-shop-pickup", "a flower shop", "a customer collecting an order", "a florist",
        "identify a reserved bouquet and confirm the recipient's name", "bouquet, name, ready",
    ),
    TutorLessonAngle(
        "hairdresser-arrival", "a hair salon reception", "a client", "a receptionist",
        "check in for an existing haircut appointment and find the waiting area",
        "appointment, haircut, wait",
    ),
    TutorLessonAngle(
        "cinema-showtime", "a cinema ticket desk", "a cinema visitor", "a ticket clerk",
        "choose an evening showing and confirm the screen number", "film, time, screen",
    ),
    TutorLessonAngle(
        "museum-cloakroom", "a museum cloakroom", "a visitor", "a cloakroom attendant",
        "leave a coat and understand the collection token", "coat, token, collect",
    ),
    TutorLessonAngle(
        "pool-locker-key", "a public swimming pool desk", "a swimmer", "a desk attendant",
        "receive a locker key and locate the changing room", "locker, key, changing room",
    ),
    TutorLessonAngle(
        "community-class-signup", "a community centre reception", "a new visitor",
        "a course coordinator", "register for a beginner evening class and confirm its weekday",
        "course, evening, weekday",
    ),
    TutorLessonAngle(
        "bicycle-flat-tyre", "a bicycle repair shop", "a cyclist", "a mechanic",
        "describe a flat tyre and learn when the bicycle will be ready", "tyre, repair, ready",
    ),
    TutorLessonAngle(
        "parcel-locker-help", "a parcel locker help point", "a parcel recipient",
        "a service employee", "open the correct locker after a pickup-code problem",
        "parcel, code, locker",
    ),
    TutorLessonAngle(
        "lost-property-scarf", "a lost-property desk", "a traveller who lost a scarf",
        "a desk employee", "describe the missing scarf and learn whether it was found",
        "scarf, colour, found",
    ),
    TutorLessonAngle(
        "hotel-extra-towel", "a hotel reception", "a hotel guest", "a receptionist",
        "request one extra towel and confirm delivery to the room", "towel, room, bring",
    ),
    TutorLessonAngle(
        "library-card", "a library information desk", "a new resident", "a librarian",
        "ask for a library card and confirm the required identification", "card, address, ID",
    ),
    TutorLessonAngle(
        "copy-shop-print", "a copy shop", "a customer with a document", "a print-shop employee",
        "print two black-and-white copies and confirm the paper size", "copy, black and white, paper",
    ),
    TutorLessonAngle(
        "recycling-sort", "a neighbourhood recycling point", "a resident", "a site attendant",
        "put glass and cardboard in the correct containers", "glass, cardboard, container",
    ),
    TutorLessonAngle(
        "sports-court-key", "a local sports centre", "a player", "a reception employee",
        "collect a reserved court key and confirm the finishing time", "court, key, finish",
    ),
    TutorLessonAngle(
        "phone-charger", "a mobile-phone accessories shop", "a customer", "a shop assistant",
        "find a compatible charging cable and check its length", "charger, cable, length",
    ),
    TutorLessonAngle(
        "optician-adjustment", "an optician's service desk", "a glasses wearer", "an optician",
        "ask for a loose pair of glasses to be adjusted", "glasses, loose, adjust",
    ),
    TutorLessonAngle(
        "campsite-pitch", "a campsite reception", "a camper", "a campsite employee",
        "check in to a reserved tent pitch and locate the washroom", "tent, pitch, washroom",
    ),
    TutorLessonAngle(
        "tourist-map", "a tourist information office", "a visitor", "an information employee",
        "ask for a city map and identify one nearby landmark", "map, nearby, landmark",
    ),
    TutorLessonAngle(
        "electronics-return", "an electronics service counter", "a customer", "a service clerk",
        "return a defective lamp with a receipt and confirm an exchange", "receipt, broken, exchange",
    ),
    TutorLessonAngle(
        "gym-day-pass", "a fitness centre reception", "a first-time visitor", "a receptionist",
        "request a day pass and locate the changing room", "day pass, entrance, changing room",
    ),
    TutorLessonAngle(
        "hardware-light-bulb", "a hardware shop", "a customer", "a shop employee",
        "find a warm-white light bulb of the correct size", "light bulb, warm, size",
    ),
    TutorLessonAngle(
        "spare-key", "a key-cutting shop", "a tenant", "a key cutter",
        "request one copy of a house key and learn when it will be ready", "key, copy, ready",
    ),
    TutorLessonAngle(
        "passport-photo", "a photo studio", "a customer", "a photographer",
        "request passport photos and confirm the number of prints", "photo, passport, print",
    ),
    TutorLessonAngle(
        "bookshop-gift", "a bookshop information desk", "a gift shopper", "a bookseller",
        "find a short beginner-friendly book as a gift", "book, short, gift",
    ),
    TutorLessonAngle(
        "kitchen-repair-visit", "an apartment building entrance", "a tenant", "a repair technician",
        "meet the technician and show which kitchen tap is leaking", "tap, kitchen, leaking",
    ),
    TutorLessonAngle(
        "coat-check", "a theatre cloakroom", "a theatre guest", "a cloakroom attendant",
        "collect a checked coat using the correct number", "coat, number, collect",
    ),
    TutorLessonAngle(
        "music-lesson-room", "a music school reception", "a new student", "a receptionist",
        "find the correct room for a first music lesson", "lesson, room, upstairs",
    ),
    TutorLessonAngle(
        "plant-care", "a garden centre help desk", "a customer with a houseplant",
        "a garden-centre employee", "ask how often a small houseplant needs water",
        "plant, water, often",
    ),
    TutorLessonAngle(
        "watch-battery", "a watch-repair kiosk", "a watch owner", "a repair employee",
        "request a battery change and confirm the collection time", "watch, battery, collect",
    ),
)


def choose_tutor_recovery_angles(
    *,
    existing_topics: Iterable[str],
    reserved_titles: Iterable[str],
    rejected_concepts: Iterable[Mapping[str, str]] = (),
    count: int = 2,
    offset: int = 0,
) -> list[TutorLessonAngle]:
    """Select tracker-safe, mutually distinct A1 angles for collision recovery."""
    existing = [str(value) for value in existing_topics if str(value).strip()]
    reserved = [str(value) for value in reserved_titles if str(value).strip()]
    rejected = [
        " | ".join(str(value) for value in concept.values() if str(value).strip())
        for concept in rejected_concepts
    ]
    available: list[TutorLessonAngle] = []
    for angle in TUTOR_RECOVERY_ANGLES:
        if find_topic_collisions([angle.history_probe], [*existing, *rejected]):
            continue
        if find_title_collisions([angle.title_probe], reserved):
            continue
        available.append(angle)

    if not available:
        return []
    start = offset % len(available)
    ordered = [*available[start:], *available[:start]]
    chosen: list[TutorLessonAngle] = []
    for angle in ordered:
        if find_topic_collisions(
            [angle.history_probe],
            [item.history_probe for item in chosen],
        ):
            continue
        chosen.append(angle)
        if len(chosen) == count:
            return chosen
    return []
