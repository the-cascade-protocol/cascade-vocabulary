"""When the records do not settle whether a medicine is taken: which status its entry reads, whether it is among the
medicines taken now, which word it carries and whether the person is asked. Every pair of records, in both orders of
import and under either's name."""

from dataclasses import dataclass, replace
from itertools import permutations, product

import pytest
from rdflib import RDF, Literal, URIRef

from contract import CASCADE, PROV, query
from test_entry_disagreements import IBUPROFEN, NAPROXEN, Clinics, name_of, record
from test_newest_document import EVERYDAY, SUBJECT, Document, as_written

STOPPED, NO_STOP, NOT_TAKEN, NO_STATUS = "one-stopped", "no-stop-date", "one-not-taken", "status-not-known"
EARLIER, JUNE, LATER = "2026-04-02", "2026-06-10", "2026-11-03"


def on_engines(names, cases, ids=None, rdflib=(0,)):
    """Each case on oxigraph, and those at the places `rdflib` on rdflib too, which is many times slower."""
    each = [(case if isinstance(case, tuple) else (case,), str(at) if ids is None else ids(case) if callable(ids) else ids[at]) for at, case in enumerate(cases)]
    return pytest.mark.parametrize(f"{names}, engine", [pytest.param(*case, "oxigraph", id=name) for case, name in each]
                                   + [pytest.param(*each[at][0], "rdflib", id=f"{each[at][1]}, on rdflib") for at in rdflib])


def read_on(path, today, wanted=None):
    """A read, as it is on a day, and of the entries of one status alone where one is asked for."""
    text = query(path)
    return (text if today is None else text.replace("?today { UNDEF }", f'?today {{ "{today}" }}')).replace(
        "(UNDEF UNDEF)", "(UNDEF UNDEF)" if wanted is None else f'(UNDEF "{wanted}")')


@dataclass(frozen=True)
class Medicine:
    """What a document says of a medicine: a prescription (`written`), or a report of its use (`start`, `stop`). Its author
    wrote the document on the day it was `made`, unless it is no `authored` one: an answer or an export, which says when it was
    made and not when what it holds was said. `times` are others it gives (test_newest_document.Document)."""
    status: str | None
    written: str | None = None
    start: str | None = None
    stop: str | None = None
    made: str | None = JUNE
    authored: bool = True
    times: tuple = ()
    reported: bool = False
    planned: tuple = ()
    more: tuple = ()
    name: str = "Ibuprofen 200 MG Oral Tablet"
    code: URIRef | None = IBUPROFEN


def order(status, written=JUNE, **more):
    return Medicine(status, written=written, **{"made": written or JUNE, **more})


def report(status, start=JUNE, stop=None, **more):
    return Medicine(status, start=start, stop=stop, reported=True, **{"made": stop or start or JUNE, **more})


def asserted(day):
    """That the source says when the report was asserted, whenever its file was made."""
    return {"more": (("assertedDate", as_written(day)),)}


class Medicines(Clinics):
    def says(self, name, each, state=None):
        """One import of one document that gives the record this state, or the very one that was brought in by that act."""
        words = f"{name} {self.acts if state is None else state}"
        self.import_(Document(words, made=each.made, authored=each.made if each.authored else None, of=name, **dict(each.times)))
        version = URIRef(f"urn:x:version:{words.replace(' ', '-')}")
        dates = {"prescriptionWrittenDate": each.written, "medicationUseStartDate": each.start, "medicationUseEndDate": each.stop}
        self.triples -= {(version, CASCADE.drugName, Literal(words))}
        self.add((version, CASCADE.patient, SUBJECT), (version, CASCADE.drugName, Literal(each.name)), *([(version, CASCADE.rxNormCode, each.code)] if each.code else []),
                 (version, CASCADE.prescribedOrReported, Literal("reportedUse" if each.reported else "prescribed")),
                 *((version, CASCADE[term], as_written(day)) for term, day in dates.items() if day),
                 *((version, CASCADE[term], value if isinstance(value, URIRef) else Literal(value)) for term, value in each.more))
        for step, day in enumerate(each.planned):
            dosage = URIRef(f"{version}#structured-dosage-{step}-{day}")
            self.add((version, CASCADE.structuredDosage, dosage), (dosage, CASCADE.dosageBoundsPeriodEnd, as_written(day)))
        if not each.reported:
            self.add((version, CASCADE.medicationRequestIntent, Literal("order")))
        if each.status is not None:
            self.add((version, CASCADE.workflowStatus, Literal(each.status)))
        return version

    def lists(self, name, each, custodian=None, server=None, dose=None, state=None, told="as told"):
        """The same, in a document a hospital keeps, or its server gave; the medicine is taken by a dose, with instructions. A
        node is named by what it says (N3)."""
        version, document, custody = self.says(name, each, state), URIRef(f"urn:x:document-{self.acts}-0"), URIRef(f"urn:x:custody-{self.acts}")
        if custodian:
            self.add((URIRef(f"urn:x:{custodian}"), RDF.type, CASCADE.Organization), (document, PROV.wasAttributedTo, URIRef(f"urn:x:{custodian}")),
                     (document, PROV.wasGeneratedBy, custody), (custody, PROV.qualifiedAssociation, URIRef(f"{custody}-by")),
                     (URIRef(f"{custody}-by"), PROV.hadRole, CASCADE.CustodianRole), (URIRef(f"{custody}-by"), PROV.agent, URIRef(f"urn:x:{custodian}")))
        if server:
            self.add((document, CASCADE.serverBaseUrl, Literal(server)))
        if dose:
            dosage = URIRef(f"{version}#structured-dosage-{dose}-{told.replace(' ', '-')}")
            quantity = URIRef(f"{dosage}-dosage-dose-quantity-{dose}")
            self.add((version, CASCADE.structuredDosage, dosage), (dosage, CASCADE.dosageText, Literal(told)),
                     (dosage, CASCADE.dosageDoseQuantity, quantity), (quantity, CASCADE.writtenValue if isinstance(dose, str) else CASCADE.decimalValue, Literal(dose)))

    def questions(self, engine="oxigraph"):
        """What the review asks of lists that give no stop date: each source, with the records it names."""
        asked = {}
        for each in self.derived(engine, EVERYDAY).select(query("reads/review.rq")):
            if str(each["kind"]) == NO_STOP:
                asked.setdefault(str(each["about"]).removeprefix("urn:x:"), set()).add(name_of(each["named"]))
        return asked

    def is_answered(self, verdict, *names):
        """A person's answer over the records, which names the document each is shown from (N16)."""
        store = self.derived("oxigraph", EVERYDAY)
        shown = {s: o for s, p, o in store.triples() if p == URIRef(CASCADE + "currentRevision")}
        judgment = self.judged(verdict, *map(record, names))
        revisions = {shown[record(name)] for name in names}
        self.add(*((judgment, PROV.wasDerivedFrom, o) for s, p, o in list(self.triples) if p == PROV.wasDerivedFrom and s in revisions))

    def medicine(self, engine="oxigraph", today=None):
        """Of the one entry, on a day: its status, whether it is among the medicines taken now, its words, and what the review
        asks, each with the records named."""
        store = self.derived(engine, EVERYDAY)
        [row] = store.select(read_on("reads/entries.rq", today))
        now = store.select(read_on("reads/entries.rq", today, "active"))
        words, asked = {}, {}
        for each in store.select(read_on("reads/disagreements.rq", today)):
            words.setdefault(str(each["disagreement"]), set()).update({name_of(each["record"]), name_of(each["other"])})
        for each in store.select(read_on("reads/review.rq", today)):
            if str(each["kind"]) in (STOPPED, NO_STOP, NOT_TAKEN, NO_STATUS):
                asked.setdefault(str(each["kind"]), set()).add(name_of(each["named"]))
        return Reads(str(row["status"]), len(list(now)) == 1, tuple(sorted(words)), tuple(sorted(asked))), name_of(row["lead"]), asked


@dataclass(frozen=True)
class Reads:
    status: str
    now: bool
    words: tuple = ()
    asked: tuple = ()


ACTIVE = Reads("active", True)
ACTIVE_STOPPED = Reads("active", True, (STOPPED,), (STOPPED,))
ACTIVE_NOT_TAKEN = Reads("active", True, (NOT_TAKEN,), (NOT_TAKEN,))
OPEN = Reads("unknown", True, (NO_STOP,), (NO_STOP,))
OPEN_NOT_TAKEN = Reads("unknown", True, (NO_STOP, NOT_TAKEN), (NOT_TAKEN,))
OPEN_STOPPED = Reads("unknown", True, (NO_STOP, STOPPED), (STOPPED,))
OVER = Reads("stopped", False)
HELD = Reads("paused", False)

# Each pair: the one of June, the other, and what the entry reads where the other is earlier, of the same day and later.
PRESCRIBED = order("active")
LISTED = report("active")
NO_STOP_GIVEN = report(None)
PAIRS = {
    **{(f"an active prescription and one {status}"): (PRESCRIBED, lambda day, status=status: order(status, day), expected)
       for status, expected in {
           "stopped": (ACTIVE, ACTIVE_STOPPED, ACTIVE_STOPPED), "on-hold": (ACTIVE, ACTIVE_STOPPED, ACTIVE_STOPPED),
           "cancelled": (ACTIVE,) * 3, "completed": (ACTIVE,) * 3, "unknown": (ACTIVE,) * 3, "draft": (ACTIVE,) * 3}.items()},
    "an active prescription and a report that it is taken": (PRESCRIBED, lambda day: report("active", day), (ACTIVE,) * 3),
    "an active prescription and a report with no stop": (PRESCRIBED, lambda day: report(None, day), (ACTIVE,) * 3),
    "an active prescription and a report that it ended": (
        PRESCRIBED, lambda day: report("completed", "2026-01-05", day), (ACTIVE, ACTIVE_STOPPED, ACTIVE_STOPPED)),
    "an active prescription of July and one of June, stopped, planned to run to December": (
        order("active", "2026-07-01"), lambda day: order("stopped", planned=("2026-12-15",), made=day), (ACTIVE_STOPPED,) * 3),
    "an active prescription of July and one of May, stopped, planned to run to June": (
        order("active", "2026-07-01"), lambda day: order("stopped", "2026-05-01", planned=("2026-05-20", JUNE), made=day), (ACTIVE,) * 3),
    "an active prescription of July and one of May, stopped, of two steps, the last planned to run to August": (
        order("active", "2026-07-01"), lambda day: order("stopped", "2026-05-01", planned=(JUNE, "2026-08-01"), made=day), (ACTIVE_STOPPED,) * 3),
    "an active prescription and a report on hold": (PRESCRIBED, lambda day: report("on-hold", day), (ACTIVE_STOPPED,) * 3),
    "an active prescription and a report that it was not taken": (PRESCRIBED, lambda day: report("not-taken", day), (ACTIVE, ACTIVE_NOT_TAKEN, ACTIVE_NOT_TAKEN)),
    "an active prescription and a list that says in words that it is not taken": (
        PRESCRIBED, lambda day: report("not taking", day), (ACTIVE, ACTIVE_NOT_TAKEN, ACTIVE_NOT_TAKEN)),
    "an active prescription and a list of that day that says it is not taken since January": (
        PRESCRIBED, lambda day: report("not-taken", "2026-01-05", made=day), (ACTIVE, ACTIVE_NOT_TAKEN, ACTIVE_NOT_TAKEN)),
    "an active prescription and a list of that day that says it was not taken until May": (
        PRESCRIBED, lambda day: report("not-taken", "2026-01-05", "2026-05-05", made=day), (ACTIVE,) * 3),
    "a report that it is taken and one that it was not": (
        LISTED, lambda day: report("not-taken", day), (ACTIVE, ACTIVE_NOT_TAKEN, ACTIVE_NOT_TAKEN)),
    "a report that it is taken since 2018 and one that it was not": (
        report("active", "2018-01-01", made=JUNE), lambda day: report("not-taken", day), (ACTIVE, ACTIVE_NOT_TAKEN, ACTIVE_NOT_TAKEN)),
    "a report with no stop and one that it was not taken": (
        NO_STOP_GIVEN, lambda day: report("not-taken", day), (OPEN, OPEN_NOT_TAKEN, OPEN_NOT_TAKEN)),
    **{f"a report that it is taken and a prescription {status}": (LISTED, lambda day, status=status: order(status, day), expected)
       for status, expected in {
           "stopped": (ACTIVE, ACTIVE_STOPPED, ACTIVE_STOPPED), "on-hold": (ACTIVE, ACTIVE_STOPPED, ACTIVE_STOPPED),
           "cancelled": (ACTIVE,) * 3, "completed": (ACTIVE,) * 3, "unknown": (ACTIVE,) * 3}.items()},
    "a report that it is taken and one that it ended": (
        LISTED, lambda day: report("completed", "2026-01-05", day), (ACTIVE, ACTIVE_STOPPED, OVER)),
    "a report that it is taken since 2018 and a list of a course that ended in 2019": (
        report("active", "2018-01-01", made=JUNE), lambda day: report("completed", "2018-01-01", "2019-03-01", made=day), (ACTIVE,) * 3),
    "a report that it is taken, with no start, and a list of a course that ended in 2019": (
        report("active", None), lambda day: report("completed", "2018-01-01", "2019-03-01", made=day), (ACTIVE,) * 3),
    "a report that it is taken and one on hold": (LISTED, lambda day: report("on-hold", day), (ACTIVE_STOPPED,) * 3),
    "a report that it is taken and one that it was stopped": (
        LISTED, lambda day: report("stopped", "2026-01-05", day), (ACTIVE, ACTIVE_STOPPED, ACTIVE_STOPPED)),
    **{f"a report with no stop and a prescription {status}": (NO_STOP_GIVEN, lambda day, status=status: order(status, day), expected)
       for status, expected in {
           "active": (ACTIVE,) * 3, "stopped": (OPEN, OPEN_STOPPED, OPEN_STOPPED), "on-hold": (OPEN, OPEN_STOPPED, OPEN_STOPPED),
           "cancelled": (OPEN,) * 3, "completed": (OPEN,) * 3, "unknown": (OPEN,) * 3}.items()},
    "a report with no stop and one that it is taken": (NO_STOP_GIVEN, lambda day: report("active", day), (ACTIVE,) * 3),
    "two reports with no stop": (NO_STOP_GIVEN, lambda day: report(None, day), (OPEN,) * 3),
    "a report with no stop and one that it ended": (
        NO_STOP_GIVEN, lambda day: report("completed", "2026-01-05", day), (OPEN, OPEN_STOPPED, OVER)),
    "a report with no stop and one that it was stopped": (
        NO_STOP_GIVEN, lambda day: report("stopped", "2026-01-05", day), (OPEN, OPEN_STOPPED, OPEN_STOPPED)),
    "a report with no stop and a newer list of a course that ended before it": (
        NO_STOP_GIVEN, lambda day: report("completed", "2026-01-05", "2026-02-05", made=day), (OPEN,) * 3),
    "a report since 2018 with no stop and a list of a course that ended in 2019": (
        report(None, "2018-01-01", made=JUNE), lambda day: report("completed", "2018-01-01", "2019-03-01", made=day), (OPEN_STOPPED,) * 3),
    "a report since 2018 with no stop and a list, of that day, of a course that ended in August": (
        report(None, "2018-01-01", made=JUNE), lambda day: report("completed", "2018-01-01", "2026-08-01", made=day),
        (OPEN_STOPPED, OPEN_STOPPED, OVER)),
    "a report that it is taken, asserted in January in a file of June, and one that it was not": (
        report("active", "2018-01-01", made=JUNE, **asserted("2026-01-15")), lambda day: report("not-taken", None, made=day), (ACTIVE_NOT_TAKEN,) * 3),
    "an active prescription and a report that it was not taken, asserted in March": (
        PRESCRIBED, lambda day: report("not-taken", None, made=day, **asserted("2026-03-01")), (ACTIVE,) * 3),
    "an active prescription and a report that it was not taken, asserted in that year": (
        PRESCRIBED, lambda day: report("not-taken", None, made=day, **asserted("2026")), (ACTIVE_NOT_TAKEN,) * 3),
    "a report since 2018 with no stop, asserted in January 2019, and a list of a course that ended that March": (
        report(None, "2018-01-01", made=JUNE, **asserted("2019-01-10")),
        lambda day: report("completed", "2018-01-01", "2019-03-01", made=day), (OPEN_STOPPED, OPEN_STOPPED, OVER)),
    "a report since 2018 with no stop, asserted in the year of the stop, and a list of a course that ended that March": (
        report(None, "2018-01-01", made=JUNE, **asserted("2019")),
        lambda day: report("completed", "2018-01-01", "2019-03-01", made=day), (OPEN_STOPPED, OPEN_STOPPED, OVER)),
}
CASES = [pytest.param(one, other(day), reads, swapped, turned, id=f"{name}, {when}, {'ba'[not swapped]} first named{', turned' if turned else ''}")
         for name, (one, other, expected) in PAIRS.items()
         for (when, day), reads in zip([("earlier", EARLIER), ("the same day", JUNE), ("later", LATER)], expected)
         for swapped, turned in product([False, True], repeat=2)]


def told(one, other, names=("a", "b"), turned=False):
    pod, records = Medicines(), list(zip(names, (one, other)))
    for name, each in reversed(records) if turned else records:
        pod.says(name, each)
    pod.joins(*names)
    return pod


SINGLE = {
    "a report with a start and no stop": (NO_STOP_GIVEN, OPEN),
    "one whose source does not know the status": (report("unknown"), OPEN),
    "one that states only a time of use, which is no start": (
        report(None, None, more=(("medicationUseTime", JUNE),)), Reads("unknown", False)),
    "one with a stop and no status": (report(None, JUNE, LATER), Reads("unknown", False)),
    "one meant for later": (report("intended"), Reads("unknown", False)),
    "one that says no medication is known": (
        report(None, more=(("noneKnownCode", URIRef("http://snomed.info/id/787481004")),)), Reads("unknown", False)),
    "one stated as absent": (report(None, more=(("statedAbsent", True),)), Reads("stated-absent", False)),
    "one on hold": (report("on-hold"), Reads("paused", False)),
    "one that ended": (report("completed", JUNE, LATER), OVER),
    "one not taken": (report("not-taken"), Reads("not-taken", False)),
    "a prescription with no stop and no status": (order(None, start=JUNE), Reads("unknown", False)),
    "a prescription stopped": (order("stopped"), OVER),
    "an active prescription": (PRESCRIBED, ACTIVE),
}


def export(each):
    """The same in a file that says when it was made, and not when what it holds was said."""
    return replace(each, authored=False)


AUGUST, OCTOBER, NOVEMBER, DECEMBER = "2026-08-01", "2026-10-01", "2026-11-01", "2026-12-02"
SINCE_2018 = "2018-01-01"
TAKEN_IN_JANUARY = report("active", None, made=NOVEMBER, more=(("medicationUseTime", as_written("2026-01-05")),))
TAKEN = report("active", SINCE_2018, made=NOVEMBER, **asserted(NOVEMBER))
ENDED = report("completed", SINCE_2018, AUGUST, made=OCTOBER, **asserted(OCTOBER))
# Each pair: a report in use, one that is not, and what the entry reads, whichever file is the newer.
SAID = {
    "his own list says it is taken, and a later answer that it was stopped, on no day": (
        TAKEN, export(report("stopped", None, made=DECEMBER)), ACTIVE_STOPPED),
    "a list, and a later answer that it is on hold, on no day": (TAKEN, export(report("on-hold", None, made=DECEMBER)), ACTIVE_STOPPED),
    "a list with no stop, and a later answer that it was stopped, on no day": (
        report(None, SINCE_2018, made=NOVEMBER, **asserted(NOVEMBER)), export(report("stopped", None, made=DECEMBER)), OPEN_STOPPED),
    "an export that says it is taken, on no day, and an older list that it is not": (
        export(report("active", SINCE_2018, made="2026-10-02")), report("not-taken", None, made=OCTOBER, **asserted(OCTOBER)), ACTIVE_NOT_TAKEN),
    "an export that says it was taken on a day of January, and an older list that it is not taken": (
        export(TAKEN_IN_JANUARY), report("not-taken", None, made=OCTOBER, **asserted(OCTOBER)), ACTIVE_NOT_TAKEN),
    "the same, asserted after that list": (
        export(replace(TAKEN_IN_JANUARY, more=(*TAKEN_IN_JANUARY.more, *asserted(NOVEMBER)["more"]))),
        report("not-taken", None, made=OCTOBER, **asserted(OCTOBER)), ACTIVE),
    "the same, in a document its author wrote after that list": (TAKEN_IN_JANUARY, report("not-taken", None, made=OCTOBER, **asserted(OCTOBER)), ACTIVE),
    "two exports that say no day": (
        export(report("active", SINCE_2018, made=OCTOBER)), export(report("stopped", None, made=DECEMBER)), ACTIVE_STOPPED),
    "an export that says it is taken, on no day, and a list of a course that ended before it": (
        export(report("active", SINCE_2018, made=NOVEMBER)), ENDED, ACTIVE_STOPPED),
    "a list, and a later export of a course that ended before it, on no day": (
        TAKEN, export(report("completed", SINCE_2018, AUGUST, made=DECEMBER)), ACTIVE),
    "a list, and a later export of a course that ended after it, which was said no sooner": (
        TAKEN, export(report("completed", SINCE_2018, "2026-11-15", made=DECEMBER)), OVER),
    "an export made before a list that it ended, which says it is taken on no day": (
        export(report("active", SINCE_2018, made=JUNE)), ENDED, OVER),
    "an export made before a list that it is not taken, on no day": (
        TAKEN, export(report("not-taken", None, made=OCTOBER)), ACTIVE),
    "a source that still gave it as taken, in an answer after a list that it ended": (
        replace(report("active", SINCE_2018, made=None), authored=False, times=(("answered", NOVEMBER), ("changed", "2026-07-01"))), ENDED, ACTIVE_STOPPED),
    "a document of November whose entry its author wrote in January, and a later list that it ended": (
        report("active", SINCE_2018, made=NOVEMBER, more=(("recordedDate", as_written("2026-01-05")),)),
        report("completed", SINCE_2018, AUGUST, made=DECEMBER, **asserted(DECEMBER)), ACTIVE_STOPPED),
}


# Of a use that is to end, or ended, on the 8th of January, on three days: before it, on it and after.
ENDS, BEFORE, AFTER = "2027-01-08", "2027-01-02", "2027-01-09"
UNTIL_THEN = report("unknown", "2026-12-28", ENDS, made="2026-12-28")
MAY_RUN = Reads("unknown", True, (NO_STATUS,))
NOT_LISTED = Reads("unknown", False)
TO_AN_END = {
    "one whose status is unknown": (UNTIL_THEN, MAY_RUN, MAY_RUN, NOT_LISTED),
    "one with no status": (replace(UNTIL_THEN, status=None), MAY_RUN, MAY_RUN, NOT_LISTED),
    "one with no start": (replace(UNTIL_THEN, start=None), MAY_RUN, MAY_RUN, NOT_LISTED),
    "one to an end in that month": (replace(UNTIL_THEN, stop="2027-01"), MAY_RUN, MAY_RUN, MAY_RUN),
    "one to an end in the year before": (replace(UNTIL_THEN, stop="2026"), NOT_LISTED, NOT_LISTED, NOT_LISTED),
    "one that says it is taken": (replace(UNTIL_THEN, status="active"), ACTIVE, ACTIVE, ACTIVE),
    "one that says it is no longer taken": (replace(UNTIL_THEN, status="completed"), OVER, OVER, OVER),
    "one that starts on that day": (replace(UNTIL_THEN, start=ENDS, stop="2027-02-08"), NOT_LISTED, MAY_RUN, MAY_RUN),
    "one that starts in that month": (replace(UNTIL_THEN, start="2027-01", stop="2027-02-08"), MAY_RUN, MAY_RUN, MAY_RUN),
    "one whose start is after its end": (replace(UNTIL_THEN, start="2027-03-01"), MAY_RUN, MAY_RUN, NOT_LISTED),
    "one meant for later": (replace(UNTIL_THEN, status="intended"), NOT_LISTED, NOT_LISTED, NOT_LISTED),
    "one stated as absent": (replace(UNTIL_THEN, more=(("statedAbsent", True),)), *(Reads("stated-absent", False),) * 3),
    "a prescription": (order("unknown", stop=ENDS), NOT_LISTED, NOT_LISTED, NOT_LISTED),
}
# Each other record beside that one, and what the entry reads before that end and after it.
BESIDE_ONE_TO_AN_END = {
    "a newer prescription stopped": (order("stopped", "2026-12-30"), Reads("stopped", True, (STOPPED, NO_STATUS), (STOPPED,)), OVER),
    "a prescription stopped before it began": (order("stopped", JUNE), MAY_RUN, NOT_LISTED),
    "a newer list that it ended": (report("completed", "2026-12-28", "2026-12-30"), OVER, OVER),
    "a list of a course that ended in June": (report("completed", "2026-05-01", JUNE), MAY_RUN, NOT_LISTED),
    "a newer answer that it was stopped, on no day": (
        export(report("stopped", None, made="2026-12-30")), Reads("stopped", True, (STOPPED, NO_STATUS), (STOPPED,)), OVER),
    "a newer list that it is not taken": (
        report("not-taken", None, made="2026-12-30"), Reads("unknown", True, (NOT_TAKEN, NO_STATUS), (NOT_TAKEN,)), NOT_LISTED),
    "a newer prescription completed": (order("completed", "2026-12-30"), MAY_RUN, NOT_LISTED),
    "an active prescription": (order("active", JUNE), ACTIVE, ACTIVE),
    "a list with no stop": (NO_STOP_GIVEN, OPEN, OPEN),
    "a newer one to an end that is past": (report("unknown", "2026-12-28", "2026-12-30"), MAY_RUN, NOT_LISTED),
    "one that starts after that end": (report("unknown", "2027-01-09", "2027-02-08", made=BEFORE), MAY_RUN, MAY_RUN),
    "one that starts later still": (report("unknown", "2027-03-01", "2027-03-08", made=BEFORE), MAY_RUN, NOT_LISTED),
}


class Apart:
    """Medicines in entries of their own, and what each reads."""

    def apart(self, *said, **more):
        pod = Medicines()
        for name, each in said:
            pod.lists(name, each, **more)
        return pod

    def words(self, pod, engine="oxigraph"):
        """Of each record that leads an entry: its status, whether it is taken now, its words; and what the review names."""
        store = pod.derived(engine, EVERYDAY)
        lead = {row["entry"]: name_of(row["lead"]) for row in store.select(query("reads/entries.rq"))}
        now = {row["entry"] for row in store.select(query("reads/entries.rq").replace("(UNDEF UNDEF)", '(UNDEF "active")'))}
        said, asked = {}, {}
        for row in store.select(query("reads/disagreements.rq")):
            said.setdefault(row["entry"], set()).add(str(row["disagreement"]))
        for row in store.select(query("reads/review.rq")):
            if str(row["kind"]) in (STOPPED, NO_STOP, NOT_TAKEN):
                asked.setdefault(str(row["kind"]), set()).add(name_of(row["named"]))
        return {name: (entry in now, tuple(sorted(said.get(entry, ())))) for entry, name in lead.items()}, asked

    def items(self, pod, engine="oxigraph"):
        """Each item of the review that asks whether a medicine is taken, by its kind and the records it names."""
        named = {}
        for row in pod.derived(engine, EVERYDAY).select(query("reads/review.rq")):
            if str(row["kind"]) in (STOPPED, NO_STOP, NOT_TAKEN):
                named.setdefault((str(row["kind"]), row["about"]), set()).add(name_of(row["named"]))
        return sorted((kind, tuple(sorted(names))) for (kind, _), names in named.items())


class TestAMedicineTheRecordsDoNotSettle:
    """A medicine the records do not settle · queries/derivations/medications-put-aside-by-one-in-use.rq,
    stopped-beside-in-use.rq, reports-that-give-no-stop-date.rq, medications-listed-as-taken.rq, queries/reads/

    @rule currency C6h
    """

    class TestGivenTwoRecords:
        """given two records of one medicine"""

        @pytest.mark.parametrize("one, other, reads, swapped, turned", CASES)
        def test_reads_as_the_table_says(self, one, other, reads, swapped, turned):
            """reads as the table says, in either order of import and under either name"""
            assert told(one, other, ("b", "a") if swapped else ("a", "b"), turned).medicine()[0] == reads

        @pytest.mark.parametrize("one, other, reads", [
            (one, other(day), reads) for one, other, expected in PAIRS.values() for day, reads in zip((EARLIER, JUNE, LATER), expected)])
        def test_reads_the_same_on_rdflib(self, one, other, reads):
            """reads the same on rdflib too"""
            assert told(one, other).medicine("rdflib")[0] == reads

    class TestGivenAReportThatSaysNoDayOfItsOwn:
        """given two reports, of which one may not say on which day it was said · queries/derivations/reports-of-use-said-on.rq,
        reports-not-known-to-follow.rq"""

        @pytest.mark.parametrize("swapped, turned", product([False, True], repeat=2))
        @on_engines("in_use, over, reads", list(SAID.values()), ids=list(SAID), rdflib=[0, 3])
        def test_keeps_it_listed_and_asks_once(self, in_use, over, reads, swapped, turned, engine):
            """keeps the medicine listed, marked and asked about once where their order is not known, in either order of import"""
            pod = told(in_use, over, ("b", "a") if swapped else ("a", "b"), turned)
            found, _, asked = pod.medicine(engine)
            assert (found, asked) == (reads, {word: {"a", "b"} for word in reads.asked})

    class TestGivenOneRecord:
        """given one record"""

        @pytest.mark.parametrize("each, reads", SINGLE.values(), ids=SINGLE)
        def test_reads_as_the_table_says(self, each, reads):
            """reads as the table says"""
            pod = Medicines()
            pod.says("a", each)
            assert pod.medicine()[0] == reads

        @pytest.mark.parametrize("term, value", [
            ("dosageBoundsPeriodEnd", as_written(LATER)), ("dosageBoundsDuration", URIRef("urn:x:ten-days")),
            ("dosageBoundsRangeHigh", URIRef("urn:x:ten-days")), ("dosageCount", Literal(20))])
        def test_does_not_list_a_course_whose_length_its_source_states(self, term, value):
            """does not list a course whose length its source states: the source said how long, so a stop left out says less"""
            pod = Medicines()
            version, dosage = pod.says("a", NO_STOP_GIVEN), URIRef("urn:x:dosage")
            pod.add((version, CASCADE.structuredDosage, dosage), (dosage, CASCADE[term], value))
            assert pod.medicine()[0] == Reads("unknown", False)

        @pytest.mark.parametrize("lengths, reads", [((5, None), OPEN), ((5, 7), Reads("unknown", False))], ids=["the last has none", "each has one"])
        def test_lists_a_taper_unless_each_step_states_its_length(self, lengths, reads):
            """lists a taper unless each of its steps states its length: two a day for five days, then one a day, goes on"""
            pod = Medicines()
            version = pod.says("a", NO_STOP_GIVEN)
            for step, count in enumerate(lengths, 1):
                dosage = URIRef(f"urn:x:dosage-{step}")
                pod.add((version, CASCADE.structuredDosage, dosage), (dosage, CASCADE.dosageSequence, Literal(step)),
                        *([(dosage, CASCADE.dosageCount, Literal(count))] if count else []))
            assert pod.medicine()[0] == reads

    class TestGivenAReportOfAUseThatIsToEnd:
        """given a report that does not know whether the medicine is taken, and gives the day its use ends ·
        queries/derivations/reports-that-may-still-run.rq"""

        @on_engines("each, before, that_day, after", list(TO_AN_END.values()), ids=list(TO_AN_END), rdflib=[0, 1])
        def test_lists_it_until_that_day_is_past(self, each, before, that_day, after, engine):
            """lists it, marked that its status is not known, until that day is past, and asks nothing"""
            pod = Medicines()
            pod.says("a", each)
            assert [pod.medicine(engine, day)[0] for day in (BEFORE, ENDS, AFTER)] == [before, that_day, after]

        @pytest.mark.parametrize("swapped, turned", list(product([False, True], repeat=2)))
        @on_engines("other, before, after", list(BESIDE_ONE_TO_AN_END.values()), ids=list(BESIDE_ONE_TO_AN_END), rdflib=[0, 2, 4])
        def test_says_what_another_record_says_until_then(self, other, before, after, swapped, turned, engine):
            """says beside it until then that another record of it was stopped, in either order of import"""
            pod = told(UNTIL_THEN, other, ("b", "a") if swapped else ("a", "b"), turned)
            assert [pod.medicine(engine, day)[0] for day in (BEFORE, AFTER)] == [before, after]

        @on_engines("verdict", [CASCADE.Taking, CASCADE.StoppedTaking, CASCADE.NotSureIfTaking], ids=name_of, rdflib=[1])
        def test_leaves_the_list_once_the_person_says_they_stopped(self, verdict, engine):
            """leaves the list before then once the person says that they stopped taking it"""
            pod = Medicines()
            pod.says("a", UNTIL_THEN)
            pod.is_answered(verdict, "a")
            assert pod.medicine(engine, BEFORE)[0] == replace(MAY_RUN, now=verdict != CASCADE.StoppedTaking)

        @pytest.mark.parametrize("day, marked", [(BEFORE, True), (AFTER, False)])
        @pytest.mark.parametrize("status", ["unknown", None])
        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_asks_beside_a_list_that_says_it_is_not_taken(self, day, marked, status, engine):
            """asks whether it is taken beside a list, in another entry, that says it is not, and no more once that day is past"""
            pod = Medicines()
            pod.says("a", replace(UNTIL_THEN, status=status))
            pod.says("b", report("not-taken", None, made="2026-12-30"))
            store = pod.derived(engine, EVERYDAY)
            asked = {(str(each["kind"]), name_of(each["named"])) for each in store.select(read_on("reads/review.rq", day))
                     if str(each["kind"]) in (STOPPED, NO_STOP, NOT_TAKEN, NO_STATUS)}
            said = {str(each["disagreement"]) for each in store.select(read_on("reads/disagreements.rq", day))}
            assert (asked, said) == (({(NOT_TAKEN, "a"), (NOT_TAKEN, "b")}, {NOT_TAKEN, NO_STATUS}) if marked else (set(), set()))

    class TestGivenAListThatSaysItIsNotTaken(Apart):
        """given a list that says a medicine is not taken, which no matcher joins with one that is (M26)"""

        @pytest.mark.parametrize("turned", [False, True])
        @on_engines("day, marked", [(EARLIER, False), (JUNE, True), (LATER, True)], rdflib=[1])
        def test_marks_the_prescription_of_another_entry(self, day, marked, turned, engine):
            """marks an active prescription of the same code in another entry, unless it was written after the list"""
            said = [("a", PRESCRIBED), ("b", report("not-taken", day))]
            entries, asked = self.words(self.apart(*(reversed(said) if turned else said)), engine)
            assert entries == {"a": (True, (NOT_TAKEN,) if marked else ()), "b": (False, ())}
            assert asked == ({NOT_TAKEN: {"a", "b"}} if marked else {})

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        @pytest.mark.parametrize("one", [PRESCRIBED, report("active", "2018-01-01", made=JUNE)], ids=["a prescription", "a list"])
        @pytest.mark.parametrize("more", [{}, asserted(EARLIER)], ids=["with a stop date", "asserted on a day"])
        def test_reads_when_it_was_said_beside_another_medicine(self, one, more, engine):
            """marks none for a list older than the one in use, also in a pod where another medicine has a stop date, or says when it was asserted"""
            pod = self.apart(("a", one), ("b", report("not-taken", None, made=EARLIER)), ("c", report("stopped", EARLIER, LATER, **more)))
            version = next(each for each in pod.triples if "c" in name_of(each[0]).split("-") and each[1] == CASCADE.rxNormCode)
            pod.triples -= {version}
            assert self.words(pod, engine)[0]["a"] == (True, ())

        def test_marks_none_for_a_cancelled_prescription(self):
            """marks none for a prescription that was cancelled, which was "withdrawn before any administrations have occurred\""""
            assert self.words(self.apart(("a", PRESCRIBED), ("b", order("cancelled", LATER))))[0]["a"] == (True, ())

        def test_marks_none_for_what_the_person_entered(self):
            """marks none for what the person entered as not taken: it is their own word"""
            pod = self.apart(("a", PRESCRIBED))
            held = set(pod.triples)
            pod.says("b", report("not-taken", LATER))
            pod.triples -= {each for each in pod.triples - held if each[1] == PROV.wasDerivedFrom}
            assert self.words(pod)[0]["a"] == (True, ())

        def test_marks_none_of_another_code(self):
            """marks none of another code"""
            pod = self.apart(("a", PRESCRIBED))
            version = pod.says("b", report("not-taken", LATER))
            pod.triples -= {(version, CASCADE.rxNormCode, IBUPROFEN)}
            assert self.words(pod)[0]["a"] == (True, ())

        def test_asks_once_beside_a_stopped_one(self):
            """asks one question of a medicine that another record says was stopped and a third says is not taken, naming all"""
            pod = self.apart(("a", PRESCRIBED), ("b", order("stopped", LATER)), ("c", report("not-taken", LATER)))
            pod.joins("a", "b")
            entries, asked = self.words(pod)
            assert (entries["a"], asked) == ((True, (NOT_TAKEN, STOPPED)), {STOPPED: {"a", "b", "c"}})
            pod.is_answered(CASCADE.Taking, "a")
            assert self.words(pod)[1] == {STOPPED: {"a", "b", "c"}}
            pod.is_answered(CASCADE.Taking, "a", "b")
            assert self.words(pod)[1] == {}

        THREE = (("a", PRESCRIBED), ("b", report(None, "2018-01-01", made=JUNE)), ("c", report("not-taken", None, made=LATER)))

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        @pytest.mark.parametrize("order_of", list(permutations(range(3))), ids=str)
        def test_asks_one_question_of_a_medicine_in_two_entries(self, order_of, engine):
            """asks one question of a medicine that two entries hold, naming the records of both"""
            pod = self.apart(*(self.THREE[each] for each in order_of))
            assert self.items(pod, engine) == [(NOT_TAKEN, ("a", "b", "c"))]

        def test_asks_it_as_stopped_when_one_of_the_entries_has_a_stopped_record(self):
            """asks it as one that was stopped when a record of either entry says so, which stands beside both, about the one of the least name"""
            pod = self.apart(*self.THREE, ("d", order("stopped", LATER)))
            pod.joins("a", "d")
            assert self.items(pod) == [(STOPPED, ("a", "b", "c", "d"))]
            store = pod.derived("oxigraph", EVERYDAY)
            entry = {name_of(s): o for s, p, o in store.triples() if p == CASCADE.inEntry}
            assert {row["about"] for row in store.select(query("reads/review.rq")) if str(row["kind"]) == STOPPED} == {min(entry["a"], entry["b"])}

        @on_engines("verdict", [CASCADE.Taking, CASCADE.StoppedTaking, CASCADE.NotSureIfTaking], ids=name_of, rdflib=[1])
        @pytest.mark.parametrize("answered", ["a", "b"])
        def test_settles_it_by_an_answer_over_one_entry(self, answered, verdict, engine):
            """is settled for both entries by an answer over the records of either alone"""
            pod = self.apart(*self.THREE)
            pod.is_answered(verdict, answered)
            listed = verdict != CASCADE.StoppedTaking
            assert self.items(pod, engine) == []
            entries = self.words(pod, engine)[0]
            assert (entries["a"][0], entries["b"][0]) == (listed, listed)

        @on_engines("name, each", [
            ("a", order("active", "2026-06-11", made="2026-12-01")), ("b", report(None, "2018-01-02", made="2026-12-01")), ("d", order("active", "2026-12-02"))],
            ids=["the answered one", "the other entry's", "another prescription"], rdflib=[1])
        def test_asks_again_once_a_source_says_something_new_of_any(self, name, each, engine):
            """asks again, and lists both again, once a source says something new of any record of either, named or not"""
            pod = self.apart(*self.THREE)
            pod.is_answered(CASCADE.StoppedTaking, "a")
            pod.says(name, each)
            if name == "d" and not each.reported:
                pod.says("c", report("not-taken", None, made="2026-12-03"))
            entries = self.words(pod, engine)[0]
            assert (len(self.items(pod, engine)), entries["a"][0], entries["b"][0]) == (1, True, True)

        @pytest.mark.parametrize("verdict, asked", [(CASCADE.StoppedTaking, False), (CASCADE.Taking, True), (CASCADE.NotSureIfTaking, True)], ids=["stopped taking", "taking", "not sure"])
        def test_asks_when_the_list_comes_after_the_answer(self, verdict, asked):
            """asks when the list comes after the person answered, unless they said that they stopped taking it, which it agrees with"""
            pod = self.apart(*self.THREE[:1])
            pod.is_answered(verdict, "a")
            pod.says(*self.THREE[2])
            assert self.items(pod) == ([(NOT_TAKEN, ("a", "c"))] if asked else [])
            assert self.words(pod)[0]["a"] == (asked, (NOT_TAKEN,))

        def test_settles_no_entry_by_an_answer_over_the_list_alone(self):
            """settles nothing by an answer over the list that says it is not taken, which is no medicine listed as taken"""
            pod = self.apart(*self.THREE)
            pod.is_answered(CASCADE.StoppedTaking, "c")
            assert self.items(pod) == [(NOT_TAKEN, ("a", "b", "c"))]

        def test_lists_both_again_by_a_newer_answer_over_the_other(self):
            """lists both again by a newer answer, over the other entry, that the person takes it"""
            pod = self.apart(*self.THREE)
            pod.is_answered(CASCADE.StoppedTaking, "a")
            pod.import_()
            pod.is_answered(CASCADE.Taking, "b")
            entries = self.words(pod)[0]
            assert (self.items(pod), entries["a"][0], entries["b"][0]) == ([], True, True)

        def test_answers_two_entries_with_no_such_list_one_by_one(self):
            """answers two entries of one code one by one where no list says that it is not taken"""
            pod = self.apart(("a", NO_STOP_GIVEN), ("b", report(None, "2018-01-01", made=JUNE)))
            pod.is_answered(CASCADE.StoppedTaking, "a")
            entries = self.words(pod)[0]
            assert (self.items(pod), entries["a"][0], entries["b"][0]) == ([(NO_STOP, ("b",))], False, True)

        @on_engines("verdict", [CASCADE.Taking, CASCADE.StoppedTaking, CASCADE.NotSureIfTaking], ids=name_of, rdflib=[1])
        def test_asks_once_until_a_list_says_something_new(self, verdict, engine):
            """asks once, and not again when the next list says the same under another name; it does when that says something new,
            but not of a person who says so too"""
            pod, unread = self.apart(("a", PRESCRIBED), ("b", report("not-taken")), custodian="hospital"), (True, (NOT_TAKEN,))
            pod.is_answered(verdict, "a", "b")
            answered = (verdict != CASCADE.StoppedTaking, (NOT_TAKEN,))
            assert self.words(pod, engine)[0]["a"] == answered
            pod.lists("c", report("not-taken", made=LATER), custodian="hospital")
            entries, asked = self.words(pod, engine)
            assert (entries["a"], asked) == (answered, {})
            pod.lists("d", report("not-taken", "2026-06-11", made=LATER), custodian="hospital")
            entries, asked = self.words(pod, engine)
            assert (entries["a"], asked) == ((answered, {}) if verdict == CASCADE.StoppedTaking else (unread, {NOT_TAKEN: {"a", "b", "c", "d"}}))

    class TestGivenOneStoppedInAnotherEntry(Apart):
        """given a record that a medicine was stopped, in an entry of its own, as no matcher joins a prescription of no day (M15)"""

        NO_DAY = order("stopped", None)
        OTHERS = order("active", code=NAPROXEN, name="Naproxen 500 MG Oral Tablet")

        def one_list(self, pod, *names):
            """That the first of the records was given in the document that gave each of the others."""
            [document] = {o for s, p, o in pod.triples if p == PROV.wasDerivedFrom and (s, CASCADE.revisionOf, record(names[0])) in pod.triples}
            pod.add(*((s, PROV.wasDerivedFrom, document) for s, p, o in list(pod.triples) if p == CASCADE.revisionOf and o in map(record, names[1:])))

        @pytest.mark.parametrize("turned", [False, True])
        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_marks_the_active_one_and_asks_once(self, turned, engine):
            """marks the active one in its own entry, and one answer covers both"""
            said = [("a", PRESCRIBED), ("b", self.NO_DAY), ("c", self.OTHERS)]
            pod = self.apart(*(reversed(said) if turned else said))
            self.one_list(pod, "b", "c")
            entries, asked = self.words(pod, engine)
            assert (entries["a"], entries["b"], asked) == ((True, (STOPPED,)), (False, ()), {STOPPED: {"a", "b"}})
            pod.is_answered(CASCADE.StoppedTaking, "a")
            entries, asked = self.words(pod, engine)
            assert (entries["a"], asked) == ((False, (STOPPED,)), {})

        # Each record that is halted, and whether it is marked beside an active prescription of June in another entry.
        HALTED = {
            "a prescription stopped, of that day": (order("stopped"), True),
            "a prescription on hold, of a later day": (order("on-hold", LATER), True),
            "a prescription stopped, written before": (order("stopped", EARLIER), False),
            "one written before and planned to run until later": (order("stopped", EARLIER, planned=(LATER,)), True),
            "a report that it ended later": (report("completed", "2026-01-05", LATER), True),
            "a report that it ended before": (report("completed", "2026-01-05", EARLIER), False),
            "a report that it was stopped, on no day, said later": (report("stopped", None, made=LATER), True),
            "a report that it was stopped, on no day, said before": (report("stopped", None, made=EARLIER), False),
            "a prescription cancelled": (order("cancelled", LATER), False),
            "a prescription stopped on no day, alone in its file": (order("stopped", None, made=LATER), False),
            "another medicine": (order("stopped", LATER, code=NAPROXEN), False),
            "a medicine with no code": (order("stopped", LATER, code=None), False),
        }

        @on_engines("each, marked", list(HALTED.values()), ids=list(HALTED), rdflib=[0, 2, 7])
        def test_marks_none_known_to_be_over_before(self, each, marked, engine):
            """marks it unless it is known to be over before the active one began, or says neither its day nor what is current"""
            entries, asked = self.words(self.apart(("a", PRESCRIBED), ("b", each)), engine)
            assert (entries["a"], asked) == ((True, (STOPPED,) if marked else ()), {STOPPED: {"a", "b"}} if marked else {})

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_marks_none_that_a_renewal_left_behind(self, engine):
            """marks none that was over before another in use of the same medicine began, in whichever entry that is"""
            pod = self.apart(("a", report("active", None, made=EARLIER)), ("b", order("stopped", EARLIER)), ("c", PRESCRIBED))
            entries, asked = self.words(pod, engine)
            assert ([entries[each][1] for each in "ac"], asked) == ([(), ()], {})

        def test_marks_none_that_the_active_one_names_as_its_prior(self):
            """marks none that the active prescription names as the one before it"""
            pod = self.apart(("a", order("active", more=(("priorPrescription", record("b")),))), ("b", self.NO_DAY), ("c", self.OTHERS))
            self.one_list(pod, "b", "c")
            assert self.words(pod)[0]["a"] == (True, ())

        def test_marks_none_for_what_the_person_entered(self):
            """marks none for what the person entered as stopped, in an entry of its own: it is their own word"""
            pod = self.apart(("a", PRESCRIBED))
            held = set(pod.triples)
            pod.says("b", order("stopped", LATER))
            pod.triples -= {each for each in pod.triples - held if each[1] == PROV.wasDerivedFrom}
            assert self.words(pod)[0]["a"] == (True, ())

        @on_engines("verdict", [CASCADE.Taking, CASCADE.StoppedTaking, CASCADE.NotSureIfTaking], ids=name_of, rdflib=[1])
        @pytest.mark.parametrize("answered", ["a", "b"])
        def test_asks_one_question_of_two_entries_beside_it(self, answered, verdict, engine):
            """asks one question of two entries beside one that was stopped, settled by an answer over either, also when the same files come again"""
            pod = self.apart(("a", PRESCRIBED), ("b", report(None, "2018-01-01", made=JUNE)), custodian="hospital")
            pod.lists("c", order("stopped", LATER), custodian="clinic")
            assert self.items(pod, engine) == [(STOPPED, ("a", "b", "c"))]
            pod.is_answered(verdict, answered)
            listed = verdict != CASCADE.StoppedTaking
            for _ in range(2):
                entries = self.words(pod, engine)[0]
                assert (self.items(pod, engine), entries["a"][0], entries["b"][0]) == ([], listed, listed)
                pod.lists("c", order("stopped", LATER, made="2026-12-01"), custodian="clinic", state=3)

        # Of a hospital whose record of the later, or of no, day is a stop: what else it holds of the medicine, and which of its records are named.
        LAST_WORDS = {
            "nothing": ((), "b"),
            "a renewal in use, of no day": ((("c", order("active", None)),), ""),
            "a list with no stop": ((("c", report(None, "2018-01-01", made=JUNE)),), ""),
            "a later one that ran its course": ((("c", order("completed", "2026-11-20")),), ""),
            "an earlier one that ran its course": ((("c", order("completed", "2026-10-20")),), "b"),
            "one of that day that ran its course": ((("c", order("completed", LATER)),), "b"),
            "one of no day that ran its course": ((("c", order("completed", None)),), "b"),
            "a later one cancelled": ((("c", order("cancelled", "2026-11-20")),), "b"),
            "a later stop": ((("c", order("stopped", "2026-11-20")),), "c"),
            "a later stop, and one after it that ran its course": (
                (("c", order("stopped", "2026-11-20")), ("d", order("completed", "2026-11-25"))), ""),
            "a renewal of another medicine": ((("c", order("active", code=NAPROXEN)),), "b"),
            "a later request not to take it, which ran out": (
                (("c", order("completed", "2026-11-20", more=(("doNotPerform", True),))),), "b"),
        }

        @pytest.mark.parametrize("turned", [False, True])
        @on_engines("others, named", list(LAST_WORDS.values()), ids=list(LAST_WORDS), rdflib=[1, 3, 8])
        def test_marks_the_last_word_of_its_source_alone(self, others, named, turned, engine):
            """marks a stop only where it is the last its source says of the medicine: no renewal of it is in use there, nor ran its
            course since, and no later one was stopped"""
            pod, said = Medicines(), [("b", order("stopped", LATER)), *others]
            pod.lists("a", PRESCRIBED, custodian="clinic")
            for name, each in reversed(said) if turned else said:
                pod.lists(name, each, custodian="hospital")
            entries, asked = self.words(pod, engine)
            assert (entries["a"], asked.get(STOPPED, set())) == ((True, (STOPPED,) if named else ()), {"a", *named} if named else set())

        @pytest.mark.parametrize("same", [False, True])
        def test_reads_two_organizations_judged_the_same_as_one_source(self, same):
            """reads two organizations that a person judged the same as one source"""
            pod = self.apart(("a", PRESCRIBED))
            pod.lists("b", order("stopped", LATER), custodian="hospital")
            pod.lists("c", order("active", None), custodian="hospital-again")
            if same:
                pod.judged(CASCADE.Same, URIRef("urn:x:hospital"), URIRef("urn:x:hospital-again"))
            assert self.words(pod)[0]["a"] == (True, () if same else (STOPPED,))

        def test_marks_it_beside_an_active_one_though_a_course_begins_later(self):
            """marks the active one still where a third source gives a course of a status it does not know, to begin after the stop"""
            pod = self.apart(("a", order("active", None)), ("b", order("stopped", "2026-12-05")), ("c", report("unknown", "2026-12-30", "2099-01-20")))
            entries, asked = self.words(pod)
            assert (entries["a"], asked) == ((True, (STOPPED,)), {STOPPED: {"a", "b"}})

    class TestGivenAStopByAnotherSource(Apart):
        """given a list that says the medicine is taken, and a newer one that says it was stopped"""

        TAKEN = report("active", SINCE_2018, made=NOVEMBER)
        STOP = report("stopped", SINCE_2018, DECEMBER)
        NO_DAY = report("stopped", None, made=DECEMBER)
        CASES = {
            "another source's": ([("north", TAKEN), ("south", STOP)], ACTIVE_STOPPED),
            "another source's, that gives no day of it": ([("north", TAKEN), ("south", NO_DAY)], ACTIVE_STOPPED),
            "another source's, on hold": ([("north", TAKEN), ("south", replace(NO_DAY, status="on-hold"))], ACTIVE_STOPPED),
            "the same source's": ([("north", TAKEN), ("north", STOP)], OVER),
            "another source's course that ran out": ([("north", TAKEN), ("south", replace(STOP, status="completed"))], OVER),
            "another source's, older": ([("north", TAKEN), ("south", replace(STOP, stop=OCTOBER, made=OCTOBER))], ACTIVE),
            "another source's, older, that gives no day of it": ([("north", TAKEN), ("south", replace(NO_DAY, made=OCTOBER))], ACTIVE_STOPPED),
            "another source's, and then the first one's own": (
                [("north", TAKEN), ("south", STOP), ("north", replace(NO_DAY, made="2026-12-20"))], OVER),
            "the first one's own, and then another source's": (
                [("north", TAKEN), ("north", replace(NO_DAY, made="2026-11-20")), ("south", STOP)], OVER),
            "another source's, where the first had stopped it and has it again": (
                [("north", TAKEN), ("north", replace(NO_DAY, made=OCTOBER)), ("south", STOP)], ACTIVE_STOPPED),
            "the same source's, beside what another has": ([("north", TAKEN), ("north", STOP), ("south", TAKEN)], ACTIVE_STOPPED),
            "another source's, after its own that it is taken": (
                [("north", TAKEN), ("south", replace(TAKEN, made=OCTOBER)), ("south", STOP)], ACTIVE_STOPPED),
            "another source's, beside a list with no stop": ([("north", replace(TAKEN, status=None)), ("south", STOP)], OPEN_STOPPED),
            "another source's, beside a course that is to end": (
                [("north", replace(UNTIL_THEN, made=NOVEMBER, start=NOVEMBER)), ("south", NO_DAY)],
                Reads("stopped", True, (STOPPED, NO_STATUS), (STOPPED,))),
        }

        def told(self, said, same=False):
            pod = Medicines()
            for name, source, each in said:
                pod.lists(name, each, custodian=source)
            pod.joins(*sorted(name for name, _, _ in said))
            if same:
                pod.judged(CASCADE.Same, URIRef("urn:x:north"), URIRef("urn:x:south"))
            return pod

        @on_engines("said, reads", list(CASES.values()), ids=list(CASES), rdflib=[0, 3, 7, 9, 13])
        def test_keeps_it_listed_and_asks_once(self, said, reads, engine):
            """keeps it listed, marked and asked about where another source stopped it, in every order of import, and takes it off in silence where its own did"""
            named = [(name, *each) for name, each in zip("abc", said)]
            orders = list(permutations(named)) if engine == "oxigraph" else [named]
            assert {self.told(each).medicine(engine, BEFORE)[0] for each in orders} == {reads}

        def test_reads_two_organizations_judged_the_same_as_one_source(self):
            """takes it off in silence where a person judged the two organizations one"""
            assert self.told([("a", "north", self.TAKEN), ("b", "south", self.STOP)], same=True).medicine()[0] == OVER

        @pytest.mark.parametrize("stop", [replace(NO_DAY, **asserted(DECEMBER)), replace(STOP, made="2026-10-15", **asserted("2026-10-15"))], ids=["said since", "on a later day"])
        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_is_no_dispute_with_a_course_that_had_ended_by_then(self, stop, engine):
            """does not open again, on no day, a course whose own end had come by the day another source stopped it"""
            course = report("unknown", SINCE_2018, "2026-11-20", made=OCTOBER, **asserted(OCTOBER))
            pod = self.told([("a", "north", course), ("b", "south", stop)])
            assert not pod.medicine(engine, "2026-11-10")[0].now

        def test_asks_beside_what_the_person_entered(self):
            """keeps one the person entered as taken listed, and asks"""
            pod = self.apart(("b", self.STOP), custodian="south")
            held = set(pod.triples)
            pod.says("a", self.TAKEN)
            pod.triples -= {each for each in pod.triples - held if each[1] == PROV.wasDerivedFrom}
            pod.joins("a", "b")
            assert pod.medicine()[0] == ACTIVE_STOPPED

        @pytest.mark.parametrize("verdict", [CASCADE.Taking, CASCADE.StoppedTaking, CASCADE.NotSureIfTaking], ids=name_of)
        def test_asks_no_more_once_answered(self, verdict):
            """asks nothing more once the person has answered, also when both sources give the same again"""
            pod = self.told([("a", "north", self.TAKEN), ("b", "south", self.STOP)])
            pod.is_answered(verdict, "a", "b")
            listed = replace(ACTIVE_STOPPED, now=verdict != CASCADE.StoppedTaking, asked=())
            assert pod.medicine()[0] == listed
            pod.lists("b", replace(self.STOP, made="2026-12-20"), custodian="south")
            assert pod.medicine()[0] == listed
            pod.lists("a", replace(self.TAKEN, made="2026-12-21"), custodian="north")
            assert pod.medicine()[0] in (listed, ACTIVE) and pod.medicine()[0].now == listed.now

        def test_asks_after_an_answer_that_came_before_the_stop(self):
            """asks where the person had said that they take it before the other source stopped it"""
            pod = self.told([("a", "north", replace(self.TAKEN, status=None))])
            pod.is_answered(CASCADE.Taking, "a")
            pod.lists("b", self.STOP, custodian="south")
            pod.joins("a", "b")
            assert pod.medicine()[0] == OPEN_STOPPED

    class TestGivenANewCourseAfterTheAnswer(Apart):
        """given "stopped taking", after which a source gives a course of a status it does not know, with an end still to come ·
        queries/derivations/questions-reopened-by-a-course.rq"""

        COURSE = report("unknown", "2026-12-30", "2027-01-20", made="2027-01-01")
        IN, PAST = "2027-01-02", "2027-01-21"
        # The records asked about, which of them one entry holds, and the word the person is asked by.
        SHAPES = {
            "one row": ((("a", order("active", "2026-11-20")), ("b", order("stopped", "2026-12-05"))), ("a", "b", "r"), STOPPED),
            "two rows, with the active one": ((("a", order("active", "2026-11-20")), ("b", order("on-hold", "2026-12-05"))), ("a", "r"), STOPPED),
            "three rows": ((("a", order("active", None)), ("b", order("stopped", "2026-12-05"))), (), None),
            "with a list with no stop": ((("a", report(None, "2026-03-01", made="2026-12-01")),), ("a", "r"), NO_STOP),
            "beside a list that says it is not taken": (
                (("a", order("active", "2026-11-20")), ("b", report("not-taken", None, made="2026-12-05"))), ("a", "r"), NOT_TAKEN),
        }

        def told(self, records, joined, *courses):
            pod = Medicines()
            for name, each in records:
                pod.lists(name, each, custodian=f"clinic-{name}")
            pod.joins(*(each for each in joined if each != "r")) if len(joined) > 2 else None
            pod.is_answered(CASCADE.StoppedTaking, *dict(records))
            assert self.shows(pod, self.IN) == (False, {})
            for name, each in courses:
                pod.lists(name, each, custodian="third")
                if joined:
                    pod.joins(joined[0], name)
            return pod

        def shows(self, pod, day, engine="oxigraph"):
            """Whether a medicine is among those taken on a day, and what is asked then, with the records named."""
            store, asked = pod.derived(engine, EVERYDAY), {}
            for row in store.select(read_on("reads/review.rq", day)):
                if str(row["kind"]) in (STOPPED, NO_STOP, NOT_TAKEN):
                    asked.setdefault(str(row["kind"]), set()).add(name_of(row["named"]))
            return len(list(store.select(read_on("reads/entries.rq", day, "active")))) > 0, asked

        @on_engines("records, joined, word", list(SHAPES.values()), ids=list(SHAPES), rdflib=[0, 3])
        def test_lists_it_again_and_asks_until_its_end(self, records, joined, word, engine):
            """lists the medicine again and asks, until that end is past, whichever entry holds the course"""
            pod = self.told(records, joined, ("r", self.COURSE))
            assert self.shows(pod, self.IN, engine) == (True, {word: {*dict(records), "r"}} if word else {})
            assert self.shows(pod, self.PAST, engine) == (False, {})

        @pytest.mark.parametrize("shape", list(SHAPES))
        @pytest.mark.parametrize("verdict", [CASCADE.Taking, CASCADE.StoppedTaking, CASCADE.NotSureIfTaking], ids=name_of)
        def test_asks_once(self, shape, verdict):
            """asks no more once the person has answered of it too, also when its source gives the same again"""
            records, joined, _ = self.SHAPES[shape]
            pod = self.told(records, joined, ("r", self.COURSE))
            pod.is_answered(verdict, *dict(records), "r")
            for _ in range(2):
                assert self.shows(pod, self.IN) == (verdict != CASCADE.StoppedTaking, {})
                pod.lists("r", self.COURSE, custodian="third", state=90)

        @pytest.mark.parametrize("shape", list(SHAPES))
        def test_asks_nothing_for_an_end_that_is_past(self, shape):
            """asks nothing for a course that ended, however often its source moves that end or gives it a new number"""
            records, joined, _ = self.SHAPES[shape]
            pod = self.told(records, joined, *((name, report("unknown", "2026-11-01", end, made="2027-01-01"))
                                               for name, end in (("r", "2026-12-20"), ("r", "2026-12-30"), ("r2", "2026-12-31"))))
            assert self.shows(pod, self.IN) == (False, {})

        @pytest.mark.parametrize("shape", ["one row", "three rows", "with a list with no stop"])
        def test_lists_one_still_to_begin_from_its_first_day(self, shape):
            """lists a course still to begin from its first day on, and not before"""
            records, joined, _ = self.SHAPES[shape]
            pod = self.told(records, joined, ("r", report("unknown", "2027-01-10", "2027-01-20", made="2027-01-01")))
            assert [self.shows(pod, day)[0] for day in (self.IN, "2027-01-10", self.PAST)] == [False, True, False]

    class TestGivenAnAnswerThatASourceThenRepeats:
        """given an answer, after which a source gives its list again, asserted on a later day"""

        OCTOBER, DECEMBER = "2026-10-10", "2026-12-10"
        USE = report("active", "2018-02-01", made=OCTOBER, **asserted(OCTOBER))
        LIST = report("not-taken", None, made="2026-10-20", **asserted("2026-10-20"))
        ENDED = report("completed", "2018-02-01", "2026-11-20", made="2026-11-20", **asserted("2026-11-20"))
        # Of each word: the records, which of them a person's Same joins, and those asked about.
        ASKED = {
            "a list that says it is not taken": ((("a", USE), ("b", LIST)), "", NOT_TAKEN),
            "a list that says it is not taken, beside a prescription too": ((("a", USE), ("b", LIST), ("c", order("active", "2026-06-02"))), "ac", NOT_TAKEN),
            "one that ended, beside a prescription too": ((("a", USE), ("b", ENDED), ("c", order("active", "2026-06-02"))), "abc", STOPPED),
            "a prescription stopped": ((("a", USE), ("b", order("stopped", "2026-10-05", made="2026-10-20"))), "ab", STOPPED),
            "no stop date": ((("a", report(None, "2018-02-01", made=OCTOBER, **asserted(OCTOBER))),), "", NO_STOP),
        }

        def told(self, records, joined, turned=False, more=()):
            pod = Medicines()
            for name, each in (*(reversed(records) if turned else records), *more):
                pod.lists(name, each, custodian="north" if name in "ac" else "south", dose=1)
            if joined:
                pod.joins(*joined)
            return pod

        def shows(self, pod, engine="oxigraph"):
            """Whether a medicine is among those taken now, and the kinds of what is asked."""
            store = pod.derived(engine, EVERYDAY)
            now = store.select(query("reads/entries.rq").replace("(UNDEF UNDEF)", '(UNDEF "active")'))
            return len(list(now)) > 0, {str(row["kind"]) for row in store.select(query("reads/review.rq"))} & {STOPPED, NO_STOP, NOT_TAKEN}

        @staticmethod
        def again(each, made=DECEMBER, **more):
            return replace(each, made=made, **{**asserted(made), **more})

        @on_engines("repeated, verdict", list(product(["ab", "ba"], [CASCADE.Taking, CASCADE.StoppedTaking, CASCADE.NotSureIfTaking])),
                    ids=lambda case: f"{case[0]}, {name_of(case[1])}", rdflib=[1])
        @pytest.mark.parametrize("case", ASKED)
        def test_stands(self, case, repeated, verdict, engine):
            """stands, whichever source repeats itself, also where that puts an older word of another behind it"""
            records, joined, word = self.ASKED[case]
            pod, said = self.told(records, joined), dict(records)
            assert self.shows(pod, engine) == (True, {word})
            pod.is_answered(verdict, *said)
            answered = (verdict != CASCADE.StoppedTaking, set())
            assert self.shows(pod, engine) == answered
            for day, name in zip(("2026-12-10", "2026-12-20"), (each for each in repeated if each in said)):
                pod.lists(name, self.again(said[name], day), custodian="north" if name == "a" else "south", dose=1)
                assert self.shows(pod, engine) == answered

        @on_engines("verdict", [CASCADE.Taking, CASCADE.StoppedTaking, CASCADE.NotSureIfTaking], ids=name_of, rdflib=[1])
        @pytest.mark.parametrize("case", ASKED)
        def test_stands_for_a_new_name(self, case, verdict, engine):
            """stands where the source gives the use again under a new name, and that one again"""
            records, joined, _ = self.ASKED[case]
            pod = self.told(records, joined)
            pod.is_answered(verdict, *dict(records))
            for day in ("2026-12-10", "2026-12-20"):
                pod.lists("a2", self.again(records[0][1], day), custodian="north", dose=1)
                pod.joins(*(joined or "a"), "a2")
                assert self.shows(pod, engine) == (verdict != CASCADE.StoppedTaking, set())

        @pytest.mark.parametrize("name, asked", [("a", set()), ("b", {NOT_TAKEN})], ids=["the list in use", "the list that says not taken"])
        def test_stands_for_the_entry_it_does_not_name_until_a_source_gives_any_again(self, name, asked):
            """stands for the other entry of the question too, until a source gives a record of it again, which then lists it: the
            answer names none of them. A list in use that is newer than the one that says not taken leaves nothing to ask"""
            pod = self.told((("a", self.USE), ("b", self.LIST), ("c", order("active", "2026-06-02"))), "")
            pod.is_answered(CASCADE.StoppedTaking, "c")
            assert self.shows(pod) == (False, set())
            pod.lists(name, self.again({"a": self.USE, "b": self.LIST}[name]), **({"custodian": "north", "dose": 1} if name == "a" else {"custodian": "south"}))
            assert self.shows(pod) == (True, asked)

        @pytest.mark.parametrize("more, dose, reads", [
            ({"start": "2026-12-01"}, 1, (True, set())), ({"status": None}, 1, (True, {NOT_TAKEN})), ({"stop": "2026-12-09"}, 1, (True, set())), ({}, 2, (True, set()))],
            ids=["another start", "another status", "a stop", "another dose"])
        def test_stands_no_more_once_the_use_is_another(self, more, dose, reads):
            """stands no more once the source says something else of the use, which then lists the medicine again"""
            pod = self.told(*self.ASKED["a list that says it is not taken"][:2])
            pod.is_answered(CASCADE.StoppedTaking, "a", "b")
            pod.lists("a", self.again(self.USE, **more), custodian="north", dose=dose)
            assert self.shows(pod) == reads

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        @pytest.mark.parametrize("new_name", [False, True])
        @pytest.mark.parametrize("verdict", [CASCADE.StoppedTaking, CASCADE.Taking], ids=name_of)
        def test_stands_for_a_use_with_no_start(self, verdict, new_name, engine):
            """stands where the list that it is taken gives no start and says the very same again: that is no news of a use begun again"""
            use = replace(self.USE, start=None)
            pod = self.told((("a", use), ("b", self.LIST)), "")
            pod.is_answered(verdict, "a", "b")
            pod.lists("a2" if new_name else "a", self.again(use), custodian="north", dose=1)
            if new_name:
                pod.joins("a", "a2")
            assert self.shows(pod, engine) == (verdict != CASCADE.StoppedTaking, set())

        @on_engines("verdict", [CASCADE.Taking, CASCADE.StoppedTaking, CASCADE.NotSureIfTaking], ids=name_of, rdflib=[1])
        def test_stands_for_the_very_same_state_in_a_later_document(self, verdict, engine):
            """stands where a later document gives the very same state, and not only one that says the same"""
            pod, use = Medicines(), replace(self.USE, status=None, more=())
            state = pod.acts
            pod.lists("a", use, custodian="north", dose=1)
            pod.is_answered(verdict, "a")
            pod.lists("a", replace(use, made=self.DECEMBER), custodian="north", state=state)
            assert self.shows(pod, engine) == (verdict != CASCADE.StoppedTaking, set())

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_stands_where_the_dose_is_told_in_words(self, engine):
            """stands where the source gives the dose in words alone, and gives the same words again"""
            pod = Medicines()
            pod.lists("a", self.USE, custodian="north", dose="some")
            pod.lists("b", self.LIST, custodian="south")
            pod.is_answered(CASCADE.StoppedTaking, "a", "b")
            pod.lists("a", self.again(self.USE), custodian="north", dose="some")
            assert self.shows(pod, engine) == (False, set())

        def test_asks_once_the_source_goes_back_to_an_older_state(self):
            """asks again once the source goes back to a state older than the one the person was shown"""
            old, new = (report(None, start, made=made, **asserted(made)) for start, made in (("2018-02-01", "2026-09-01"), ("2019-02-01", self.OCTOBER)))
            pod = self.told((("a", old), ("a", new)), "")
            pod.is_answered(CASCADE.StoppedTaking, "a")
            pod.lists("a", self.again(old), custodian="north", dose=1)
            assert self.shows(pod) == (True, {NO_STOP})

        def test_leaves_the_status_as_it_is(self):
            """leaves the status as it is with no answer: the word alone stays"""
            records, joined, _ = self.ASKED["one that ended, beside a prescription too"]
            statuses = []
            for verdict in (None, CASCADE.StoppedTaking):
                pod = self.told(records, joined)
                if verdict:
                    pod.is_answered(verdict, *dict(records))
                pod.lists("a", self.again(self.USE), custodian="north", dose=1)
                statuses.append(pod.medicine()[0])
            assert statuses == [ACTIVE, replace(ACTIVE_STOPPED, now=False, asked=())]

        def test_keeps_no_word_older_than_what_the_person_was_shown(self):
            """keeps no word of a list that was older than the use the person was shown: a plainly active medicine stays listed"""
            pod = self.told((("a", self.USE), ("b", self.again(self.LIST, "2026-09-01"))), "")
            pod.is_answered(CASCADE.StoppedTaking, "a", "b")
            pod.lists("a", self.again(self.USE), custodian="north", dose=1)
            assert self.shows(pod) == (True, set())

        def test_keeps_no_word_once_the_person_says_that_they_take_it(self):
            """keeps no word once the newest answer is that they take it"""
            pod = self.told(*self.ASKED["a list that says it is not taken"][:2])
            for verdict in (CASCADE.StoppedTaking, CASCADE.Taking):
                pod.is_answered(verdict, "a", "b")
                pod.import_()
            pod.lists("a", self.again(self.USE), custodian="north", dose=1)
            store = pod.derived("oxigraph", EVERYDAY)
            assert (self.shows(pod), list(store.select(query("reads/disagreements.rq")))) == ((True, set()), [])

    class TestGivenAFurtherRecordAfterAnAnswer:
        """given a further record of another hospital after an answer"""

        @on_engines("verdict, each, asked", [
            (CASCADE.StoppedTaking, report("not-taken", None, made="2026-12-10"), False), (CASCADE.Taking, report("not-taken", None, made="2026-12-10"), True),
            (CASCADE.Taking, report(None, "2018-03-01", made="2026-12-10"), False), (CASCADE.StoppedTaking, report(None, "2018-03-01", made="2026-12-10"), True),
            (CASCADE.NotSureIfTaking, report("not-taken", None, made="2026-12-10"), True)],
            ids=["stopped, and not taken", "taking, and not taken", "taking, and in use", "stopped, and in use", "not sure, and not taken"], rdflib=[0, 3])
        def test_asks_only_where_it_says_something_else(self, verdict, each, asked, engine):
            """asks only where the record says something else than the person did"""
            pod = Medicines()
            pod.says("a", NO_STOP_GIVEN)
            pod.is_answered(verdict, "a")
            pod.says("b", each)
            if each.status is None:
                pod.joins("a", "b")
            kinds = {str(row["kind"]) for row in pod.derived(engine, EVERYDAY).select(query("reads/review.rq"))}
            assert bool(kinds & {STOPPED, NO_STOP, NOT_TAKEN}) == asked

        def test_asks_where_only_an_older_answer_agrees(self):
            """asks where only an older answer agrees with the list, and the newest does not"""
            pod = Medicines()
            pod.says("a", NO_STOP_GIVEN)
            for verdict in (CASCADE.StoppedTaking, CASCADE.Taking):
                pod.is_answered(verdict, "a")
                pod.import_()
            pod.says("b", report("not-taken", None, made="2026-12-10"))
            assert NOT_TAKEN in {str(row["kind"]) for row in pod.derived("oxigraph", EVERYDAY).select(query("reads/review.rq"))}

    class TestGivenTheSameTwoRecordsUnderNewNames:
        """given the same two records under new names, in the hospital's next document"""

        @on_engines("more, reads", [
            (({}, {}), replace(ACTIVE_STOPPED, asked=(), now=False)), (({"written": "2026-12-01"}, {}), ACTIVE),
            (({}, {"status": "on-hold"}), ACTIVE_STOPPED), (({"custodian": "west"}, {}), ACTIVE_STOPPED), (({"dose": 2}, {}), ACTIVE_STOPPED)],
            ids=["nothing new", "a new prescription", "on hold", "another hospital", "another dose"], rdflib=[0, 4])
        def test_does_not_ask_again(self, more, reads, engine):
            """does not ask again of a medicine one record says was stopped, unless something they say is new"""
            pod, same = Medicines(), {"custodian": "hospital", "dose": 1}
            def told_by(names, made, *also):
                for name, each, other in zip(names, (PRESCRIBED, order("stopped", JUNE)), also):
                    said = {term: value for term, value in other.items() if term in ("written", "status")}
                    pod.lists(name, replace(each, made=made, **said), **{**same, **{k: v for k, v in other.items() if k not in said}})
            told_by("ab", JUNE, {}, {})
            pod.joins("a", "b")
            pod.is_answered(CASCADE.StoppedTaking, "a", "b")
            told_by("cd", LATER, *more)
            pod.joins("a", "b", "c", "d")
            assert pod.medicine(engine)[0] == reads

        @pytest.mark.parametrize("written, asks", [(None, False), ("2026-12-01", True)], ids=["still no day", "a day"])
        def test_asks_again_of_a_prescription_with_no_day_only_once_it_has_one(self, written, asks):
            """does not ask again of a prescription with no written day that says the same under a new name; asks once it gives a day"""
            pod, undated = Medicines(), order("active", None, made=JUNE)
            for name, each in (("a", undated), ("b", order("stopped"))):
                pod.lists(name, each, custodian="hospital")
            pod.joins("a", "b")
            pod.is_answered(CASCADE.StoppedTaking, "a", "b")
            pod.lists("c", replace(undated, written=written, made=LATER), custodian="hospital")
            pod.joins("a", "c")
            assert pod.medicine()[0] == (ACTIVE if asks else replace(ACTIVE_STOPPED, asked=(), now=False))

    class TestGivenRecordsNoTimeOrders:
        """given two records that no time orders, whatever they are named"""

        @pytest.mark.parametrize("names", [("a", "b"), ("b", "a")])
        @pytest.mark.parametrize("one, other, reads", [
            (PRESCRIBED, order("stopped", LATER, made=JUNE), ACTIVE_STOPPED),
            (PRESCRIBED, order("stopped"), ACTIVE_STOPPED),
            (order("active", LATER, made=JUNE), report("active", "2023-11-03", made=JUNE), ACTIVE),
            (order("stopped", LATER, made=JUNE), order("stopped", EARLIER, made=JUNE), OVER),
            (PRESCRIBED, order("stopped", LATER), ACTIVE_STOPPED),
            (PRESCRIBED, order("stopped", None, made=JUNE), ACTIVE_STOPPED),
        ], ids=["one written later and stopped", "one of the same day stopped", "a list of 2023, active too", "two stopped",
                "one changed later and stopped", "one stopped with no written day"])
        def test_shows_the_same_one_first(self, names, one, other, reads):
            """shows an active prescription first, then the one written later"""
            shown, lead, _ = told(one, other, names).medicine()
            assert (shown, lead) == (reads, names[0])

    class TestGivenThreePrescriptions:
        """given three prescriptions"""

        def test_marks_none_stopped_before_the_last_was_written(self):
            """marks none that was stopped before the last active one was written, however many renewals there were"""
            pod = told(PRESCRIBED, order("stopped", LATER))
            pod.says("c", order("active", "2026-12-01"))
            pod.joins("a", "c")
            assert pod.medicine()[0] == ACTIVE

        def test_marks_none_that_the_active_one_names_as_its_prior(self):
            """marks none that the active one names as its prior prescription"""
            pod = Medicines()
            version = pod.says("a", PRESCRIBED)
            pod.says("b", order("stopped"))
            pod.add((version, CASCADE.priorPrescription, record("b")))
            pod.joins("a", "b")
            assert pod.medicine()[0] == ACTIVE

    class TestGivenAMedicineThePersonEnteredAsStopped:
        """given a medicine the person entered as stopped on the first of December"""

        DAY = "2026-12-01"

        def told(self, entered, documented, turned):
            pod, words = Medicines(), [("a", entered), ("b", documented)]
            for name, each in reversed(words) if turned else words:
                held = set(pod.triples)
                pod.says(name, each)
                if name == "a":
                    pod.triples -= {each for each in pod.triples - held if each[1] == PROV.wasDerivedFrom}
            pod.joins("a", "b")
            return pod

        @pytest.mark.parametrize("turned", [False, True])
        @on_engines("made, reads", [("2026-11-20", OVER), ("2026-12-20", ACTIVE_STOPPED)], ids=["an older file", "a newer file"], rdflib=[1])
        @pytest.mark.parametrize("entered", [order("stopped", made=DAY), report("stopped", "2026-01-05", DAY)], ids=["a prescription", "a use"])
        @pytest.mark.parametrize("documented", [PRESCRIBED, report("active", "2026-01-05")], ids=["a prescription", "a list"])
        def test_asks_once_a_newer_file_says_that_it_is_taken(self, entered, documented, made, reads, turned, engine):
            """is listed, marked and asked about once a newer file says that it is taken, and stays stopped beside an older one"""
            pod = self.told(entered, replace(documented, made=made), turned)
            assert pod.medicine(engine)[0] == reads
            if reads == ACTIVE_STOPPED:
                pod.is_answered(CASCADE.StoppedTaking, "a", "b")
                assert pod.medicine(engine)[0] == replace(reads, asked=(), now=False)

        def test_marks_none_beside_what_the_person_entered_since(self):
            """marks none where the person entered since that they take it: both are their own word"""
            pod = self.told(order("stopped", made=self.DAY), replace(PRESCRIBED, made="2026-12-20"), False)
            pod.triples -= {each for each in pod.triples if each[1] == PROV.wasDerivedFrom}
            assert pod.medicine()[0] == ACTIVE

        def test_marks_none_when_a_later_prescription_was_written(self):
            """marks none where the file's prescription was written after the one the person entered as stopped"""
            pod = self.told(order("stopped", made=self.DAY), order("active", "2026-12-10", made="2026-12-20"), False)
            assert pod.medicine()[0] == ACTIVE

    class TestGivenWhatAPersonSaid:
        """given what a person said"""

        def test_follows_a_before(self):
            """follows a Before: where the person says that the stopped one is the newer, it is stopped, and is not asked"""
            pod = told(PRESCRIBED, order("stopped", LATER))
            store = pod.derived("oxigraph", EVERYDAY)
            now = {name_of(s): o for s, p, o in store.triples() if p == URIRef(CASCADE + "currentRevision")}
            pod.judged(CASCADE.Before, now["a"], now["b"], earlier=now["a"])
            assert pod.medicine()[0] == OVER

        @pytest.mark.parametrize("names", list(permutations("abc")), ids="".join)
        def test_follows_a_before_beside_a_third_record(self, names):
            """follows a Before beside a third record: an older active prescription does not put aside the one the person says is the newest, so one is left"""
            newest, older, halted = names
            pod = Medicines()
            for name, each in ((newest, order("active", LATER)), (older, PRESCRIBED), (halted, order("stopped", LATER))):
                pod.says(name, each)
            pod.joins(*names)
            now = {name_of(s): o for s, p, o in pod.derived("oxigraph", EVERYDAY).triples() if p == URIRef(CASCADE + "currentRevision")}
            pod.judged(CASCADE.Before, now[newest], now[halted], earlier=now[newest])
            read, lead, _ = pod.medicine()
            assert (read, lead) == (OVER, halted)

        @pytest.mark.parametrize("one, other, shown", [
            (PRESCRIBED, order("stopped", LATER), ACTIVE_STOPPED), (NO_STOP_GIVEN, order("stopped", LATER), OPEN_STOPPED),
            (NO_STOP_GIVEN, report(None, LATER), OPEN)], ids=["a stopped one", "no stop date and a stopped one", "no stop date"])
        @pytest.mark.parametrize("verdict", [CASCADE.Taking, CASCADE.StoppedTaking, CASCADE.NotSureIfTaking], ids=name_of)
        def test_asks_once(self, one, other, shown, verdict):
            """asks once, and keeps the word; a medicine the records do not settle leaves the list when the person stopped
            taking it"""
            pod = told(one, other)
            pod.is_answered(verdict, "a", "b")
            assert pod.medicine()[0] == replace(shown, asked=(), now=verdict != CASCADE.StoppedTaking)

        def test_keeps_a_medicine_its_source_plainly_gives(self):
            """keeps on the list a medicine that a source plainly gives, though the person stopped taking it: their answer shows beside it"""
            pod = Medicines()
            pod.says("a", PRESCRIBED)
            pod.is_answered(CASCADE.StoppedTaking, "a")
            assert pod.medicine()[0] == ACTIVE

        @pytest.mark.parametrize("one, other, shown", [
            (PRESCRIBED, order("stopped", LATER), ACTIVE_STOPPED), (NO_STOP_GIVEN, report(None, LATER), OPEN)],
            ids=["a stopped one", "no stop date"])
        def test_asks_again_once_a_source_says_something_new(self, one, other, shown):
            """asks again, and lists it again, once a source says something new of one of the records"""
            pod = told(one, other)
            pod.is_answered(CASCADE.StoppedTaking, "a", "b")
            pod.says("b", replace(other, status="on-hold", made="2026-12-01") if other.written else replace(other, start="2026-11-04", made="2026-12-01"))
            assert pod.medicine()[0] == shown

        def test_asks_while_an_answer_names_only_one_of_the_records(self):
            """asks while an answer names only one of the records it is about"""
            pod = told(PRESCRIBED, order("stopped", LATER))
            pod.is_answered(CASCADE.Taking, "a")
            assert pod.medicine()[2] == {STOPPED: {"a", "b"}}

        def test_lists_it_again_when_the_newest_answer_is_that_it_is_taken(self):
            """lists it again when the person's newest answer is that they take it"""
            pod = Medicines()
            pod.says("a", NO_STOP_GIVEN)
            pod.is_answered(CASCADE.StoppedTaking, "a")
            pod.is_answered(CASCADE.Taking, "a")
            assert pod.medicine()[0] == replace(OPEN, asked=())

        @pytest.mark.parametrize("term, value", [("statedAbsent", True), ("noneKnownCode", URIRef("http://snomed.info/id/787481004"))])
        def test_lists_none_that_says_no(self, term, value):
            """derives no medicine as listed from a record that is active and says no"""
            pod = Medicines()
            pod.says("a", report("active", more=((term, value),)))
            assert not [t for t in pod.derived("oxigraph", EVERYDAY).triples() if t[1] == URIRef(CASCADE + "listedAsTaken")]

    class TestGivenWholeLists:
        """given whole lists that give no stop date"""

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        @pytest.mark.parametrize("source, about", [
            ({"custodian": "hospital"}, "hospital"), ({"server": "https://a.example/fhir"}, "https://a.example/fhir"),
            ({"custodian": "hospital", "server": "https://a.example/fhir"}, "hospital")], ids=["a custodian", "a server", "both"])
        def test_asks_one_question_for_a_source(self, source, about, engine):
            """asks one question for all the medicines of a source, in however many documents"""
            pod = Medicines()
            for name in "abc":
                pod.lists(name, NO_STOP_GIVEN, **source)
            assert pod.questions(engine) == {about: {"a", "b", "c"}}

        def test_asks_one_for_each_document_of_no_known_source(self):
            """asks one question for each document that names neither a custodian nor a server"""
            pod = Medicines()
            for name in "ab":
                pod.lists(name, NO_STOP_GIVEN)
            assert pod.questions() == {"document-1-0": {"a"}, "document-2-0": {"b"}}

        def test_asks_one_for_what_a_person_entered(self):
            """asks of a medicine the person entered with no stop, which no document gave, by its entry"""
            pod = Medicines()
            pod.says("a", NO_STOP_GIVEN)
            pod.triples -= {each for each in pod.triples if each[1] == PROV.wasDerivedFrom}
            [(about, named)] = pod.questions().items()
            assert about.startswith("urn:cascade:entry:") and named == {"a"}

        @pytest.mark.parametrize("names", list(permutations("ab")), ids="".join)
        def test_asks_once_of_a_medicine_two_sources_list(self, names):
            """asks once of a medicine that two sources list, naming the record of each"""
            pod = Medicines()
            for name, custodian in zip(names, ("east", "west")):
                pod.lists(name, NO_STOP_GIVEN, custodian=custodian)
            pod.lists("c", NO_STOP_GIVEN, custodian="west")
            pod.joins("a", "b")
            assert pod.questions() == {"east": {"a", "b"}, "west": {"c"}}

        def test_names_those_not_answered_yet(self):
            """names those not answered yet, and leaves the review with the last"""
            pod = Medicines()
            for name in "abc":
                pod.lists(name, NO_STOP_GIVEN, custodian="hospital")
            pod.is_answered(CASCADE.Taking, "b")
            assert pod.questions() == {"hospital": {"a", "c"}}
            pod.is_answered(CASCADE.StoppedTaking, "a")
            pod.is_answered(CASCADE.NotSureIfTaking, "c")
            assert pod.questions() == {}

        @on_engines("each, told, covered", [
            (NO_STOP_GIVEN, {}, True), (report("unknown"), {}, False), (report(None, "2026-06-11"), {}, False),
            (NO_STOP_GIVEN, {"dose": 2}, False), (NO_STOP_GIVEN, {"dose": None}, False), (NO_STOP_GIVEN, {"custodian": "west"}, False)],
            ids=["nothing new", "a status", "another start", "another dose", "no dose", "another hospital"], rdflib=[0, 3])
        def test_does_not_ask_again_for_a_new_name(self, each, told, covered, engine):
            """does not ask again, nor list a medicine the person stopped, when the same source's next document gives the same
            under another name; it does when that says something new"""
            pod, same = Medicines(), {"custodian": "hospital", "dose": 1}
            pod.lists("a", NO_STOP_GIVEN, **same)
            pod.is_answered(CASCADE.StoppedTaking, "a")
            pod.lists("b", replace(each, made=LATER), **{**same, **told})
            pod.joins("a", "b")
            read = pod.medicine(engine)[0]
            assert read == (replace(OPEN, asked=(), now=False) if covered else OPEN)
