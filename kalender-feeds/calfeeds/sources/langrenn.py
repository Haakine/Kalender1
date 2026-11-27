"""Langrenn: verdenscupen, NM og ski-VM i Falun.

Renn med publiserte starttider legges inn med klokkeslett (én hendelse per
start). Renn uten starttid legges inn som heldagshendelser – det er bedre
enn å gjette på klokkeslett.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from ..fmt import nb_date, nb_span, slug
from ..ics import Event

ONE_DAY = timedelta(days=1)
OSLO = ZoneInfo("Europe/Oslo")


def _world_cup(data: dict) -> list[Event]:
    """Ett heldagsoppslag per renn, eller ett tidfestet oppslag per start
    (norsk tid) når rennet har «starts» med klokkeslett."""
    events = []
    for stop in data["world_cup"]:
        for race in stop["races"]:
            d = date.fromisoformat(race["date"])
            channel = race.get("channel") or stop.get("channel", "")
            base = f"Langrenn verdenscup, {stop['place']}: {race['race']}"
            starts = race.get("starts", [])
            if not starts:
                events.append(
                    Event(
                        uid=f"langrenn-vc-{d.isoformat()}-{slug(stop['place'])}@kalender-feeds",
                        start=d,
                        duration=ONE_DAY,
                        summary=base,
                        description=(
                            f"Verdenscup i {stop['place']} ({stop['country']}), {nb_date(d)}.\n"
                            "Starttid er ikke publisert ennå. Sjekk programmet hos FIS.\n"
                            "Kilde: " + data.get("world_cup_label", "FIS")
                        ),
                        url=data["world_cup_url"],
                        channel=channel,
                    )
                )
                continue
            for st in starts:
                hh, mm = (int(x) for x in st["time"].split(":"))
                events.append(
                    Event(
                        uid=f"langrenn-vc-{d.isoformat()}-{slug(stop['place'])}-{slug(st['label'])}@kalender-feeds",
                        start=datetime.combine(d, time(hh, mm), tzinfo=OSLO),
                        duration=timedelta(minutes=int(st.get("minutes", 90))),
                        summary=f"{base}, {st['label']}",
                        description=(
                            f"Verdenscup i {stop['place']} ({stop['country']}), {nb_date(d)} kl. {st['time']} norsk tid.\n"
                            + (race.get("note", "") + "\n" if race.get("note") else "")
                            + "Kilde: " + race.get("source_label", data.get("world_cup_label", "FIS"))
                        ),
                        url=race.get("url") or data["world_cup_url"],
                        channel=channel,
                    )
                )
    return events


def _nm(data: dict) -> list[Event]:
    events = []
    for item in data["nm"]:
        d = date.fromisoformat(item["date"])
        events.append(
            Event(
                uid=f"langrenn-nm-{d.isoformat()}-{slug(item['race'])}@kalender-feeds",
                start=d,
                duration=ONE_DAY,
                summary=f"Langrenn NM, {item['place']}: {item['race']}",
                description=(
                    f"Norgesmesterskap i langrenn, {item['place']}, {nb_date(d)}.\n"
                    "Starttid er ikke publisert ennå. Sjekk programmet hos Norges Skiforbund.\n"
                    "Kilde: Norges Skiforbunds sesonginformasjon 2026/27"
                ),
                url=data["nm_url"],
                channel=item.get("channel", ""),
            )
        )
    return events


def _vm(data: dict) -> list[Event]:
    vm = data["vm"]
    start, end = date.fromisoformat(vm["start"]), date.fromisoformat(vm["end"])
    return [
        Event(
            uid=f"langrenn-vm-{start.isoformat()}@kalender-feeds",
            start=start,
            duration=(end - start) + ONE_DAY,  # slutten er eksklusiv i iCalendar
            summary=f"Ski-VM i {vm['place']} (langrenn)",
            description=(
                f"Ski-VM (FIS Nordic World Ski Championships) i {vm['place']}, {nb_span(start, end)}.\n"
                "Hele mesterskapet, inkludert langrenn. Dagsprogram og starttider er ikke bekreftet ennå.\n"
                "Kilde: " + vm["source_label"]
            ),
            url=vm["url"],
            channel=vm.get("channel", ""),
        )
    ]


def _other(data: dict) -> list[Event]:
    """Andre renn med klokkeslett (norsk tid), f.eks. sesongåpningen på Beitostølen."""
    events = []
    for item in data.get("other", []):
        d = date.fromisoformat(item["date"])
        hh, mm = (int(x) for x in item["time"].split(":"))
        events.append(
            Event(
                uid=f"langrenn-{slug(item['id'])}-{d.isoformat()}@kalender-feeds",
                start=datetime.combine(d, time(hh, mm), tzinfo=OSLO),
                duration=timedelta(minutes=int(item.get("minutes", 90))),
                summary=item["title"],
                description=f"{item['detail']}\nKilde: {item['source_label']}",
                url=item["url"],
                channel=item.get("channel", ""),
            )
        )
    return events


def build_events(data: dict) -> list[Event]:
    return _world_cup(data) + _nm(data) + _vm(data) + _other(data)
