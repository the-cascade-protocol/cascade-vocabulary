"""A person's answer on whether they take a medicine, on records made at random: what sources say again under the same id,
another or a later asserted day, and what they say anew."""

import random
from collections import Counter
from dataclasses import replace

import pytest
from rdflib import Literal, URIRef
from rdflib.namespace import DCTERMS, XSD

from contract import CASCADE, query
from test_entry_disagreements import name_of
from test_medicines_not_settled import NO_STOP, NOT_TAKEN, STOPPED, Medicines, as_written, asserted, on_engines, order, report
from test_newest_document import EVERYDAY, PAV

ASKING = {STOPPED, NOT_TAKEN, NO_STOP}
SOURCES = ("north", "south", "east")
NORVASC, METFORMIN = URIRef("https://ns.cascadeprotocol.org/codes/rxnorm/308135"), URIRef("https://ns.cascadeprotocol.org/codes/rxnorm/860975")


class Answered:
    """One medicine on the lists of two or three hospitals, and a person who answers what the review asks of it."""

    def __init__(self, pick):
        self.pick, self.pod, self.day = pick, Medicines(), 0
        self.states, self.source, self.entry, self.dose = {}, {}, {}, {}
        self.answer, self.answers_given, self.names_all, self.changed, self.given, self.met = None, [], True, False, [], Counter()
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
        self.given.append((self.pod.now, name, self.says(name)))
        for entry in set(self.entry.values()):
            mates = [each for each in self.states if self.entry[each] == entry and each in self.brought()]
            if len(mates) > 1:
                self.pod.joins(*mates)

    def brought(self):
        return {name_of(s) for s, p, o in self.pod.triples if p == CASCADE.recordKind} | {name_of(each) for each in self.pod.held}

    def says(self, name):
        """What a source says of a medicine, but for when it said so."""
        each = self.states[name]
        return self.source[name], each.name, each.code, each.status, each.written, each.start, each.stop, self.dose[name]

    def is_in_use(self, name):
        each = self.states[name]
        return each.status == "active" or (each.reported and each.status is None)

    def gives_again(self, name):
        """A source gives one of its records again: under its name or another, asserted that day or on the day before."""
        each, day, was = self.states[name], self.later(), name
        stated = day if each.more and self.pick.random() < 0.7 else None
        each = replace(each, made=day, **({"more": (("assertedDate", as_written(stated)),)} if stated else {}))
        if self.pick.random() < 0.4:
            new = f"{name}n{self.day}"
            self.source[new], self.dose[new], self.entry[new] = self.source[name], self.dose[name], new if each.status == "not-taken" else self.entry[name]
            name = new
        self.states[name] = each
        self.brings(name)
        return was, name

    def says_again(self):
        was, name = self.gives_again(self.pick.choice(sorted(self.states)))
        told = was in self.covered and self.source[was] not in self.stirred
        if told:
            self.covered.add(name)
        return told and self.covers_all()

    def covers_all(self):
        """Whether each record in use is one that the person answered of, or a repeat: a list that comes may join the others in one question."""
        return all(name in self.covered for name in self.states if self.is_in_use(name))

    def comes_back(self):
        """A source says something else of a record that the person answered of, and then the same again."""
        name = self.pick.choice(sorted(self.covered & set(self.states)))
        was, dose = self.states[name], self.dose[name]
        self.another(name)
        self.states[name], self.dose[name] = was, dose
        self.gives_again(name)
        self.met["came back"] += self.is_in_use(name)
        return False

    def prescribes(self):
        """A prescription in an entry of its own, written after all that came before."""
        day = self.later()
        name = f"{self.pick.choice(SOURCES)}p{self.day}"
        self.source[name], self.dose[name], self.entry[name] = name[:-2].rstrip("p"), 1, name
        self.states[name] = order("active", day, made=day)
        self.brings(name)
        return False

    def agrees(self):
        """A hospital's further list, which says what the person said."""
        day = self.later()
        name = f"{self.pick.choice(SOURCES)}m{self.day}"
        stopped = self.answer[0] == CASCADE.StoppedTaking
        self.source[name], self.dose[name], self.entry[name] = name[:-2].rstrip("m"), 1, name if stopped else self.pick.choice(["one", "other"])
        self.states[name] = self.asserted(report("not-taken" if stopped else "active", None if stopped else "2018-02-01", made=day), day)
        self.brings(name)
        self.covered.add(name)
        self.stirred.add(self.source[name])
        # It is no repeat, so an answer over one entry of several no longer reaches the others, nor one a repeat from its own source.
        return self.names_all and self.covers_all() and not any(
            self.source[each] == self.source[name] for each in self.states if each != name and self.is_in_use(each))

    def another(self, name):
        """A source says something else of a record: of the medicine itself, its dose, or whether it is taken."""
        each, day, what = self.states[name], self.later(), self.pick.choice(["strength", "medicine", "dose", "status", "status"])
        self.met[what] += name in self.covered and self.is_in_use(name)
        if what != "status":
            if what == "dose":
                self.dose[name] += 2
            else:
                each = replace(each, **({"name": "Ibuprofen 400 MG Oral Tablet"} if what == "strength" else {"name": "metformin 500 MG Oral Tablet", "code": METFORMIN}))
            self.states[name] = self.asserted(replace(each, made=day), day if each.more else None)
            return self.brings(name)
        status = "active" if each.status != "active" else "stopped"
        self.states[name] = self.asserted(replace(each, status=status, made=day, **({"stop": None} if each.reported else {})), day if each.more else None)
        self.brings(name)

    def says_anew(self):
        self.another(self.pick.choice([name for name in sorted(self.states) if self.states[name].status != "not-taken"] or sorted(self.states)))
        return False

    def answers(self, view):
        asked = self.pick.choice(sorted(view[1], key=sorted)) if view[1] else None
        in_use = sorted(sorted(names) for names in view[0])
        if not in_use:
            return
        names = asked if asked and self.pick.random() < 0.5 else self.pick.choice(in_use)
        self.pod.import_()
        verdict = self.pick.choice([CASCADE.StoppedTaking] * 4 + [CASCADE.Taking, CASCADE.NotSureIfTaking])
        self.pod.is_answered(verdict, *names)
        question = set().union(*(each for each in view[2] if each & set(names)))
        self.answer, self.changed = (verdict, set(names), self.pod.now), False
        # An answer over one entry is to the whole of the question asked of the medicine, until a source says something new of it.
        self.covered, self.stirred = question | set(names), set()
        self.answers_given.append((verdict, self.pod.now, {name: self.says(name) for name in set(names) | question}))
        self.names_all = question <= set(names)
        self.met["over one entry of several"] += not self.names_all

    def may_be_off(self, names):
        """Whether the newest answer that was shown any of an entry's records is that the person stopped taking it, and each in use is
        one it was shown, or came since from the same source and says what it was shown, the source having said nothing new since."""
        newest = next((each for each in reversed(self.answers_given) if names & set(each[2])), None)
        return newest is not None and newest[0] == CASCADE.StoppedTaking and all(
            self.was_shown(name, *newest[1:]) for name in names if self.is_in_use(name))

    def said_since(self, names, questions):
        """Whether they said since, of a medicine of the same code, that they take it or are not sure, where a list says that it is not taken."""
        question = set().union(*(each for each in questions if each & names))
        codes, at = {self.states[name].code for name in question}, next(at for _, at, shown in reversed(self.answers_given) if names & set(shown))
        return any(self.states[name].status == "not-taken" for name in question) and any(
            verdict != CASCADE.StoppedTaking and given > at and codes & {self.states[name].code for name in shown}
            for verdict, given, shown in self.answers_given)

    def was_shown(self, name, at, shown):
        since = [(each, said) for given, each, said in self.given if given > at and (each == name or self.source[each] == self.source[name])]
        if name in shown:
            return all(said == shown[name] for each, said in since if each == name)
        by_then = {each: said for given, each, said in self.given if given <= at}
        return name not in by_then and self.says(name) in shown.values() and all(said == by_then.get(each, said) and said in by_then.values() for each, said in since)

    def view(self):
        """The records of each entry that says that the medicine is in use, whether it is listed, the records each question the review
        asks names, and those of each that the records leave open, answered or not."""
        store = self.pod.derived("oxigraph", EVERYDAY)
        listed = {row["entry"] for row in store.select(query("reads/entries.rq").replace("(UNDEF UNDEF)", '(UNDEF "active")'))}
        members, asked, open_ = {}, {}, {}
        for s, p, o in store.triples():
            if p == CASCADE.inEntry:
                members.setdefault(o, set()).add(name_of(s))
            if p == CASCADE.leavesOpen:
                open_.setdefault(o, set()).add(name_of(s))
        words = {(row["entry"], str(row["disagreement"])) for row in store.select(query("reads/disagreements.rq"))}
        for row in store.select(query("reads/review.rq")):
            if str(row["kind"]) in ASKING:
                asked.setdefault((row["kind"], row["about"]), set()).add(name_of(row["named"]))
        in_use = {row["entry"] for row in store.select(query("reads/entries.rq")) if str(row["status"]) == "active" or (row["entry"], NO_STOP) in words}
        return {frozenset(members[entry]): entry in listed for entry in in_use}, {frozenset(names) for names in asked.values()}, list(open_.values())


def told(seed):
    """One story, each step of which is checked, and how often it met each case."""
    story = Answered(random.Random(seed))
    view = story.view()
    assert all(view[0].values()), "listed before any answer"
    for step in range(7):
        what = "answers" if story.answer is None or (story.changed and story.pick.random() < 0.5) else story.pick.choice(
            ["says_again"] * 5 + ["agrees"] * 2 + ["comes_back", "says_anew", "prescribes", "answers"])
        if what == "agrees" and story.answer[0] == CASCADE.NotSureIfTaking:
            what = "says_again"
        before = view
        if what == "answers":
            story.answers(view)
            view = story.view()
            if story.answer is None:
                return story.met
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
                story.met["held"] += bool(off)
        for names, listed in view[0].items():
            if not listed:
                story.met["off the list"] += 1
                assert story.may_be_off(names) and not story.said_since(names, view[2]), f"{names} after {what}, step {step}, {story.states}, {story.answer}"
            elif story.answer and story.answer[0] == CASCADE.StoppedTaking:
                story.met["a prescription not asked about"] += any("p" in name for name in names)
    return story.met


@pytest.mark.parametrize("seed", range(12))
def test_holds_until_a_source_says_something_new(seed):
    """No medicine leaves the list but where the person said that they stopped taking it of every record in use, each as its
    source gives it and nothing else since; and no answer is undone by a source that repeats itself, or by a list that says
    what the person said

    @rule currency C6h
    """
    told(seed)


@pytest.mark.parametrize("story, meets", [
    (28, {"medicine", "dose", "came back", "a prescription not asked about"}), (74, {"held", "off the list", "over one entry of several"}),
    (90, {"strength", "status"}), (94, {"off the list"}), (247, {"off the list"})])
def test_holds_in_a_story_that_meets(story, meets):
    """The same of stories that meet each case: an answer that holds, one over one entry of several, a changed medicine,
    one that was stopped or had another dose and came back, and a prescription that was not asked about; and of two in which a
    newer answer on another row was that they take it, or are not sure

    @rule currency C6h
    """
    assert meets <= {each for each, times in told(story).items() if times}


JUNE, OCTOBER, NOVEMBER, DECEMBER = "2026-06-10", "2026-10-10", "2026-11-10", "2026-12-10"
OPEN = report(None, "2018-02-01", made=JUNE, **asserted(JUNE))
LIST = report("not-taken", None, made=OCTOBER, **asserted(OCTOBER))


def given(each, day, **more):
    """The same state on another day, and what more it says."""
    return replace(each, made=day, more=(("assertedDate", as_written(day)), *more.pop("says", ())), **more)


def shows(pod, engine="oxigraph"):
    """How many medicines are among those taken now, and the kinds of what is asked."""
    store = pod.derived(engine, EVERYDAY)
    now = store.select(query("reads/entries.rq").replace("(UNDEF UNDEF)", '(UNDEF "active")'))
    return len(list(now)), {str(row["kind"]) for row in store.select(query("reads/review.rq"))} & ASKING


class TestAnAnswerAfterWhichASourceSaysMore:
    """An answer that the person stopped taking a medicine, after which its source gives it again · queries/derivations/
    medications-as-compared.rq, uses-given-again.rq, answers-on-the-use-of-records.rq, answers-on-uses-given-again.rq

    @rule currency C6h
    """

    def told(self, *states, says=()):
        """The states that north gives of one record, the first answered."""
        pod = Medicines()
        for at, (each, more) in enumerate(states):
            pod.lists(more.pop("as_", "a"), each, **{"custodian": "north", "dose": 1, **more})
            if at == 0:
                pod.is_answered(CASCADE.StoppedTaking, "a")
        return pod

    @pytest.mark.parametrize("new_name", [False, True])
    @on_engines("more, dosage", [
        ({"name": "Ibuprofen 400 MG Oral Tablet"}, {}), ({"code": NORVASC}, {}), ({"name": "metformin 500 MG Oral Tablet", "code": METFORMIN}, {}),
        ({"says": (("reasonText", "Headache"),)}, {}), ({"says": (("addedNoteText", "Restarted in June"),)}, {}),
        ({"says": (("dispenseRequest", URIRef("urn:x:version:supply")),)}, {}), ({}, {"told": "twice a day"}), ({}, {"dose": "some"}), ({}, {"dose": None})],
        ids=["another strength", "another code", "another medicine", "a reason", "a note", "a supply", "other instructions", "a dose in words", "no dosage"], rdflib=[2, 7])
    def test_asks_where_anything_it_says_is_another(self, more, dosage, new_name, engine):
        """asks, and lists the medicine, where anything that the source says of it is another, the medicine itself too"""
        pod = self.told((OPEN, {}), (given(OPEN, NOVEMBER, **more), {**dosage, "as_": "b" if new_name else "a"}))
        if new_name:
            pod.joins("a", "b")
        assert shows(pod, engine) == (1, {NO_STOP})

    def test_asks_where_a_statement_is_gone(self):
        """asks where the source says less than it did"""
        noted = replace(OPEN, more=(*OPEN.more, ("addedNoteText", "Until the operation")))
        assert shows(self.told((noted, {}), (given(OPEN, NOVEMBER), {}))) == (1, {NO_STOP})

    @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
    def test_stands_where_only_the_writing_differs(self, engine):
        """stands where only letter case, runs of spaces, closing punctuation, the ids and the days differ"""
        first = replace(OPEN, more=(*OPEN.more, ("addedNoteText", "With food."), ("reasonText", "Joint pain")))
        again = given(OPEN, NOVEMBER, name="IBUPROFEN 200 mg  oral tablet.", says=(("addedNoteText", "with food"), ("reasonText", "Joint  Pain;")))
        pod = self.told((first, {"told": "One tablet, as needed"}), (again, {"told": "one tablet,  as needed."}))
        for state, each in (("a-1", "12"), ("a-2", "13")):
            pod.add((URIRef(f"urn:x:version:{state}"), DCTERMS.identifier, Literal(each)))
        assert shows(pod, engine) == (0, set())

    @pytest.mark.parametrize("term, one, other", [("workflowStatus", "unknown", "Unknown"), ("addedNoteText", "take", "take?"), ("addedNoteText", "do not stop", "stop")])
    def test_asks_where_more_than_the_writing_differs(self, term, one, other):
        """asks where a word, a status or a question mark differs"""
        pod = self.told((replace(OPEN, more=(*OPEN.more, (term, one))), {}), (given(OPEN, NOVEMBER, says=((term, other),)), {}))
        assert shows(pod)[0] == 1

    ENDED = report("completed", "2018-02-01", "2026-11-05", made=NOVEMBER)

    @pytest.mark.parametrize("dated", [True, False], ids=["each asserted on its day", "the very same state again"])
    @on_engines("between, dose", [(ENDED, 1), (given(OPEN, NOVEMBER), 2)], ids=["stopped", "another dose"], rdflib=[0])
    def test_asks_where_the_source_comes_back_to_what_it_said(self, between, dose, dated, engine):
        """asks where the source said something else since, and then the same again, and holds once that is answered"""
        first = OPEN if dated else replace(OPEN, more=())
        last = given(OPEN, DECEMBER) if dated else replace(first, made=DECEMBER)
        pod = self.told((first, {}), (between, {"dose": dose}), (last, {} if dated else {"state": 0}))
        assert shows(pod, engine) == (1, {NO_STOP})
        pod.is_answered(CASCADE.StoppedTaking, "a")
        assert shows(pod, engine) == (0, set())
        pod.lists("a", given(OPEN, "2026-12-20"), custodian="north", dose=1)
        assert shows(pod, engine) == (0, set())

    def test_asks_where_the_source_said_it_stopped_under_another_name(self):
        """asks where the source said under another name that it stopped, and gives the use again under a third"""
        pod = self.told((OPEN, {}), (self.ENDED, {"as_": "b"}), (given(OPEN, DECEMBER), {"as_": "c"}))
        pod.joins("a", "b", "c")
        assert shows(pod)[0] == 1

    @pytest.mark.parametrize("day, asked", [("2026-03-01", False), (JUNE, True), (NOVEMBER, True)], ids=["an older one", "one of that day", "a newer one"])
    def test_stands_past_an_older_state_alone(self, day, asked):
        """stands where the other state is known to be older than the one the person was shown, and only there"""
        pod = self.told((OPEN, {}), (given(OPEN, day), {"dose": 2}), (given(OPEN, DECEMBER), {}))
        assert shows(pod)[0] == int(asked)

    @pytest.mark.parametrize("named", ["old", "rx"])
    def test_was_to_the_medicine_in_use_and_not_to_another_that_a_list_reaches_later(self, named):
        """reaches no other row where the list that joins the two had not reached both by then, whichever row it names"""
        pod = Medicines()
        pod.lists("b", given(LIST, "2026-08-01"), custodian="south")
        pod.lists("old", OPEN, custodian="north")
        pod.lists("rx", given(TAKEN, "2026-09-07"), custodian="east")
        assert shows(pod) == (2, {NOT_TAKEN})
        pod.is_answered(CASCADE.StoppedTaking, named)
        pod.lists("b", given(LIST, NOVEMBER), custodian="south")
        assert shows(pod) == (2, {NOT_TAKEN})
        pod.is_answered(CASCADE.StoppedTaking, named)
        pod.lists("b", given(LIST, DECEMBER), custodian="south")
        assert shows(pod) == (0, set())

    @on_engines("stated", [True, False], ids=["an asserted list", "a list of its file's day"], rdflib=[0])
    def test_leaves_a_prescription_that_was_not_asked_about(self, stated, engine):
        """leaves on the list a prescription written after the list that says not taken, when that list comes again: the
        question that the person answered was not about it"""
        pod, no = Medicines(), replace(LIST, made="2026-08-01", more=())
        pod.lists("b", no, custodian="south")
        pod.lists("old", replace(OPEN, made="2026-07-20", more=()), custodian="north")
        pod.lists("rx", order("active", "2026-09-07"), custodian="north")
        assert shows(pod, engine) == (2, {NOT_TAKEN})
        pod.is_answered(CASCADE.StoppedTaking, "old", "b")
        assert shows(pod, engine) == (1, set())
        if stated:
            pod.lists("b", given(no, NOVEMBER), custodian="south")
        else:
            pod.lists("b", replace(no, made=NOVEMBER), custodian="south", state=0)
        assert shows(pod, engine) == (2, {NOT_TAKEN})

    @on_engines("name", ["a", "b", "c"], ids=["the one in use", "the list that says not taken", "a list under a new name"], rdflib=[1])
    def test_that_was_put_in_later_stands_for_no_repeat(self, name, engine):
        """stands for no repeat, and no record agrees with it, where it was put into the pod after it was said (D1a): the
        person is asked here once, and not again"""
        pod = Medicines()
        pod.lists("a", OPEN, custodian="north", dose=1)
        pod.lists("b", LIST, custodian="south")
        pod.now = pod.now.replace(month=11, day=20)
        pod.is_answered(CASCADE.StoppedTaking, "a", "b")
        for answer in [s for s, p, o in pod.triples if p == CASCADE.verdict and o == CASCADE.StoppedTaking]:
            pod.add((answer, URIRef(PAV + "createdOn"), Literal("2026-12-30T08:00:00Z", datatype=XSD.dateTime)))
        assert shows(pod, engine) == (0, set())
        each, by = (OPEN, {"custodian": "north", "dose": 1}) if name == "a" else (LIST, {"custodian": "south"})
        pod.lists(name, given(each, DECEMBER), **by)
        assert shows(pod, engine) == (1, {NOT_TAKEN})
        pod.is_answered(CASCADE.StoppedTaking, *{"a", "b", name})
        pod.lists(name, given(each, "2026-12-20"), **by)
        assert shows(pod, engine) == (0, set())

    def test_was_not_about_a_record_that_the_person_did_not_see_named(self):
        """was not about a second record that says the very same and was in the pod by then, though one entry holds both"""
        pod = Medicines()
        for name in "ab":
            pod.lists(name, OPEN, custodian="north", dose=1)
        pod.joins("a", "b")
        pod.is_answered(CASCADE.StoppedTaking, "a")
        assert shows(pod) == (1, {NO_STOP})


TAKEN = report("active", "2018-02-01", made=JUNE, **asserted(JUNE))
PRESCRIBED, UNDATED = order("active", JUNE), replace(order("active", None), made=JUNE)
# The files of one or two hospitals, each record with the source that lists it.
FILES = {
    "a prescription and a list": {"a": (PRESCRIBED, "north"), "n": (LIST, "south")},
    "a prescription with no day and a list": {"a": (UNDATED, "north"), "n": (LIST, "south")},
    "a use with no start and a list": {"a": (replace(TAKEN, start=None), "north"), "n": (LIST, "south")},
    "two rows of one hospital and a list": {"a": (OPEN, "north"), "b": (PRESCRIBED, "north"), "n": (LIST, "south")},
    "an open use and a stopped prescription": {"a": (OPEN, "north"), "a2": (order("stopped", OCTOBER), "south")},
}


class TestTheSameFilesAgainAndAgain:
    """A question that was answered, when the same files come again · queries/derivations/news-of-a-medication.rq

    @rule currency C6h
    """

    @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
    @pytest.mark.parametrize("met", [True, False], ids=["had met", "had not met"])
    def test_ask_nothing_where_the_answer_came_between_them(self, met, engine):
        """ask nothing where the answer came when the one file had been given again and the other not yet, if the two had met before it"""
        pod, (use, _), (no, _) = Medicines(), *FILES["a use with no start and a list"].values()

        def brings(name, each, day, source):
            pod.lists(name, replace(each, made=day, more=(("assertedDate", as_written(day)),) if each.more else ()), custodian=source, dose=1)

        if met:
            brings("m", use, "2026-11-10", "north")
        brings("n", no, "2026-11-10", "south")
        brings("m", use, "2026-11-12", "north")
        brings("r", order("active", None, made="2026-11-01"), "2026-11-01", "west")
        pod.import_()
        pod.is_answered(CASCADE.Taking, "r")
        brings("n", no, "2026-11-12", "south")
        asked = {name_of(each["named"]) for each in pod.derived(engine, EVERYDAY).select(query("reads/review.rq")) if str(each["kind"]) in ASKING}
        assert ("m" in asked) == (not met)

    @pytest.mark.parametrize("files", FILES)
    @pytest.mark.parametrize("verdict, row", [("StoppedTaking", False), ("StoppedTaking", True), ("Taking", True)],
                             ids=["stopped, of all", "stopped, of one row", "taking, of one row"])
    @pytest.mark.parametrize("renamed", [False, True], ids=["on a later day", "under new names"])
    def test_ask_nothing_more(self, files, verdict, row, renamed):
        """ask at most once more, and nothing from the second time on, whichever row the answer named"""
        pod, rows, asked = Medicines(), {}, []

        def brings(time):
            for name, (each, source) in FILES[files].items():
                new = f"{name}v{time}" if renamed and time else name
                day = f"2026-11-{10 + time}"
                again = each if not time else replace(each, made=day, more=(("assertedDate", as_written(day)),) if each.more else ())
                pod.lists(new, again, custodian=source, dose=1)
                # The matcher joins neither a list that says no (M26) nor a prescription with no day (M15).
                key = new if each.status == "not-taken" or each == UNDATED else name[0]
                rows.setdefault(key, []).append(new) if new not in rows.get(key, []) else None
                if len(rows[key]) > 1:
                    pod.joins(*rows[key])

        def answers():
            store = pod.derived("oxigraph", EVERYDAY)
            item = {name_of(each["named"]) for each in store.select(query("reads/review.rq")) if str(each["kind"]) in ASKING}
            if not item:
                return 0
            one = next(names for key, names in sorted(rows.items()) if key[0] != "n" and item & set(names))
            pod.import_()
            pod.is_answered(CASCADE[verdict], *(one if row else item))
            return 1

        for time in range(5):
            brings(time)
            asked.append(answers())
        assert asked[0] == 1 and sum(asked[1:]) <= 1 and asked[2:] == [0, 0, 0], asked


class TestAnOlderStoppedTaking:
    """An answer that the person stopped taking a medicine, and a newer one on another row of it that says something else ·
    queries/derivations/answers-that-settle-a-question.rq

    @rule currency C6h
    """

    ENDED = report("completed", "2018-02-01", "2026-11-01", made=NOVEMBER)
    WITHDRAWN = given(OPEN, NOVEMBER, status="entered-in-error")

    def told(self, over, then, last):
        """North gives no end, south prescribes and east says that it is not taken; what the person answers, and north's next file."""
        pod = Medicines()
        pod.lists("north", OPEN, custodian="north")
        pod.lists("south", PRESCRIBED, custodian="south")
        pod.lists("east", LIST, custodian="east")
        assert shows(pod) == (2, {NOT_TAKEN})
        pod.is_answered(CASCADE.StoppedTaking, *over)
        assert shows(pod) == (0, set())
        if then is not None:
            pod.import_()
            pod.is_answered(then, "north")
            assert shows(pod) == (2, set())
        pod.lists("north", last, custodian="north")
        return pod

    @on_engines("last, listed, asked", [(ENDED, 1, STOPPED), (given(TAKEN, NOVEMBER), 2, NOT_TAKEN), (WITHDRAWN, 1, NOT_TAKEN)], ids=["ended", "active", "withdrawn"], rdflib=[0, 1, 2])
    @pytest.mark.parametrize("then", [CASCADE.Taking, CASCADE.NotSureIfTaking], ids=["taking", "not sure"])
    @pytest.mark.parametrize("over", [("south",), ("north", "south", "east")], ids=["of the prescription", "of all"])
    def test_takes_nothing_off_the_list_over_a_newer_answer(self, over, then, last, listed, asked, engine):
        """leaves the prescription listed and asked about once north's row leaves the question, and the next answer settles it

        Where north then says that the use ended, that stands beside the prescription too, and is the word it is asked by.
        """
        pod = self.told(over, then, last)
        assert shows(pod, engine) == (listed, {asked})
        pod.import_()
        pod.is_answered(CASCADE.StoppedTaking, "south")
        assert shows(pod, engine) == (listed - 1, set())
        pod.lists("east", given(LIST, "2026-11-05"), custodian="east")
        assert shows(pod, engine) == (listed - 1, set())

    def test_takes_it_off_where_nothing_newer_was_said(self):
        """takes the prescription off the list where the person said nothing since"""
        assert shows(self.told(("south",), None, self.ENDED)) == (0, set())

    def test_is_not_held_back_by_an_answer_on_another_medicine(self):
        """takes the prescription off the list though the person said since that they take a medicine of another code"""
        pod = self.told(("south",), None, self.ENDED)
        pod.lists("other", replace(PRESCRIBED, name="metformin 500 MG Oral Tablet", code=METFORMIN), custodian="south")
        pod.import_()
        pod.is_answered(CASCADE.Taking, "other")
        assert shows(pod) == (1, set())
