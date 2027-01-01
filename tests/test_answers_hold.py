"""A person's answer on whether they take a medicine, on records made at random: what sources say again under the same id,
another or a later asserted day, and what they say anew."""

import random
from dataclasses import replace

import pytest

from contract import CASCADE, query
from test_entry_disagreements import name_of
from test_medicines_not_settled import NO_STOP, NOT_TAKEN, STOPPED, Medicines, as_written, order, report
from test_newest_document import EVERYDAY

ASKING = {STOPPED, NOT_TAKEN, NO_STOP}
SOURCES = ("north", "south", "east")


class Answered:
    """One medicine on the lists of two or three hospitals, and a person who answers what the review asks of it."""

    def __init__(self, pick):
        self.pick, self.pod, self.day = pick, Medicines(), 0
        self.states, self.source, self.entry, self.dose = {}, {}, {}, {}
        self.answer, self.changed, self.given = None, False, {}
        for source in pick.sample(SOURCES, pick.choice([2, 2, 3])):
            for each in range(pick.choice([1, 1, 2])):
                name = f"{source}{each}"
                self.source[name], self.dose[name] = source, pick.choice([1, 2])
                self.states[name] = self.drawn()
                # No matcher joins a record that says no with one that does not (M26).
                self.entry[name] = name if self.states[name].status == "not-taken" else pick.choice(["one", "one", "other"])
        for name in pick.sample(sorted(self.states), len(self.states)):
            self.brings(name)

    def date(self, low=0, high=300):
        return f"2026-{1 + (day := self.pick.randint(low, high)) // 28:02}-{1 + day % 28:02}"

    def drawn(self):
        kind, said = self.pick.choice(["order", "taken", "taken", "open", "no", "no", "ended", "stopped"]), self.date(200, 300)
        start = self.pick.choice(["2018-02-01", "2018-02-01", self.date(0, 150)])
        return self.asserted({
            "order": lambda: order("active", self.pick.choice([self.date(), self.date(), None]), made=said),
            "stopped": lambda: order("stopped", self.date(), made=said), "taken": lambda: report("active", self.pick.choice([start, start, None]), made=said),
            "open": lambda: report(None, start, made=said), "no": lambda: report("not-taken", None, made=said),
            "ended": lambda: report("completed", start, self.date(150, 290), made=said)}[kind](), self.pick.choice([said, said, self.date(100, 200), None]))

    @staticmethod
    def asserted(each, day):
        return replace(each, more=(("assertedDate", as_written(day)),) if day and each.reported else ())

    def later(self):
        """A day after every one before."""
        self.day += 1
        return f"2026-12-{self.day:02}"

    def brings(self, name):
        self.pod.lists(name, self.states[name], custodian=self.source[name], dose=self.dose[name])
        self.given.setdefault(self.use(name), self.pod.now)
        for entry in set(self.entry.values()):
            mates = [each for each in self.states if self.entry[each] == entry and each in self.brought()]
            if len(mates) > 1:
                self.pod.joins(*mates)

    def brought(self):
        return {name_of(s) for s, p, o in self.pod.triples if p == CASCADE.recordKind} | {name_of(each) for each in self.pod.held}

    def use(self, name):
        """What a source says of the use; of what nothing tells from a use begun again, also when or under which name."""
        each = self.states[name]
        untold = (each.more, each.made) if self.is_in_use(name) and each.reported and not each.start else name if not each.reported and not each.written else None
        return self.source[name], each.status, each.written, each.start, each.stop, self.dose[name], untold

    def is_in_use(self, name):
        each = self.states[name]
        return each.status == "active" or (each.reported and each.status is None)

    def says_again(self):
        """A source gives one of its records again: under its name or another, asserted that day or on the day before."""
        name, day = self.pick.choice(sorted(self.states)), self.later()
        each = self.states[name]
        was = self.use(name)
        stated = day if each.more and self.pick.random() < 0.7 else None
        each = replace(each, made=day, **({"more": (("assertedDate", as_written(stated)),)} if stated else {}))
        if self.pick.random() < 0.4:
            new = f"{name}n{self.day}"
            self.source[new], self.dose[new], self.entry[new] = self.source[name], self.dose[name], new if each.status == "not-taken" else self.entry[name]
            name = new
        self.states[name] = each
        self.brings(name)
        return self.use(name) == was

    def agrees(self):
        """A hospital's further list, which says what the person said."""
        day = self.later()
        name = f"{self.pick.choice(SOURCES)}m{self.day}"
        stopped = self.answer[0] == CASCADE.StoppedTaking
        self.source[name], self.dose[name], self.entry[name] = name[:-2].rstrip("m"), 1, name if stopped else self.pick.choice(["one", "other"])
        self.states[name] = self.asserted(report("not-taken" if stopped else "active", None if stopped else "2018-02-01", made=day), day)
        self.brings(name)
        return True

    def says_anew(self):
        name, day = self.pick.choice(sorted(self.states)), self.later()
        each = self.states[name]
        status = "active" if each.status != "active" else "stopped"
        self.states[name] = self.asserted(replace(each, status=status, made=day, **({"stop": None} if each.reported else {})), day if each.more else None)
        if self.entry[name] == name:
            return False
        self.brings(name)
        return False

    def answers(self, view):
        asked = self.pick.choice(sorted(view[1], key=sorted)) if view[1] else None
        in_use = sorted(sorted(names) for names in view[0])
        if not in_use:
            return
        names = asked if asked and self.pick.random() < 0.5 else self.pick.choice(in_use)
        self.pod.import_()
        verdict = self.pick.choice([CASCADE.StoppedTaking, CASCADE.StoppedTaking, CASCADE.Taking, CASCADE.NotSureIfTaking])
        self.pod.is_answered(verdict, *names)
        self.answer, self.changed = (verdict, set(names), self.pod.now), False

    def view(self):
        """The records of each entry that says that the medicine is in use, whether it is listed, and the records each question names."""
        store = self.pod.derived("oxigraph", EVERYDAY)
        listed = {row["entry"] for row in store.select(query("reads/entries.rq").replace("(UNDEF UNDEF)", '(UNDEF "active")'))}
        members, asked = {}, {}
        for s, p, o in store.triples():
            if p == CASCADE.inEntry:
                members.setdefault(o, set()).add(name_of(s))
        words = {(row["entry"], str(row["disagreement"])) for row in store.select(query("reads/disagreements.rq"))}
        for row in store.select(query("reads/review.rq")):
            if str(row["kind"]) in ASKING:
                asked.setdefault((row["kind"], row["about"]), set()).add(name_of(row["named"]))
        in_use = {row["entry"] for row in store.select(query("reads/entries.rq")) if str(row["status"]) == "active" or (row["entry"], NO_STOP) in words}
        return {frozenset(members[entry]): entry in listed for entry in in_use}, {frozenset(names) for names in asked.values()}


@pytest.mark.parametrize("seed", range(40))
def test_holds_until_a_source_says_something_new(seed):
    """No medicine leaves the list without an answer that the person stopped taking it, newer than what every source in use
    says anew; and no answer is undone by a source that repeats itself, or by a list that says what the person said

    @rule currency C6h
    """
    story = Answered(random.Random(seed))
    view = story.view()
    assert all(view[0].values()), "listed before any answer"
    for step in range(7):
        what = "answers" if story.answer is None else story.pick.choice(["says_again"] * 5 + ["agrees"] * 2 + ["says_anew", "answers"])
        if what == "agrees" and story.answer[0] == CASCADE.NotSureIfTaking:
            what = "says_again"
        before = view
        if what == "answers":
            story.answers(view)
            view = story.view()
        else:
            nothing_new = getattr(story, what)()
            view = story.view()
            story.changed = story.changed or not nothing_new
            if not story.changed:
                named = story.answer[1]
                off = set().union(*(names for names, listed in before[0].items() if not listed), set())
                back = [names for names, listed in view[0].items() if listed and names & off]
                asked = [names for names in view[1] if not before[1] and any(names & entry and entry & named for entry in view[0])]
                assert (back, asked) == ([], []), f"{what}, step {step}, {story.states}, {story.answer}"
        for names, listed in view[0].items():
            if not listed:
                assert story.answer and story.answer[0] == CASCADE.StoppedTaking, f"{what}, step {step}, {story.states}, {story.answer}"
                late = [name for name in names if story.is_in_use(name) and story.given[story.use(name)] > story.answer[2]]
                assert late == [], f"{what}, step {step}, {story.states}, {story.answer}"
