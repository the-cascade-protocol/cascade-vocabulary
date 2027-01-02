import json
import re
from functools import cache

import pytest
from rdflib import Literal
from rdflib.namespace import OWL, RDF, SKOS
from rdflib.plugins.sparql import prepareQuery

from api import documents, errors, followed, lookup, uri
from contract import CASCADE, QUERIES, ROOT
from manifests import entries as manifest_entries, listed
from ontologies import terms
from pods import FIXTURES

READS = ("entries", "entry", "record", "counts", "review", "leftOut", "imports", "activity", "audit", "people",
         "subjects", "importRead", "messages", "conversations", "madeFromMessages", "aiInvolvement", "refOf", "refResolve",
         "refFind", "refCheck", "candidates", "look")
SCALARS = {"string", "integer", "number", "boolean"}
VECTORS = json.loads((ROOT / "tests" / "vectors" / "references" / "vectors.json").read_text(encoding="utf-8"))

ID = "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20"
OTHER = "urn:uuid:5a1f3c52-9a7e-4e0b-8f5d-2c4b6d7e8f90"
DOCUMENT = "ni:///sha-256;f4OxZX_x_FO5LcGBSKHWXfwtSx-j1ncoSt3SABJtkGk"
CURSOR = "eyJxdWVyeSI6e30sImtleSI6WyJhIl19"
ASKED = {"kind": "medication", "status": "active", "q": "met", "sort": "date", "order": "desc", "limit": 20,
         "cursor": CURSOR, "fields": ["date", "onsetDate"]}
JUDGMENT = {"id": ID, "ref": "judgment:a09473d7c660", "verdict": "https://ns.cascadeprotocol.org/cascade#About",
            "by": OTHER, "at": "2025-03-04T10:00:00Z", "stands": True}
AGENT = {"id": OTHER, "name": "the patient"}
WRITERS = [AGENT, {**AGENT, "kind": "organization"}, {**AGENT, "kind": "software"}, {**AGENT, "kind": "person"},
           {**AGENT, "kind": None}]
TAKING = {"answer": "stoppedTaking", "saidBy": "person:7c2d9e415a8b", "at": "2025-03-04T10:00:00Z",
          "judgment": "judgment:a09473d7c660"}
MEMBER = {"record": ID, "ref": "medication@r:25a4876c740b", "revision": OTHER, "version": OTHER,
          "versionRef": "medication@v:25a4876c740b", "documents": [DOCUMENT], "documentRefs": ["doc:2bde9d43b34c"],
          "lead": True, "name": "Metformin", "status": "active"}
NODE = f"{OTHER}#structured-dosage-Xt3kQ9wLmP2vRb7_"
FACT = {"entry": ID, "field": "https://ns.cascadeprotocol.org/cascade#onsetDate", "value": "2020-01-01", "record": ID,
        "version": OTHER, "lead": True}
SHOWN = {"id": ID, "ref": "medication@e:25a4876c740b", "kind": "medication", "name": "Metformin", "status": None,
         "criticality": None, "severity": None, "severityNotRanked": False, "date": None, "sources": 2, "codes": [], "statusFrom": None, "abatement": None,
         "members": [MEMBER, {**MEMBER, "revision": None, "version": None, "documents": [], "lead": False}],
         "takingAnswer": TAKING, "takingAnswers": [TAKING, {**TAKING, "answer": "taking"}],
         "fields": [FACT, {**FACT, "part": "dosage", "valueLabel": "Daily"},
                    {**FACT, "part": "dosage", "node": NODE}]}
FROM = {"label": "Clinic export", "from": [OTHER], "arrived": "2025-03-04T10:00:00Z", "writers": [AGENT],
        "documents": [{"id": DOCUMENT, "label": "Visit", "created": "2023-05-31T14:30:00-05:00", "createdAsWritten": "202305311430-0500", "retrieved": "2025-03-01", "retrievedFrom": "https://clinic.example/"}],
        "activities": ["Pull"], "sessions": [{"id": ID, "kind": "import", "label": None}]}
LEAD = {"record": ID, "statements": [{"predicate": "cascade:displayName", "value": "Metformin", "literal": True},
                                     {"predicate": "cascade:medicationCode", "value": "https://identifiers.org/rxnorm:6809",
                                      "literal": False}]}
HISTORY = {"lead": ID, "medication": "Metformin", "code": "6809", "status": "active", "lifecycle": "active",
           "started": "2020-01-01", "written": "2020-01-02", "ended": "2024-01-01"}
# A dosage that states a value for every kind of term the vocabulary has for one, so each field of the schema is read.
DOSAGE = {"sequence": "1", "text": "Take 1 tablet twice a day with meals", "asNeeded": False, "asNeededReasonCodes": ["http://snomed.info/id/22253000"],
          "asNeededReasonCodesInOtherSystem": [{"system": "http://www.nlm.nih.gov/research/umls", "code": "C0030193"}],
          "asNeededReasonText": "pain", "dose": "1", "doseComparator": ">=", "doseUnit": "{tbl}", "doseUnitText": "tablet",
          "doseLow": "1", "doseLowUnit": "{tbl}", "doseLowUnitText": "tablet", "doseHigh": "2", "doseHighUnit": "{tbl}",
          "rate": "100", "rateUnit": "mL/h", "rateNumerator": "500", "rateNumeratorComparator": "<", "rateNumeratorUnit": "mL",
          "rateDenominator": "2", "rateDenominatorUnit": "h", "rateLow": "50", "rateLowUnit": "mL/h", "rateHigh": "100", "rateHighUnit": "mL/h",
          "maxPerPeriodNumerator": "8", "maxPerPeriodNumeratorUnitText": "tablet", "maxPerPeriodDenominator": "1",
          "maxPerPeriodDenominatorUnit": "d", "maxPerAdministration": "2", "maxPerAdministrationUnitText": "tablet",
          "maxPerLifetime": "1000", "maxPerLifetimeUnit": "mg", "doseRateTypeCodes": ["http://snomed.info/id/229799001"],
          "doseRateTypeCodesInOtherSystem": [{"system": "http://terminology.hl7.org/CodeSystem/dose-rate-type", "code": "ordered"}],
          "timingCodes": ["http://snomed.info/id/229799001"], "timingCodesInOtherSystem": [
              {"system": "http://terminology.hl7.org/CodeSystem/v3-GTSAbbreviation", "code": "BID"}], "timingCodeText": "BID",
          "frequency": "1", "frequencyMax": "2", "period": "4", "periodMax": "6", "periodUnit": "h", "whens": ["AC"], "offset": "30",
          "timesOfDay": ["08:00:00"], "daysOfWeek": ["mon", "fri"], "count": "5", "countMax": "7", "duration": "5", "durationMax": "10",
          "durationUnit": "min", "events": ["2026-03-06", "2026-03"], "boundsStart": "2026-03-01", "boundsEnd": "2026-09-30",
          "boundsDuration": "30", "boundsDurationComparator": ">", "boundsDurationUnit": "d", "boundsLow": "10", "boundsLowUnit": "d",
          "boundsHigh": "14", "boundsHighUnit": "d", "routeCodes": ["http://snomed.info/id/26643006"],
          "routeCodesInOtherSystem": [{"system": "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl", "code": "C38288"}],
          "siteText": "left arm", "siteCodes": ["http://snomed.info/id/368208006"],
          "siteCodesInOtherSystem": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActSite", "code": "LA"}],
          "methodText": "Slow Push", "methodCodes": ["http://snomed.info/id/420287000"],
          "methodCodesInOtherSystem": [{"system": "http://example.org/methods", "code": "IVP"}],
          "additionalInstructionTexts": ["with meals", "may cause drowsiness"],
          "additionalInstructionCodes": ["http://snomed.info/id/311504000"],
          "additionalInstructionCodesInOtherSystem": [{"system": "http://example.org/instructions", "code": "WITHMEAL"}],
          "patientInstructionText": "Do not overtake"}
# A dispense that states a status reason, a type and a performer, and a medication that states a status reason: each term of part 7's
# second half, so each field of the schema is read.
STATUS_REASON = {"texts": ["Changed to sertraline", "Side effects"], "codes": ["http://snomed.info/id/182868002"],
                 "codesInOtherSystem": [{"system": "http://example.org/status-reasons", "code": "CHG-1"}]}
DISPENSE_TYPE = {"text": "Partial fill", "codes": ["http://snomed.info/id/182868002"],
                 "codesInOtherSystem": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "FFP"}]}
DISPENSE_MEMBER = {**MEMBER, "ref": "dispense@r:25a4876c740b", "versionRef": "dispense@v:25a4876c740b", "name": "Metformin",
                   "statusReason": {"texts": ["Prescriber cancelled the order"]}, "dispenseType": DISPENSE_TYPE, "performer": OTHER}
INCLUDED_MEMBER = {**MEMBER, "fields": [{"field": "https://ns.cascadeprotocol.org/cascade#onsetDate", "value": "2020-01-01"},
                                        {"field": "https://ns.cascadeprotocol.org/cascade#dose", "value": "5", "part": "dosage",
                                         "valueLabel": "Five", "node": NODE}],
                   "from": FROM, "dosages": [{"dose": "5", "doseUnit": "mg", "frequency": "1", "period": "1", "periodUnit": "d"}, DOSAGE],
                   "statusReason": STATUS_REASON, "exposure": {"start": "2026-03-01", "startBasis": "written-date",
                                                               "end": "2026-09-30", "endBasis": "supply-end", "ongoing": True}}
REACTIONS = [{"node": f"{OTHER}#reaction-Xt3kQ9wLmP2vRb7_", "manifestationTexts": ["Hives"],
              "manifestationCodes": ["http://snomed.info/id/247472004"], "manifestationCodesInOtherSystem": ["HIVES"],
              "severity": "mild", "severityCode": "http://snomed.info/id/255604002", "onset": "2024-03-02",
              "description": "Itchy welts within minutes", "notes": ["Settled with an antihistamine"]},
             {"node": f"{OTHER}#reaction-Yt3kQ9wLmP2vRb7_", "manifestationTexts": ["Wheezing"],
              "severityCode": "http://snomed.info/id/371924009"}]
ALLERGY_MEMBER = {**MEMBER, "ref": "allergy@r:25a4876c740b", "versionRef": "allergy@v:25a4876c740b", "name": "Peanut",
                  "reactions": REACTIONS, "severityStatedForAllergy": "moderate",
                  "severityCodeStatedForAllergy": "http://snomed.info/id/6736007"}
# A blood pressure of two components, the systolic paired with the diastolic (rule C6d), and a panel naming two members.
COMPONENTS = [{"node": f"{OTHER}#component-Xt3kQ9wLmP2vRb7_", "name": "Systolic blood pressure",
               "codes": ["http://loinc.org/rdf/8480-6"],
               "codesInOtherSystem": [{"system": "http://example.org/vitals", "code": "SYS"}], "value": "120",
               "unit": "mm[Hg]", "flag": "https://ns.cascadeprotocol.org/codes/observationinterpretation/N",
               "ranges": [{"node": f"{OTHER}#component-Xt3kQ9wLmP2vRb7_-reference-range-Zt3kQ9wLmP2vRb7_", "high": "130",
                           "highUnit": "mm[Hg]"}],
               "pairedDiastolic": f"{OTHER}#component-Yt3kQ9wLmP2vRb7_"},
              {"node": f"{OTHER}#component-Yt3kQ9wLmP2vRb7_", "name": "Diastolic blood pressure",
               "codes": ["http://loinc.org/rdf/8462-4"], "value": "80", "unit": "mm[Hg]"},
              {"node": f"{OTHER}#component-Wt3kQ9wLmP2vRb7_", "name": "Body position",
               "valueCodes": ["http://snomed.info/id/33586001"], "value": "Sitting position",
               "flag": ["https://ns.cascadeprotocol.org/codes/observationinterpretation/A",
                        "https://ns.cascadeprotocol.org/codes/observationinterpretation/H"]}]
OBSERVATION_MEMBER = {**MEMBER, "ref": "observation@r:25a4876c740b", "versionRef": "observation@v:25a4876c740b",
                      "name": "Blood pressure", "components": COMPONENTS}
PANEL_MEMBER = {**MEMBER, "ref": "observation@r:25a4876c740b", "versionRef": "observation@v:25a4876c740b",
                "name": "Vital signs", "members": [{"record": ID, "ref": "observation@r:25a4876c740b", "pairedDiastolic": OTHER},
                                                   {"record": OTHER}]}
# A result with every value, method, site, specimen and order a member can show, whose class its code gave by the table.
SPECIMEN_TYPE = {"text": "Serum", "codes": ["http://snomed.info/id/119364003"],
                 "codesInOtherSystem": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0487", "code": "SER"}]}
SAMPLED = {"node": f"{OTHER}#sampled-data-Xt3kQ9wLmP2vRb7_", "origin": "2048", "originUnit": "uV", "originUnitText": "uV",
           "intervalMilliseconds": "10", "factor": "1.612", "lowerLimit": "-3300", "upperLimit": "3300", "dimensions": "1",
           "values": "2041 2043 E 2047 L U"}
RESULT_MEMBER = {**MEMBER, "ref": "observation@r:25a4876c740b", "versionRef": "observation@v:25a4876c740b", "name": "Potassium",
                 "laboratory": {"answer": "by-table", "table": DOCUMENT},
                 "method": {"text": "Ion selective electrode measurement", "codes": ["http://snomed.info/id/703445001"]},
                 "bodySite": {"codesInOtherSystem": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActSite", "code": "LA"}]},
                 "interpretationTexts": ["High", "Repeat in a week"],
                 "specimens": [{"record": ID, "ref": "specimen@r:25a4876c740b", "type": SPECIMEN_TYPE, "collected": "2025-03-27"},
                               {"record": OTHER, "report": ID}],
                 "basedOn": [{"record": ID, "ref": "medication@r:25a4876c740b"}, {"record": OTHER}]}
VALUE_MEMBERS = [{**MEMBER, "laboratory": {"answer": word}, **value} for word, value in (
    ("stated", {"valueBoolean": False}), ("unknown", {"valueDateTime": "2019-04"}), ("no", {"valueTimeOfDay": "07:30:00"}),
    ("unknown", {"valuePeriod": {"start": "2019-04-02"}}), ("unknown", {"valuePeriod": {"start": "2019", "end": "2020-01"}}),
    ("unknown", {"sampledData": SAMPLED}),
    ("unknown", {"sampledData": {**{k: v for k, v in SAMPLED.items() if k != "values"}, "traceNotSent": True}}),
    ("unknown", {"components": [
        {"node": f"{OTHER}#component-Xt3kQ9wLmP2vRb7_", "valueBoolean": True, "interpretationTexts": ["Normal for age"]},
        {"node": f"{OTHER}#component-Yt3kQ9wLmP2vRb7_", "valueDateTime": "2019-04-02T07:30:00Z"},
        {"node": f"{OTHER}#component-Zt3kQ9wLmP2vRb7_", "valueTimeOfDay": "07:30:00"},
        {"node": f"{OTHER}#component-Wt3kQ9wLmP2vRb7_", "valuePeriod": {"end": "2020"}},
        {"node": f"{OTHER}#component-Vt3kQ9wLmP2vRb7_", "sampledData": SAMPLED}]}))]
REPORT_MEMBER = {**MEMBER, "ref": "report@r:25a4876c740b", "versionRef": "report@v:25a4876c740b", "name": "Skin biopsy",
                 "specimens": [{"record": ID, "status": "entered-in-error", "negative": True}], "basedOn": [{"record": OTHER}],
                 "media": [{"node": f"{OTHER}#media-Xt3kQ9wLmP2vRb7_", "comment": "Margin, 40x", "link": "Media/slide-1"},
                           {"node": f"{OTHER}#media-Yt3kQ9wLmP2vRb7_", "link": "Media/slide-2"}]}
SPECIMEN_MEMBER = {**MEMBER, "ref": "specimen@r:25a4876c740b", "versionRef": "specimen@v:25a4876c740b", "name": "Serum",
                   "status": "available", "specimenType": SPECIMEN_TYPE, "specimenCollected": "2025-03-27T07:45:00Z"}
# A medication's product, order and first fill, and the two substitutions apart: what a prescriber allows, and what a
# dispense did.
QUANTITY = {"value": "250", "unit": "mg", "unitText": "mg"}
RATIO = {"numerator": QUANTITY, "denominator": {"value": "5", "unit": "mL"}}
CODED = {"text": "Oral suspension", "codes": ["http://snomed.info/id/385024007"],
         "codesInOtherSystem": [{"system": "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl", "code": "C68992"}]}
ONE_CODE = [{"system": "http://terminology.hl7.org/CodeSystem/medicationrequest-category", "code": "outpatient"}]
MEDICATION_MEMBER = {**MEMBER, "medicationForm": CODED, "packageAmount": RATIO, "medicationCategories": ONE_CODE,
                     "ingredients": [{"node": f"{OTHER}#ingredient-Xt3kQ9wLmP2vRb7_", "item": CODED, "isActive": False,
                                      "strength": RATIO}],
                     "batch": {"node": f"{OTHER}#batch-Xt3kQ9wLmP2vRb7_", "lotNumber": "A-4471", "expirationDate": "2027-03"},
                     "requestPriority": "urgent", "dispenseInterval": {"value": "3", "unit": "wk"},
                     "initialFill": {"node": f"{OTHER}#dispense-request-Xt3kQ9wLmP2vRb7_-initial-fill-Xt3kQ9wLmP2vRb7_",
                                     "duration": {"value": "14", "unit": "d"}, "quantity": QUANTITY},
                     "requestedSubstitution": {"node": f"{OTHER}#requested-substitution-Xt3kQ9wLmP2vRb7_", "allowed": False,
                                               "allowedAs": CODED, "reason": CODED}}
SUBSTITUTED_MEMBER = {**DISPENSE_MEMBER, "dispensedSubstitution": {
    "node": f"{OTHER}#dispensed-substitution-Xt3kQ9wLmP2vRb7_", "wasSubstituted": True, "type": CODED,
    "reason": {"texts": ["Formulary policy", "Out of stock"]}}}
NOTE_MEMBER = {**MEMBER, "ref": "note@r:25a4876c740b", "versionRef": "note@v:25a4876c740b", "name": "Procedure note",
               "noteCategories": ONE_CODE, "documentedActs": {"texts": ["Colonoscopy"]}, "facilityType": CODED,
               "practiceSetting": CODED, "replaces": [{"record": ID, "ref": "note@r:25a4876c740b"}],
               "appends": [{"record": OTHER}, {"identifier": {"system": "urn:oid:2.16.840.1.113883.19.5", "value": "CCD-0041"}}]}
# A relative: every field a family history states, and one whose conditions are absent for a reason.
FAMILY_MEMBER = {**MEMBER, "ref": "family-history@r:25a4876c740b", "versionRef": "family-history@v:25a4876c740b",
                 "name": "Maternal aunt", "familyHistoryStatus": "partial", "relationship": CODED, "relativeName": "Aunt Susan",
                 "birthSex": [{"system": "http://hl7.org/fhir/administrative-gender", "code": "female"}],
                 "administrativeGender": "female",
                 "born": {"date": "1948-05", "asWritten": "after the war", "periodStart": "1948", "periodEnd": "1949"},
                 "relativeAge": {"age": {"value": "66", "unit": "a"}, "ageRange": {"low": {"value": "60"}},
                                 "text": "in her sixties", "estimated": True},
                 "deceased": True, "dateOfDeath": "2014", "ageAtDeath": {"age": {"value": "66", "unit": "a"}},
                 "deceasedText": "died in the nineties",
                 "conditions": [{"node": f"{OTHER}#family-member-condition-Xt3kQ9wLmP2vRb7_", "condition": CODED,
                                 "outcome": CODED, "contributedToDeath": True,
                                 "onset": {"age": {"value": "58", "unit": "a"}}, "addedNoteTexts": ["On screening."]}]}
FAMILY_UNKNOWN = {**MEMBER, "ref": "family-history@r:25a4876c740b", "versionRef": "family-history@v:25a4876c740b",
                  "name": "Father", "familyHistoryStatus": "health-unknown",
                  "notKnown": [{"property": "https://ns.cascadeprotocol.org/cascade#familyMemberCondition",
                                "reasons": ["https://ns.cascadeprotocol.org/codes/data-absent-reason/asked-unknown"]}]}
RESULT_VALUE = "https://ns.cascadeprotocol.org/cascade#resultValueKind"
# Who took part: every part of a participant, and the parts each kind of record gives.
WHO = {"node": f"{OTHER}#performer-Xt3kQ9wLmP2vRb7_", "name": "Dr. Rosa Lind", "organizationName": "Fernhill Labs",
       "practitioner": {"record": ID, "ref": "practitioner@r:25a4876c740b"},
       "organization": {"record": OTHER, "ref": "organization:7d1b8e35f9c4"},
       "types": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ParticipationType", "code": "ATND"}],
       "specialty": {"texts": ["Family medicine"],
                     "codesInOtherSystem": [{"system": "http://nucc.org/provider-taxonomy", "code": "207Q00000X"}]},
       "periodStart": "2025-03-04T09:05:00Z", "periodEnd": "2025-03-04T09:30:00Z"}
UNNAMED = {"node": f"{OTHER}#performer-Yt3kQ9wLmP2vRb7_", "notKnown": [
    {"property": "http://xmlns.com/foaf/0.1/name", "reasons": ["https://ns.cascadeprotocol.org/codes/nullflavor/MSK"]}]}
VISIT_LINK = {"record": OTHER, "ref": "encounter@r:3c7e9a10b5d2"}
PROCEDURE_WHO = {**MEMBER, "ref": "procedure@r:25a4876c740b", "performers": [WHO, UNNAMED], "recorder": WHO, "asserter": WHO,
                 "informationSources": [WHO], "encounters": [VISIT_LINK], "locationNames": ["Fernhill Clinic, room 4"]}
REQUEST_WHO = {**MEMBER, "requesters": [WHO], "intendedPerformers": [WHO], "intendedDispensers": [WHO],
               "dispenseRequesters": [WHO], "recorder": WHO, "informationSources": [WHO], "manufacturer": WHO,
               "encounters": [{"record": OTHER}]}
DISPENSE_WHO = {**DISPENSE_MEMBER, "performers": [WHO], "medicationReceivers": [WHO], "manufacturer": WHO, "authors": [WHO],
                "dispensedSubstitution": {"node": f"{OTHER}#dispensed-substitution-Xt3kQ9wLmP2vRb7_", "wasSubstituted": True,
                                          "responsibleParties": [WHO]}}
RESULT_WHO = {**MEMBER, "ref": "lab-result@r:25a4876c740b", "resultPerformers": [WHO], "authors": [WHO]}
REPORT_WHO = {**MEMBER, "ref": "report@r:25a4876c740b", "reportIssuers": [WHO], "resultsInterpreters": [WHO]}
NOTE_WHO = {**MEMBER, "ref": "note@r:25a4876c740b", "authors": [WHO], "authenticators": [WHO], "custodian": WHO,
            "legalAuthenticator": WHO, "dataEnterer": WHO, "intendedRecipients": [WHO], "documentedServicePerformers": [WHO],
            "encounters": [VISIT_LINK, {"record": ID}]}
VISIT_MEMBER = {**MEMBER, "ref": "encounter@r:25a4876c740b", "versionRef": "encounter@v:25a4876c740b", "name": "Office visit",
                "status": "finished",
                "encounterClass": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "AMB"},
                "encounterTypes": {"texts": ["Follow-up", "Office visit"]}, "encounterPeriod": {"start": "2025-03-04T09:00:00Z"},
                "dischargeDisposition": CODED, "encounterDiagnoses": [{"record": ID, "ref": "condition@r:25a4876c740b"}],
                "encounterParticipants": [WHO], "serviceProvider": {"record": OTHER, "ref": "organization:7d1b8e35f9c4"},
                "partOf": VISIT_LINK, "locationNames": ["Fernhill Clinic"], "reason": {"texts": ["Knee pain"]},
                "recordsOfVisit": [{"record": ID, "ref": "procedure@r:25a4876c740b"}], "partsOfVisit": [VISIT_LINK]}
PRACTITIONER_MEMBER = {**MEMBER, "ref": "practitioner@r:25a4876c740b", "versionRef": "practitioner@v:25a4876c740b",
                       "name": "Rosa Lind, MD", "status": None,
                       "identifiers": [{"system": "http://hl7.org/fhir/sid/us-npi", "value": "1234567893"}]}
HEADER_WHO = {"id": DOCUMENT, "authors": [WHO], "legalAuthenticator": WHO, "authenticators": [WHO], "custodian": WHO, "dataEnterer": WHO,
              "informationSources": [WHO], "intendedRecipients": [WHO], "documentedServicePerformers": [WHO]}
# What a source document's header says of itself, among what a record came from.
HEADER_FROM = {**FROM, "documents": [{"id": DOCUMENT, "title": "Continuity of Care Document", "language": "en-US",
                              "identifiers": [{"system": "urn:oid:2.16.840.1.113883.19.5", "value": "CCD-0042"}],
                              "setIdentifier": {"system": "urn:oid:2.16.840.1.113883.19.5", "value": "SET-7"},
                              "version": "2", "type": CODED, "documentedActs": {"texts": ["Care provision"]},
                              "replaces": [{"identifier": {"system": "urn:oid:2.16.840.1.113883.19.5", "value": "CCD-0041"},
                                            "ref": "note@r:25a4876c740b"}], "appends": [{"record": OTHER}]}]}
JUDGED = [{"record": ID, "ref": "medication@r:25a4876c740b",
           "judgments": [{**JUDGMENT, "verdict": "https://ns.cascadeprotocol.org/cascade#Same", "members": ["medication@r:25a4876c740b"]},
                         {**JUDGMENT, "verdict": "https://ns.cascadeprotocol.org/cascade#Before", "earlier": ID}]},
          {"record": OTHER, "judgments": []}]
CANDIDATE = {"for": ID, "ref": "medication@e:25a4876c740b", "name": "Metformin", "status": "active", "reason": "same-code"}
REVISION = {"id": ID, "version": OTHER, "written": "2025-03-04T10:00:00Z", "sourceChanged": None, "observedAsOf": None,
            "observedAsOfBasis": None,
            "documents": [DOCUMENT], "acts": [OTHER], "follows": []}
RECORD = {"id": ID, "kind": "medication", "sourceRecordId": None, "heads": [ID], "entry": None, "judgments": [JUDGMENT],
          "current": {"revision": ID, "version": OTHER}}
ADDRESS = {"node": f"{OTHER}#address-VbYvQgkzZ1uWq0aT", "use": "home", "type": "both", "street": "49 Meadow St\nApt 2",
           "locality": "Mounds", "district": "Creek", "region": "OK", "postalCode": "74047", "country": "US",
           "text": "49 Meadow St, Apt 2, Mounds OK 74047", "periodStart": "2020-07-22", "periodEnd": "2024"}
CONTACT_POINT = {"node": f"{OTHER}#contact-point-VbYvQgkzZ1uWq0aT", "system": "phone", "value": "(555) 555-0148",
                 "use": "mobile", "rank": 1, "periodStart": "2020-07-22", "periodEnd": "2024"}
CDC_RACE = "urn:oid:2.16.840.1.113883.6.238"
NOT_KNOWN = [{"property": "https://ns.cascadeprotocol.org/cascade#raceCode",
              "reasons": ["https://ns.cascadeprotocol.org/codes/nullflavor/ASKU"]}]
PROFILE = {
    "name": "Amy Baxter", "identifiersHeld": 2, "birthDate": "1987-02-20", "administrativeGender": "female", "deceased": False,
    "names": [{"node": f"{OTHER}#name-VbYvQgkzZ1uWq0aT", "use": "official", "given": "Amy", "otherGiven": "V. Rose",
               "family": "Baxter", "prefix": "Dr.", "suffix": "PharmD", "text": "Dr. Amy V. Rose Baxter, PharmD",
               "periodStart": "2020-07-22"},
              {"node": f"{OTHER}#name-WbYvQgkzZ1uWq0aT", "use": "old", "family": "Shaw", "periodEnd": "2020-07-22"}],
    "addresses": [ADDRESS], "contactPoints": [CONTACT_POINT],
    "communications": [{"node": f"{OTHER}#communication-VbYvQgkzZ1uWq0aT", "language": "es-MX", "preferred": True}],
    "race": [{"node": f"{OTHER}#race-VbYvQgkzZ1uWq0aT", "codes": [{"system": CDC_RACE, "code": "2106-3"}], "text": "White"}],
    "ethnicity": [{"node": f"{OTHER}#ethnicity-VbYvQgkzZ1uWq0aT", "notKnown": NOT_KNOWN}],
    "tribalAffiliations": [{"node": f"{OTHER}#tribal-affiliation-VbYvQgkzZ1uWq0aT", "enrolled": False, "affiliation": {
        "text": "Cherokee Nation, Oklahoma",
        "codesInOtherSystem": [{"system": "http://terminology.hl7.org/CodeSystem/v3-TribalEntityUS", "code": "39"}]}}],
    "sex": [{"system": "http://snomed.info/sct", "code": "248152002"}],
    "birthSex": [{"system": "http://terminology.hl7.org/CodeSystem/v3-AdministrativeGender", "code": "F"}],
    "genderIdentity": {"codes": [{"system": "http://snomed.info/sct", "code": "446141000124107"}], "texts": ["Woman"]},
    "maritalStatus": {"text": "Married"}, "multipleBirth": True, "birthOrder": 2,
    "contactParties": [{"node": f"{OTHER}#contact-party-VbYvQgkzZ1uWq0aT", "relationshipTexts": ["Mother"], "relationships": [
        {"system": "http://terminology.hl7.org/CodeSystem/v3-RoleCode", "code": "MTH"}],
        "names": [{"node": f"{OTHER}#contact-party-VbYvQgkzZ1uWq0aT-name-VbYvQgkzZ1uWq0aT", "text": "Rosa Shaw"}],
        "addresses": [ADDRESS], "contactPoints": [CONTACT_POINT], "periodStart": "2012", "periodEnd": "2026-01"}],
    "notKnown": NOT_KNOWN}
ORGANIZATION = {"name": "Example Clinic", "identifiersHeld": 1, "addresses": [ADDRESS], "contactPoints": [CONTACT_POINT],
                "type": {"texts": ["Healthcare Provider"], "codesInOtherSystem": [
                    {"system": "http://terminology.hl7.org/CodeSystem/organization-type", "code": "prov"}]},
                "partOf": ID}
GAPS = [{"document": DOCUMENT, "documentRef": "doc:2bde9d43b34c", "gaps": [
            {"kind": "https://adapter.example/gaps#doseAndRateNotCarried", "at": "/entry/0/resource/dosageInstruction/2/doseAndRate/1",
             "value": "2 tablets", "record": ID, "recordRef": "medication@r:25a4876c740b"},
            {"kind": "https://adapter.example/gaps#resourceTypeNotMapped", "at": "/entry/1", "value": None, "record": None}]},
        {"document": DOCUMENT, "gaps": []}, {"document": DOCUMENT, "gaps": None}]
IMPORT_ROW = {"id": ID, "kind": "import", "started": "2025-03-04T10:00:00Z", "label": None, "adapter": "FHIR",
              "documents": [DOCUMENT], "documentRefs": ["doc:2bde9d43b34c"], "added": 2, "changed": 0,
              "importedFor": {"judgment": "judgment:3f1c4a599c2e", "person": "person:6a7d1b8e4f20"}}
REFERRED = {"iri": ID, "kind": "medication", "is": "version", "record": OTHER}
PROFILE_REF = "patient-profile:25a4876c740b"
ANSWERS = {"isMe": {"verdict": "about", "subject": "person:7c2d9e415a8b", "members": [PROFILE_REF]},
           "notMe": {"verdict": "notAbout", "subject": "person:7c2d9e415a8b", "members": [PROFILE_REF]}}
MESSAGE = {"conversation": ID, "position": 1, "message": OTHER, "at": "2026-04-02T16:10:00Z", "saidBy": OTHER,
           "saidByName": "the patient", "role": "https://ns.cascadeprotocol.org/cascade#RelatedPersonRole",
           "byAIModel": False, "version": None, "kind": None, "words": "He was wheezing after practice.", "cited": []}
MADE_FROM = {"thing": ID, "kind": "record", "message": OTHER, "conversation": ID, "position": 2, "words": "Yes, add it."}
INVOLVEMENT = {"thing": ID, "kind": "message", "involvement": "https://ns.cascadeprotocol.org/cascade#AIGenerated",
               "model": OTHER}
UNANSWERED = {"kind": "profile-unanswered", "about": ID, "names": [], "answers": ANSWERS}
LOOKED = {"name": "Fernhill Family Clinic", "records": {"allergy": 1}, "received": ["2025-10-05"],
          "holdsSubjectsRecords": False}
VALID = {
    "entries request": [{}, ASKED,
                        {"kind": ["report", "note"], "sort": ["unanswered", "date"], "order": "desc", "fields": ["class"]},
                        {"kind": ["medication"]}, {"sort": "unanswered"}, {"sort": ["name"]},
                        {"kind": "condition", "conditionStatus": "current", "sort": "records", "order": "desc"},
                        {"sort": ["records", "date"]},
                        {"kind": "lab-result", "test": "4548-4"}, {"kind": ["lab-result"], "test": "hemoglobin"},
                        {"include": ["lead", "members", "history", "from", "judgments"]}, {"include": ["from"]},
                        {"status": ["active", None]}, {"status": None}, {"notStatus": "completed"}, {"notStatus": ["completed", None]},
                        {"notStatus": None}, {"entered": True}, {"kind": "medication", "answered": False, "notSupplement": True},
                        {"kind": ["note"], "hasText": True}, {"kind": "report", "hasText": False, "class": ["ecg", "other"]},
                        {"kind": "allergy", "noneKnown": False}, {"kind": "lab-result", "class": "questionnaire"},
                        {"kind": "report", "class": "pathology"}, {"kind": ["note"], "class": ["questionnaire", "other"]},
                        {"kind": "lab-result", "class": ["text", "question"]},
                        {"kind": "note", "class": ["ecg", "imaging"]}, {"kind": "lab-result", "class": "pathology-section"},
                        {"kind": "condition", "conditionStatus": "current"},
                        {"kind": ["condition"], "conditionStatus": ["past", "says-no"]},
                        {"kind": "condition", "conditionStatus": "unstated"},
                        {"include": ["report", "results", "notes", {"name": "lead", "fields": ["value"]},
                                     {"name": "results"}, {"name": "members", "fields": []}]},
                        {"include": ["members", {"name": "from", "fields": ["writers", "arrived", "documents", "sessions"]}]}],
    "entries answer": [{"items": []},
                       {"items": [{"ref": "medication@e:25a4876c740b", "name": "Metformin", "status": "active",
                                   "dose": ["a", "b"], "sources": 2, "takingAnswer": TAKING},
                                  {"name": None},
                                  {"ref": "variant@e:25a4876c740b", "name": "BRCA2", "codes": ["https://identifiers.org/clinvar:1"]},
                                  {"ref": "lab-result@e:25a4876c740b", "name": "HbA1c", "date": "2025-03", "flag": ["H", "HH"],
                                   "flagMeaning": "critical-high"},
                                  {"ref": "lab-result@e:25a4876c740b", "name": "x", "flag": ["H", "L"],
                                   "flagMeaning": ["high", "low"]},
                                  {"ref": "lab-result@e:25a4876c740b", "name": "Potassium", "flagWords": ["Critical high"],
                                  "disagreements": ["different-result-values", "flag-words-not-shown"]},
                                 {"ref": "lab-result@e:25a4876c740b", "name": "Blood pressure", "flaggedComponents": [
                                      {"name": "Systolic", "codes": ["http://loinc.org/rdf/8480-6"], "value": "210", "unit": "mm[Hg]",
                                       "flag": "HH", "flagMeaning": "critical-high"},
                                      {"codesInOtherSystem": [{"system": "http://example.org/local", "code": "DIA"}], "flag": ["H", "POS"],
                                       "flagMeaning": "high"}]},
                                  {"ref": "lab-result@e:25a4876c740b", "name": "Potassium", "notKnown": [
                                      {"property": RESULT_VALUE, "reasons": [], "words": ["Sample spoiled, please repeat"]}]},
                                  {"ref": "observation@e:25a4876c740b", "name": "Blood pressure", "notKnown": [
                                      {"property": RESULT_VALUE, "labels": ["Not Performed"],
                                       "reasons": ["https://ns.cascadeprotocol.org/codes/data-absent-reason/not-performed"],
                                       "component": {"name": "Diastolic", "codes": ["http://loinc.org/rdf/8462-4"]}}]}],
                        "next": CURSOR},
                       {"items": [{"ref": "report@e:25a4876c740b", "name": "ECG", "class": "ecg"},
                                  {"ref": "report@e:25a4876c740b", "name": "Scan", "class": "imaging"},
                                  {"ref": "report@e:25a4876c740b", "name": "Biopsy", "class": "pathology"},
                                  {"ref": "report@e:25a4876c740b", "name": "Other", "class": "other"},
                                  {"ref": "note@e:25a4876c740b", "name": "PHQ-9", "class": "questionnaire"},
                                  {"ref": "note@e:25a4876c740b", "name": "Visit", "class": "other"},
                                  {"ref": "note@e:25a4876c740b", "name": "Diagnostic imaging", "class": "imaging"},
                                  *[{"ref": "lab-result@e:25a4876c740b", "name": "x", "class": word, "test": "8601-7"}
                                    for word in ("ecg", "pathology-section", "questionnaire", "text", "question", "other")]]},
                       {"items": [{"ref": "medication@e:25a4876c740b", "name": "Atarax", "ingredientName": "hydroxyzine"},
                                  {"ref": "medication@e:25a4876c740b", "name": "Lotrel",
                                   "ingredientName": ["amlodipine", "benazepril"],
                                   "takingAnswer": {**TAKING, "records": [ID, OTHER]}}]},
                       {"items": [{"ref": "allergy@e:25a4876c740b", "name": "Peanut", "status": "active", "criticality": "high",
                                   "severity": "mild", "severityNotRanked": True, "members": [ALLERGY_MEMBER]},
                                  {"ref": "allergy@e:25a4876c740b", "name": "Latex", "severityNotRanked": True},
                                  {"ref": "medication@e:25a4876c740b", "name": "Amlodipine", "status": "active", "directionsDiffer": True,
                                   "disagreements": ["do-not-take"]},
                                  {"ref": "allergy@e:25a4876c740b", "name": "Shellfish", "severity": "severe"}]},
                       {"items": [{"ref": "observation@e:25a4876c740b", "name": "Blood pressure",
                                   "members": [OBSERVATION_MEMBER, PANEL_MEMBER]}]},
                       # Each answer to whether a result is a laboratory's, on a row of either stored kind, and a specimen's row.
                       {"items": [{"ref": "lab-result@e:25a4876c740b", "name": "x", "laboratory": {"answer": "stated"}},
                                  {"ref": "observation@e:25a4876c740b", "name": "x", "class": "text", "test": "2823-3",
                                   "laboratory": {"answer": "by-table", "table": DOCUMENT}, "members": [RESULT_MEMBER]},
                                  {"ref": "observation@e:25a4876c740b", "name": "x", "laboratory": {"answer": "unknown"},
                                   "members": VALUE_MEMBERS},
                                  {"ref": "observation@e:25a4876c740b", "name": "x", "laboratory": {"answer": "no", "table": DOCUMENT}},
                                  {"ref": "report@e:25a4876c740b", "name": "x", "members": [REPORT_MEMBER]},
                                  {"ref": "specimen@e:25a4876c740b", "name": "Serum", "date": "2025-03-27", "members": [SPECIMEN_MEMBER]}]},
                       # Each word a date's basis can be, beside its date, and a variant interpretation's two dates.
                       {"items": [*[{"ref": "medication@e:25a4876c740b", "name": "Metformin", "date": "2025-07-04", "dateBasis": word}
                                    for word in ("use-start", "use-time", "written-date", "indexed-date", "planned-time")],
                                  {"ref": "variant-interpretation@e:25a4876c740b", "name": "x", "members": [
                                      {**MEMBER, "ref": "variant-interpretation@r:25a4876c740b", "issued": "2024-03-12T09:30:00Z",
                                       "effective": "2024-03-10"}]},
                                  {"ref": "medication@e:25a4876c740b", "name": "x", "members": [
                                      {**MEMBER, "exposure": {"start": "2025-03-10", "startBasis": "use-time"}}]}]},
                       {"items": [{"ref": "medication@e:25a4876c740b", "name": "Metformin", "lead": LEAD, "history": HISTORY,
                                   "from": FROM, "members": [INCLUDED_MEMBER, MEMBER], "judgments": JUDGED},
                                  {"ref": "medication@e:25a4876c740b", "name": "Bare", "lead": {"record": ID, "statements": []},
                                   "history": {"lead": ID}, "members": []},
                                  {"ref": "medication@e:25a4876c740b", "name": "Slim", "from": {"arrived": "2025-03-04T10:00:00Z"},
                                   "members": [{**MEMBER, "from": {"writers": [AGENT]}}]},
                                  {"ref": "dispense@e:25a4876c740b", "name": "Metformin", "members": [DISPENSE_MEMBER]}]},
                       {"items": [{"ref": "medication@e:25a4876c740b", "name": "Amoxicillin", "members": [MEDICATION_MEMBER]},
                                  {"ref": "dispense@e:25a4876c740b", "name": "Amoxicillin", "members": [SUBSTITUTED_MEMBER]},
                                  {"ref": "note@e:25a4876c740b", "name": "Procedure note", "members": [NOTE_MEMBER],
                                   "from": HEADER_FROM},
                                  {"ref": "family-history@e:25a4876c740b", "name": "Maternal aunt",
                                   "members": [FAMILY_MEMBER, FAMILY_UNKNOWN]}]},
                       {"items": [{"ref": "encounter@e:25a4876c740b", "name": "Office visit", "status": "finished",
                                   "date": "2025-03-04", "members": [VISIT_MEMBER], "from": {**FROM, "documents": [HEADER_WHO]}},
                                  {"ref": "encounter@e:25a4876c740b", "name": "Annual visit", "status": "planned", "negative": True,
                                   "date": "2027-03-01", "dateBasis": "planned-time"},
                                  {"ref": "practitioner@e:25a4876c740b", "name": "Rosa Lind, MD",
                                   "members": [PRACTITIONER_MEMBER]}],
                        "visitsNotSent": [{"record": OTHER, "ref": "encounter@r:3c7e9a10b5d2", "earliest": "2025-03-04",
                                           "latest": "2025-03-05", "records": [{"record": ID, "ref": "note@r:25a4876c740b"}]},
                                          {"record": OTHER, "records": [{"record": ID}]}]}],
    "entry request": [{"entry": "medication@e:25a4876c740b"}, {"entry": ID},
                      {"entry": ID, "include": ["lead", "members", "history", "from", "judgments"]}, {"entry": ID, "include": []}],
    "entry answer": [None, SHOWN,
                     {**SHOWN, "ingredientName": "hydroxyzine", "lead": LEAD, "history": HISTORY, "from": FROM,
                      "members": [INCLUDED_MEMBER], "judgments": JUDGED},
                     {**SHOWN, "ingredientName": ["amlodipine", "benazepril"],
                      "takingAnswer": {**TAKING, "records": [ID, OTHER]},
                      "takingAnswers": [{**TAKING, "records": [ID]}]},
                     {**SHOWN, "date": "2025-07-04", "dateBasis": "use-time"},
                     {**SHOWN, "kind": "allergy", "ref": "allergy@e:25a4876c740b", "name": "Peanut", "severity": "mild",
                      "severityNotRanked": True, "members": [ALLERGY_MEMBER]},
                     {**SHOWN, "kind": "observation", "ref": "observation@e:25a4876c740b", "name": "Blood pressure",
                      "members": [OBSERVATION_MEMBER, PANEL_MEMBER]},
                     {**SHOWN, "kind": "observation", "ref": "observation@e:25a4876c740b", "name": "x", "members": [RESULT_MEMBER, *VALUE_MEMBERS]},
                     {**SHOWN, "kind": "report", "ref": "report@e:25a4876c740b", "name": "x", "members": [REPORT_MEMBER]},
                     {**SHOWN, "kind": "specimen", "ref": "specimen@e:25a4876c740b", "name": "Serum", "members": [SPECIMEN_MEMBER]},
                     {**SHOWN, "kind": "dispense", "ref": "dispense@e:25a4876c740b", "members": [DISPENSE_MEMBER]},
                     {**SHOWN, "members": [MEDICATION_MEMBER]},
                     {**SHOWN, "kind": "dispense", "ref": "dispense@e:25a4876c740b", "members": [SUBSTITUTED_MEMBER]},
                     {**SHOWN, "kind": "note", "ref": "note@e:25a4876c740b", "members": [NOTE_MEMBER], "from": HEADER_FROM},
                     {**SHOWN, "kind": "family-history", "ref": "family-history@e:25a4876c740b", "name": "Maternal aunt",
                      "members": [FAMILY_MEMBER, FAMILY_UNKNOWN]},
                     {**SHOWN, "kind": "encounter", "ref": "encounter@e:25a4876c740b", "name": "Office visit", "members": [VISIT_MEMBER]},
                     {**SHOWN, "kind": "practitioner", "ref": "practitioner@e:25a4876c740b", "members": [PRACTITIONER_MEMBER]},
                     {**SHOWN, "members": [PROCEDURE_WHO, REQUEST_WHO, DISPENSE_WHO, RESULT_WHO, REPORT_WHO, NOTE_WHO]}],
    "record request": [{"record": "medication@r:25a4876c740b", "history": True},
                       {"record": "patient-profile:25a4876c740b", "include": ["identifiers"]},
                       {"record": "medication@r:25a4876c740b", "include": ["adapterGaps"]}],
    "record answer": [None, RECORD, {**RECORD, "adapterGaps": GAPS},
                      {**RECORD, "ref": "medication@r:25a4876c740b", "entryRef": "medication@e:25a4876c740b", "entry": ID,
                       "current": None, "revisions": [REVISION, {**REVISION, "version": None}]},
                      {**RECORD, "current": {**RECORD["current"], "revisionRef": "revision:25a4876c740b"},
                       "revisions": [{**REVISION, "ref": "revision:25a4876c740b"}]},
                      {**RECORD, "ref": "patient-profile:25a4876c740b", "kind": "patient-profile"},
                      {**RECORD, "ref": "patient-profile:25a4876c740b", "kind": "patient-profile", "profile": PROFILE},
                      {**RECORD, "ref": "patient-profile:25a4876c740b", "kind": "patient-profile", "profile": {
                          "identifiersHeld": 1, "identifiers": [{"system": "urn:oid:2.16.840.1.113883.19.5", "value": "998991"}]}},
                      {**RECORD, "ref": "patient-profile:25a4876c740b", "kind": "patient-profile", "profile": {
                          "generalPractitioners": [WHO],
                          "managingOrganization": {"record": OTHER, "ref": "organization:7d1b8e35f9c4"}}},
                      {**RECORD, "ref": "organization:7d1b8e35f9c4", "kind": "organization", "organization": ORGANIZATION},
                      {**RECORD, "ref": "practitioner@r:25a4876c740b", "kind": "practitioner"},
                      {**RECORD, "ref": "person:7c2d9e415a8b", "kind": "related-person"}],
    "candidates request": [{"entry": "medication@e:25a4876c740b"}, {"entry": ID}, {"entry": [ID, "medication@e:25a4876c740b"]}],
    "candidates answer": [[], [CANDIDATE, {**CANDIDATE, "reason": "prior-prescription"},
                               {**CANDIDATE, "reason": "same-product-code", "ingredientName": "hydroxyzine"}]],
    "counts request": [{}, {"kind": "medication"}, {"status": "active", "q": "met"}, {"status": ["active", None]},
                       {"notStatus": ["completed", None]}, {"entered": True},
                       {"kind": "medication", "answered": True, "notSupplement": False},
                       {"kind": "note", "hasText": True}, {"kind": "allergy", "noneKnown": True},
                       {"kind": "report", "class": ["ecg", "imaging", "other"]},
                       {"kind": "lab-result", "class": "questionnaire"},
                       {"kind": "condition", "conditionStatus": ["current", "past"]},
                       {"kind": "condition", "conditionStatus": ["past", "unstated"]},
                       {"by": ["class"]}, {"kind": "allergy", "status": ["active", None], "by": ["noneKnown"]},
                       {"kind": "condition", "entered": False, "by": ["conditionStatus", "entered"]}],
    "counts answer": [[], [{"kind": "medication", "records": 3, "current": 2, "entries": 0}],
                      [{"kind": "allergy", "records": 2, "current": 2, "entries": 1, "noneKnown": True},
                       {"kind": "condition", "records": 4, "current": 4, "entries": 3, "conditionStatus": "past", "entered": False},
                       {"kind": "report", "records": 1, "current": 1, "entries": 1, "class": "ecg"}]],
    "review request": [{}],
    "review answer": [[{"kind": "profile-unanswered", "about": ID, "names": [{"iri": OTHER, "is": "profile"}], "records": 2},
                       {"kind": "no-longer-joined", "about": ID, "aboutRef": "judgment:a09473d7c660", "release": OTHER,
                        "names": [{"iri": ID, "ref": "medication@r:25a4876c740b", "is": "record"}]},
                       {"kind": "reference-clash", "about": "medication@r:25a4876c740b", "names": []},
                       {"kind": "profile-unanswered", "about": ID, "aboutRef": PROFILE_REF, "records": 2, "answers": ANSWERS,
                        "names": [{"iri": ID, "ref": PROFILE_REF, "is": "profile"}]},
                       {"kind": "profile-unanswered", "about": ID, "aboutRef": "person:9a53f8337314", "records": 1,
                        "names": [{"iri": ID, "ref": "person:9a53f8337314", "is": "profile"}]}]],
    "leftOut request": [{}],
    "leftOut answer": [[{"record": ID, "reason": "https://ns.cascadeprotocol.org/cascade#Erroneous"},
                        {"record": ID, "ref": "medication@r:25a4876c740b", "reason": OTHER, "because": ID,
                         "becauseRef": "judgment:a09473d7c660"}]],
    "imports request": [{}, {"since": "2025-01-01", "order": "asc", "limit": 5, "cursor": CURSOR}],
    "imports answer": [{"items": [IMPORT_ROW, {**IMPORT_ROW, "kind": "entry", "adapter": None, "importedFor": None}],
                      "next": CURSOR}],
    "activity request": [{}, {"limit": 500, "cursor": CURSOR}],
    "activity answer": [{"items": [{"id": ID, "kind": "judgment", "started": "2025-03-04T10:00:00Z", "label": None,
                                    "adapter": None, "proposedByModel": False, "proposedBy": None,
                                    "saidBy": [AGENT, {"id": ID, "name": None}, {"id": "_:11.9e5066bb6ff5", "name": "A hospital"}],
                                    "writtenDownBy": [], "records": 1, "cause": None},
                                   {"id": ID, "kind": "entry", "started": "2025-03-04T10:00:00Z", "label": None,
                                    "adapter": None, "proposedByModel": True,
                                    "proposedBy": {"id": OTHER, "label": "Drafter", "version": None},
                                    "saidBy": [], "writtenDownBy": [], "records": 0, "cause": None}]}],
    "audit request": [{}, {"limit": 1, "cursor": CURSOR, "callId": ID}],
    "audit answer": [{"items": [{"id": ID, "recorded": "2025-03-04T10:00:00Z", "action": "enter", "outcome": "refused",
                                 "refusedBecause": "no", "requestedBy": None, "app": "https://app.example/", "observer": "x",
                                 "entities": [], "callId": None, "requestBodyDigest": DOCUMENT},
                                {"id": ID, "recorded": "", "action": "judge", "outcome": "succeeded", "refusedBecause": None,
                                 "requestedBy": AGENT, "app": "", "observer": "", "entities": [ID], "callId": OTHER,
                                 "requestBodyDigest": ""}],
                     "next": CURSOR}],
    "people request": [{}],
    "people answer": [[], [ID, OTHER]],
    "subjects request": [{}],
    "subjects answer": [[], [{"id": ID, "ref": "person:7c2d9e415a8b", "name": None,
                              "profiles": [{"id": OTHER, "counted": True, "judgments": [JUDGMENT],
                                            "name": "Gus Lindqvist", "birthDate": "1971-03"},
                                           {"id": OTHER, "counted": True, "judgments": [], "name": None, "birthDate": None,
                                            "names": [{"name": "Amy Shaw", "use": "old", "end": "2020-07-22"}, {"name": "Amy Baxter"}]},
                                           {"id": OTHER, "counted": True, "judgments": [], "name": None, "birthDate": None},
                                           {"id": OTHER, "ref": "patient-profile:25a4876c740b", "counted": True, "judgments": []},
                                           {"id": ID, "ref": "person:9a53f8337314", "counted": False, "judgments": []}]}]],
    "importRead request": [{"import": ID}],
    "importRead answer": [None, {**IMPORT_ROW, "records": [], "notCarried": [], "adapterGaps": [], "findings": []},
                          {**IMPORT_ROW, "findings": [ID],
                           "records": [{"record": ID, "ref": "medication@r:25a4876c740b", "kind": "medication",
                                        "revision": OTHER, "revisionRef": "revision:9a53f8337314", "arrived": "changed"},
                                       {"record": OTHER, "ref": "patient-profile:25a4876c740b", "kind": "patient-profile",
                                        "revision": ID, "revisionRef": "revision:3a850ad07e16", "arrived": "added"},
                                       {"record": ID, "ref": "person:7c2d9e415a8b", "kind": "related-person",
                                        "revision": OTHER, "revisionRef": "revision:9a53f8337314", "arrived": "added"}],
                           "notCarried": [{"document": DOCUMENT, "place": "Patient.x", "count": 3, "first": None}], "adapterGaps": GAPS}],
    "messages request": [{"conversation": ID}],
    "messages answer": [[], [MESSAGE, {**MESSAGE, "saidByName": None, "role": None, "byAIModel": True, "version": "2026-11",
                                       "kind": "https://ns.cascadeprotocol.org/cascade#QuestionAboutTheRecords",
                                       "cited": [ID, OTHER]}]],
    "conversations request": [{}],
    "conversations answer": [[], [{"conversation": ID, "messages": 2, "firstAt": "2026-03-22T18:52:00Z",
                                   "lastAt": "2026-03-22T18:53:00Z", "tookPart": [ID, OTHER]}]],
    "madeFromMessages request": [{}, {"thing": ID}, {"thing": "medication@r:25a4876c740b"}, {"message": OTHER}],
    "madeFromMessages answer": [[], [MADE_FROM, {**MADE_FROM, "kind": "judgment"}, {**MADE_FROM, "kind": "note"}]],
    "aiInvolvement request": [{}, {"thing": ID}, {"thing": "judgment:a09473d7c660"}],
    "aiInvolvement answer": [[], [INVOLVEMENT, {**INVOLVEMENT, "kind": "record",
                                                "involvement": "https://ns.cascadeprotocol.org/cascade#AIAssisted"}]],
    "refOf request": [{"iri": "urn:x:none"}],
    "refOf answer": [None, "medication@r:25a4876c740b", "doc:2bde9d43b34c"],
    "refResolve request": [{"refs": "x"}, {"refs": []}, {"refs": ["a", "b"]}],
    "refResolve answer": [None, REFERRED, [None, {k: v for k, v in REFERRED.items() if k != "record"}], [],
                          [{"iri": ID, "kind": "patient-profile", "is": "profile"},
                           {"iri": OTHER, "kind": "revision", "is": "revision"}]],
    "refFind request": [{"text": ""}],
    "refFind answer": [[], [{"reference": "medication@r:25a4876c740b", "start": 3, "end": 30}]],
    "refCheck request": [{"refs": []}, {"refs": ["x"]}],
    "refCheck answer": [{"invalid": []}, {"invalid": ["x"]}],
    "look request": [{"files": {"summary.xml": "PENsaW5pY2FsRG9jdW1lbnQvPg=="}},
                     {"files": {"summary.xml": "PENsaW5pY2FsRG9jdW1lbnQvPg=="}, "patients": True}],
    "look answer": [[], [LOOKED, {**LOOKED, "sections": {"Allergies": 1}, "patients": []},
                         {**LOOKED, "patients": [{"name": "Gus Lindqvist", "birthDate": "1971-03-18", "matches": "same"},
                                                 {"names": [{"name": "Amy Baxter", "use": "official"},
                                                            {"name": "Amy Shaw", "use": "official"}], "matches": "unknown"},
                                                 {"matches": "unknown"}]}]],
}
VALID["entries answer"].append({"items": [{"ref": "medication@e:25a4876c740b", "name": "Metformin",
                                           "from": {**FROM, "writers": WRITERS}}]})
# What a source gave in place of a date, and a vaccination's reaction: an age's unit is its code and its words, a range's
# bounds have no comparator, and a procedure has no stated period (its period is `procedureDate` and `procedureEndDate`).
AGE = {"value": "40", "unit": "a", "unitText": "years"}
STATED = {"age": {**AGE, "comparator": ">"}, "ageRange": {"low": AGE, "high": AGE}, "text": "as a child"}
REACTION_AFTER = {"node": f"{OTHER}#vaccination-reaction-Xt3kQ9wLmP2vRb7_",
                  "manifestationCodesInOtherSystem": [{"system": "http://example.org/reactions", "code": "FEVER"}]}
VALID["entry answer"].append({**SHOWN, "members": [{
    **MEMBER, "statedOnset": {**STATED, "period": {"start": "2019"}}, "statedPerformed": STATED,
    "vaccinationReactions": [REACTION_AFTER]}]})
SAMPLES = [pytest.param(*key.split(" "), value, id=f"{key}[{at}]") for key, values in VALID.items()
           for at, value in enumerate(values)]
BROKEN = {
    "an entry whose performed time is stated as a period": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "statedPerformed": {"period": {"start": "2019"}}}]}),
    "an entry whose age range bound has a comparator": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "statedOnset": {"ageRange": {"low": {"value": "40", "comparator": ">"}}}}]}),
    "an entry whose vaccination reaction has a code with no system": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "vaccinationReactions": [{**REACTION_AFTER, "manifestationCodesInOtherSystem": ["FEVER"]}]}]}),
    "an entry whose performer is a name alone": ("entry", "answer", {**SHOWN, "members": [{**MEMBER, "performers": ["Rosa Lind"]}]}),
    "an entry whose performer has no node": ("entry", "answer", {**SHOWN, "members": [{**MEMBER, "performers": [{"name": "Rosa Lind"}]}]}),
    "an entry whose participant gives a phone": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "authors": [{**WHO, "phone": "(555) 555-0148"}]}]}),
    "an entry whose visit is words": ("entry", "answer", {**SHOWN, "members": [{**MEMBER, "encounters": ["Office visit"]}]}),
    "an entry whose visit's class is a string": ("entry", "answer", {**SHOWN, "members": [{**VISIT_MEMBER, "encounterClass": "AMB"}]}),
    "an entry of an organization with a marker": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "encounterDiagnoses": [{"record": ID, "ref": "organization@r:7d1b8e35f9c4"}]}]}),
    "a visit not sent that no record names": ("entries", "answer", {"items": [], "visitsNotSent": [{"record": OTHER, "records": []}]}),
    "an entries request of a kind that has no entries": ("entries", "request", {"kind": "organization"}),
    "an entries request of no page": ("entries", "request", {"limit": 0}),
    "an entries request sorted by a word that is none": ("entries", "request", {"sort": "size"}),
    "an entries request that asks for a field named in no short word": ("entries", "request", {"fields": ["Value"]}),
    "an entries request of a key it does not take": ("entries", "request", {"pod": "x"}),
    "an entries request of a list with a kind that is none": ("entries", "request", {"kind": ["report", "organization"]}),
    "an entries request of an empty list of kinds": ("entries", "request", {"kind": []}),
    "an entries request of a kind named twice": ("entries", "request", {"kind": ["report", "report"]}),
    "an entries request sorted by a list with a word that is none": ("entries", "request", {"sort": ["unanswered", "size"]}),
    "an entries request sorted by an empty list": ("entries", "request", {"sort": []}),
    "an entries request sorted by records twice": ("entries", "request", {"sort": ["records", "records"]}),
    "an entries request of a test and no kind": ("entries", "request", {"test": "4548-4"}),
    "an entries request of a test for a kind that is not a lab result": ("entries", "request", {"kind": "medication", "test": "x"}),
    "an entries request of a test for a list of kinds": ("entries", "request", {"kind": ["lab-result", "report"], "test": "x"}),
    "an entries request of a test that is no text": ("entries", "request", {"kind": "lab-result", "test": 4548}),
    "an entries request of an include that is none": ("entries", "request", {"include": ["lead", "reports"]}),
    "an entries request of an include named twice": ("entries", "request", {"include": ["lead", "lead"]}),
    "an entries request of an include that is one word": ("entries", "request", {"include": "lead"}),
    "an entries request of an include with fields for a join that takes none": (
        "entries", "request", {"include": [{"name": "history", "fields": ["x"]}]}),
    "an entries request of a from include with a field from has not": (
        "entries", "request", {"include": [{"name": "from", "fields": ["writer"]}]}),
    "an entries request of a from include with a field twice": (
        "entries", "request", {"include": [{"name": "from", "fields": ["arrived", "arrived"]}]}),
    "an entries request of an include object with a key it does not take": (
        "entries", "request", {"include": [{"name": "lead", "limit": 1}]}),
    "an entries request of an include object with no name": ("entries", "request", {"include": [{"fields": ["x"]}]}),
    "an entries request of a note class a note has not": ("entries", "request", {"kind": "note", "class": "pathology"}),
    "an entries request of a report class a lab result has not": (
        "entries", "request", {"kind": "lab-result", "class": "pathology"}),
    "an entries request of a class for a list of two kinds": (
        "entries", "request", {"kind": ["report", "note"], "class": "other"}),
    "an entry request of an include that is none": ("entry", "request", {"entry": ID, "include": ["reports"]}),
    "an entry request of an include named twice": ("entry", "request", {"entry": ID, "include": ["members", "members"]}),
    "a member that is a laboratory's by a table it does not name": (
        "entry", "answer", {**SHOWN, "members": [{**MEMBER, "laboratory": {"answer": "by-table"}}]}),
    "a member that is a laboratory's as its source stated, beside a table": (
        "entry", "answer", {**SHOWN, "members": [{**MEMBER, "laboratory": {"answer": "stated", "table": DOCUMENT}}]}),
    "a member of an unknown class, beside a table": (
        "entry", "answer", {**SHOWN, "members": [{**MEMBER, "laboratory": {"answer": "unknown", "table": DOCUMENT}}]}),
    "a member whose laboratory answer is no word of the four": (
        "entry", "answer", {**SHOWN, "members": [{**MEMBER, "laboratory": {"answer": "yes"}}]}),
    "a member whose sampled data has no trace and does not say so": (
        "entry", "answer", {**SHOWN, "members": [{**MEMBER, "sampledData": {k: v for k, v in SAMPLED.items() if k != "values"}}]}),
    "a member whose sampled data has a trace and says it was not sent": (
        "entry", "answer", {**SHOWN, "members": [{**MEMBER, "sampledData": {**SAMPLED, "traceNotSent": True}}]}),
    "a member whose period has neither end": ("entry", "answer", {**SHOWN, "members": [{**MEMBER, "valuePeriod": {}}]}),
    "a member whose media says nothing": (
        "entry", "answer", {**SHOWN, "members": [{**MEMBER, "media": [{"node": f"{OTHER}#media-Xt3kQ9wLmP2vRb7_"}]}]}),
    "an entries report row of a class that is a note's": ("entries", "answer", {"items": [{
        "ref": "report@e:25a4876c740b", "name": "x", "class": "questionnaire"}]}),
    "an entries note row of a class that is a report's": ("entries", "answer", {"items": [{
        "ref": "note@e:25a4876c740b", "name": "x", "class": "pathology"}]}),
    "an entries lab result row of a class that is none": ("entries", "answer", {"items": [{
        "ref": "lab-result@e:25a4876c740b", "name": "x", "class": "imaging"}]}),
    "an entries report row of a class that is a lab result's": ("entries", "answer", {"items": [{
        "ref": "report@e:25a4876c740b", "name": "x", "class": "pathology-section"}]}),
    "an entries lab result row of a test that is no text": ("entries", "answer", {"items": [{
        "ref": "lab-result@e:25a4876c740b", "name": "x", "test": 7}]}),
    "an entries medication row of ingredients that are one in a list": ("entries", "answer", {"items": [{
        "ref": "medication@e:25a4876c740b", "name": "x", "ingredientName": ["hydroxyzine"]}]}),
    "an entries medication row whose ingredient is null": ("entries", "answer", {"items": [{
        "ref": "medication@e:25a4876c740b", "name": "x", "ingredientName": None}]}),
    "an entries row whose taking answer names a record that is a short reference": ("entries", "answer", {"items": [{
        "name": "x", "takingAnswer": {**TAKING, "records": ["medication@r:25a4876c740b"]}}]}),
    "an entries row whose taking answer names its records in one name": ("entries", "answer", {"items": [{
        "name": "x", "takingAnswer": {**TAKING, "records": ID}}]}),
    "an entries row whose taking answer names no records": ("entries", "answer", {"items": [{
        "name": "x", "takingAnswer": {**TAKING, "records": []}}]}),
    "an entries row whose lead has no statements": ("entries", "answer", {"items": [{"name": "x", "lead": {"record": ID}}]}),
    "an entries row whose lead statement has no literal": ("entries", "answer", {"items": [{
        "name": "x", "lead": {"record": ID, "statements": [{"predicate": "p", "value": "v"}]}}]}),
    "an entries row whose history names no lead": ("entries", "answer", {"items": [{"name": "x", "history": {"status": "active"}}]}),
    "an entries row whose history names its entry": ("entries", "answer", {"items": [{
        "name": "x", "history": {**HISTORY, "entry": ID}}]}),
    "an entry whose from has no writers": ("entry", "answer", {
        **SHOWN, "from": {k: v for k, v in FROM.items() if k != "writers"}}),
    "an entries row whose from has a key from has not": ("entries", "answer", {"items": [{
        "name": "x", "from": {"arrived": "2025-03-04T10:00:00Z", "writer": "x"}}]}),
    "an entries row whose from has a writer of a kind that is none": ("entries", "answer", {"items": [{
        "name": "x", "from": {**FROM, "writers": [{**AGENT, "kind": "device"}]}}]}),
    "an entries row whose from session is of a kind that is none": ("entries", "answer", {"items": [{
        "name": "x", "from": {**FROM, "sessions": [{"id": ID, "kind": "sync", "label": None}]}}]}),
    "an entries row whose included member has a fact with no value": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "fields": [{"field": "https://ns.cascadeprotocol.org/cascade#onsetDate"}]}]}]}),
    "an entries row whose included member has a fact naming its record": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "fields": [{**FACT, "part": "dosage"}]}]}]}),
    "an entry whose fact names its node by a short reference": ("entry", "answer", {
        **SHOWN, "fields": [{**FACT, "part": "dosage", "node": "medication@v:25a4876c740b"}]}),
    "an entry whose fact names its node by something that is no name": ("entry", "answer", {
        **SHOWN, "fields": [{**FACT, "part": "dosage", "node": "a dosage\"><"}]}),
    "an entries row whose included member has a fact whose node is a number": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "fields": [{"field": "https://ns.cascadeprotocol.org/cascade#dose", "value": "5",
                                                          "node": 7}]}]}]}),
    "an entries row whose severity is a word outside the three": ("entries", "answer", {"items": [{
        "name": "x", "severity": "bad"}]}),
    "an entries row whose severity is not ranked, as false": ("entries", "answer", {"items": [{
        "name": "x", "severityNotRanked": False}]}),
    "an entries row whose directions do not differ, as false": ("entries", "answer", {"items": [{
        "name": "x", "directionsDiffer": False}]}),
    "an entry whose records disagree on nothing, as an empty list": ("entry", "answer", {**SHOWN, "disagreements": []}),
    "an entry whose directions do not differ, as false": ("entry", "answer", {**SHOWN, "directionsDiffer": False}),
    "an entry whose severity is a word outside the three": ("entry", "answer", {**SHOWN, "severity": "bad"}),
    "an entry with no severity flag": ("entry", "answer", {k: v for k, v in SHOWN.items() if k != "severityNotRanked"}),
    "an entries row whose member holds a reaction with no node": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "reactions": [{"severity": "mild"}]}]}]}),
    "an entries row whose member holds a reaction of a severity outside the three": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "reactions": [{**REACTIONS[0], "severity": "bad"}]}]}]}),
    "an entries row whose member holds a reaction with a key it has not": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "reactions": [{**REACTIONS[0], "reaction": "x"}]}]}]}),
    "an entries row whose member holds a component with no node": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "components": [{"value": "120"}]}]}]}),
    "an entries row whose member holds a component with a key it has not": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "components": [{**COMPONENTS[1], "component": "x"}]}]}]}),
    "an entries row whose member holds an empty list of components": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "components": []}]}]}),
    "an entry whose member holds a component's range with no node": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "components": [{**COMPONENTS[1], "ranges": [{"high": "130"}]}]}]}),
    "an entry whose member holds a panel member with no record": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "members": [{"ref": "observation@r:25a4876c740b"}]}]}),
    "an entry whose member holds a panel member named by a version reference": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "members": [{"record": ID, "ref": "observation@v:25a4876c740b"}]}]}),
    "an entries row whose member holds an empty list of reactions": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "reactions": []}]}]}),
    "an entries row whose member holds a dosage with a key it has not": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "dosages": [{"dosageInstructionText": "1 tablet daily"}]}]}]}),
    "an entries row whose member holds a dosage of an empty list of codes": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "dosages": [{"siteCodes": []}]}]}]}),
    "an entries row whose member holds a dosage with a code in another system and no system": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "dosages": [{"methodCodesInOtherSystem": [{"code": "IVP"}]}]}]}]}),
    "an entry whose member holds a dosage as needed of a word": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "dosages": [{"asNeeded": "no"}]}]}),
    "an entry whose member holds an exposure that says it is not ongoing": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "exposure": {"start": "2026-03-01", "startBasis": "use-start", "ongoing": False}}]}),
    "an entries row whose date basis is no basis": ("entries", "answer", {"items": [
        {"name": "x", "date": "2025-07-04", "dateBasis": "written"}]}),
    "an entries row whose date basis has no date": ("entries", "answer", {"items": [{"name": "x", "dateBasis": "use-time"}]}),
    "an entry whose member holds an issue time that is a number": ("entry", "answer", {**SHOWN, "members": [{**MEMBER, "issued": 1}]}),
    "an entry whose member holds an exposure start with no basis": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "exposure": {"start": "2026-03-01"}}]}),
    "an entry whose member holds an exposure end with no basis": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "exposure": {"start": "2026-03-01", "startBasis": "use-start", "end": "2026-09-30"}}]}),
    "an entry whose member holds an exposure basis of an end it has not": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "exposure": {"start": "2026-03-01", "startBasis": "use-start", "endBasis": "use-end"}}]}),
    "an entries row whose member holds a status reason with a key it has not": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "statusReason": {"texts": ["x"], "stoppedOn": "2025-09"}}]}]}),
    "an entries row whose member holds a status reason of an empty list of texts": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "statusReason": {"texts": []}}]}]}),
    "an entries row whose member holds a status reason with a code in another system and no system": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**MEMBER, "statusReason": {"codesInOtherSystem": [{"code": "CHG-1"}]}}]}]}),
    "an entry whose member holds a status reason that is a word": ("entry", "answer", {**SHOWN, "members": [{
        **MEMBER, "statusReason": "Changed to sertraline"}]}),
    "an entries row whose member holds a dispense type of two texts": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**DISPENSE_MEMBER, "dispenseType": {"text": ["Partial fill", "Trial fill"]}}]}]}),
    "an entries row whose member holds a dispense type with a key it has not": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**DISPENSE_MEMBER, "dispenseType": {"texts": ["Partial fill"]}}]}]}),
    "an entry whose member holds a performer that is a short reference": ("entry", "answer", {**SHOWN, "members": [{
        **DISPENSE_MEMBER, "performer": "organization@r:25a4876c740b"}]}),
    "an entries row whose member holds a performer that is a list": ("entries", "answer", {"items": [{
        "name": "x", "members": [{**DISPENSE_MEMBER, "performer": [OTHER]}]}]}),
    "an entries row whose included member has no lead": ("entries", "answer", {"items": [{
        "name": "x", "members": [{k: v for k, v in MEMBER.items() if k != "lead"}]}]}),
    "an entries row whose judgments of a record are no list": ("entries", "answer", {"items": [{
        "name": "x", "judgments": [{"record": ID, "judgments": JUDGMENT}]}]}),
    "an entries row whose judgments of no record": ("entries", "answer", {"items": [{
        "name": "x", "judgments": [{"judgments": []}]}]}),
    "an entries row whose judgment does not say who made it": ("entries", "answer", {"items": [{
        "name": "x", "judgments": [{"record": ID, "judgments": [{k: v for k, v in JUDGMENT.items() if k != "by"}]}]}]}),
    "an entry whose history names no lead": ("entry", "answer", {**SHOWN, "history": {}}),
    "an entry whose ingredients are null": ("entry", "answer", {**SHOWN, "ingredientName": None}),
    "an entry whose taking answers name a record that is no name": ("entry", "answer", {
        **SHOWN, "takingAnswers": [{**TAKING, "records": [""]}]}),
    "a candidates request that names nothing": ("candidates", "request", {"entry": []}),
    "a candidates request of no entry": ("candidates", "request", {}),
    "a candidates request of a key it does not take": ("candidates", "request", {"entry": ID, "limit": 5}),
    "a candidate with no reason": ("candidates", "answer", [{k: v for k, v in CANDIDATE.items() if k != "reason"}]),
    "a candidate of a reason that is none": ("candidates", "answer", [{**CANDIDATE, "reason": "similar-name"}]),
    "a candidate that is not for an entry": ("candidates", "answer", [{k: v for k, v in CANDIDATE.items() if k != "for"}]),
    "a candidate with no name": ("candidates", "answer", [{k: v for k, v in CANDIDATE.items() if k != "name"}]),
    "a candidates answer that is a page": ("candidates", "answer", {"items": [CANDIDATE]}),
    "an entries row with no name": ("entries", "answer", {"items": [{"ref": "medication@e:25a4876c740b"}]}),
    "an entries row named by a record's reference": ("entries", "answer", {"items": [{"ref": "medication@r:25a4876c740b",
                                                                                    "name": "x"}]}),
    "an entries row of a count that is text": ("entries", "answer", {"items": [{"name": "x", "sources": "2"}]}),
    "an entries row whose taking answer is a word that is none": ("entries", "answer", {"items": [{
        "name": "x", "takingAnswer": {**TAKING, "answer": "agreed"}}]}),
    "an entries row with an empty list of codes": ("entries", "answer", {"items": [{"name": "x", "codes": []}]}),
    "an entries answer with no items": ("entries", "answer", {}),
    "an entry request that names nothing": ("entry", "request", {"entry": ""}),
    "an entry answer of the short fields a row leaves out": ("entry", "answer", {"id": ID, "name": "x"}),
    "an entry whose taking answer says nobody said it": ("entry", "answer", {
        **SHOWN, "takingAnswer": {k: v for k, v in TAKING.items() if k != "saidBy"}}),
    "an entry whose dispensed substitution says what a prescriber allows": ("entry", "answer", {**SHOWN, "members": [{
        **SUBSTITUTED_MEMBER, "dispensedSubstitution": {**SUBSTITUTED_MEMBER["dispensedSubstitution"], "allowed": True}}]}),
    "an entry whose requested substitution says one was made": ("entry", "answer", {**SHOWN, "members": [{
        **MEDICATION_MEMBER, "requestedSubstitution": {**MEDICATION_MEMBER["requestedSubstitution"], "wasSubstituted": True}}]}),
    "an entry whose strength is a number": ("entry", "answer", {**SHOWN, "members": [{
        **MEDICATION_MEMBER, "packageAmount": {"numerator": 250}}]}),
    "an entry whose relative's condition is dated as the person's is": ("entry", "answer", {**SHOWN, "members": [{
        **FAMILY_MEMBER, "conditions": [{**FAMILY_MEMBER["conditions"][0], "onsetDate": "2001"}]}]}),
    "an entry whose relative's age is a word": ("entry", "answer", {**SHOWN, "members": [{**FAMILY_MEMBER, "relativeAge": "old"}]}),
    "an entry member with no lead": ("entry", "answer", {**SHOWN, "members": [{k: v for k, v in MEMBER.items() if k != "lead"}]}),
    "a revision observed on a basis outside the scheme": ("record", "answer", {**RECORD, "revisions": [{**REVISION, "observedAsOfBasis": "use-start"}]}),
    "a record request of a history that is no boolean": ("record", "request", {"record": ID, "history": "yes"}),
    "a record request of an include that is none": ("record", "request", {"record": ID, "include": ["name"]}),
    "a record of a patient whose identifiers are plain strings": ("record", "answer", {**RECORD, "profile": {"identifiers": ["998991"]}}),
    "a record of a patient whose address has no node": ("record", "answer", {**RECORD, "profile": {"addresses": [{"text": "x"}]}}),
    "a record of a patient whose race is a code with no system": ("record", "answer", {**RECORD, "profile": {
        "race": [{**PROFILE["race"][0], "codes": ["2106-3"]}]}}),
    "a record of an organization whose parent is a node": ("record", "answer", {**RECORD, "organization": {"partOf": {"name": "x"}}}),
    "a subject's profile whose listed name is a string": ("subjects", "answer", [{"id": ID, "name": None, "profiles": [
        {"id": OTHER, "counted": True, "judgments": [], "name": None, "names": ["Amy Baxter"]}]}]),
    "a look patient's listed name of a use that is none": ("look", "answer", [{**LOOKED, "patients": [
        {"names": [{"name": "Amy Baxter", "use": "L"}], "matches": "unknown"}]}]),
    "a record with a current version that has no revision": ("record", "answer", {**RECORD, "current": {"version": ID}}),
    "a record whose reference is a version's": ("record", "answer", {**RECORD, "ref": "medication@v:25a4876c740b"}),
    "a record's current revision named by a version's reference": (
        "record", "answer", {**RECORD, "current": {**RECORD["current"], "revisionRef": "medication@v:25a4876c740b"}}),
    "an import's record named by a revision's reference": (
        "importRead", "answer", {**IMPORT_ROW, "findings": [], "notCarried": [], "adapterGaps": [], "records": [
            {"record": ID, "ref": "revision:25a4876c740b", "kind": "medication", "revision": OTHER, "arrived": "added"}]}),
    "a subject's profile named by a record's reference": (
        "subjects", "answer", [{"id": ID, "name": None, "profiles": [
            {"id": OTHER, "ref": "medication@r:25a4876c740b", "counted": True, "judgments": []}]}]),
    "an import's record whose revision is named by a profile's reference": (
        "importRead", "answer", {**IMPORT_ROW, "findings": [], "notCarried": [], "adapterGaps": [], "records": [
            {"record": ID, "kind": "medication", "revision": OTHER, "revisionRef": "patient-profile:25a4876c740b",
             "arrived": "added"}]}),
    "a counts request of a list of kinds": ("counts", "request", {"kind": ["note", "report"]}),
    "a counts request of a kind that has no entries": ("counts", "request", {"kind": "organization"}),
    "a counts request of a key it does not take": ("counts", "request", {"limit": 5}),
    "a counts request by a word it does not split by": ("counts", "request", {"by": ["status"]}),
    "a counts request by an empty list": ("counts", "request", {"by": []}),
    "a counts request by a word twice": ("counts", "request", {"by": ["class", "class"]}),
    "a counts request by one word, not a list": ("counts", "request", {"by": "class"}),
    "a counts request of an empty list of statuses": ("counts", "request", {"status": []}),
    "a counts request of a status that is a number": ("counts", "request", {"status": [3]}),
    "a counts request of the status all in a list": ("counts", "request", {"status": ["all", "active"]}),
    "a counts request of a notStatus that is all": ("counts", "request", {"notStatus": "all"}),
    "a counts request of a notStatus list with all": ("counts", "request", {"notStatus": ["all"]}),
    "a counts request of an empty notStatus": ("counts", "request", {"notStatus": []}),
    "a counts request of an entered that is no boolean": ("counts", "request", {"entered": "yes"}),
    "a counts request of an answered and no kind": ("counts", "request", {"answered": True}),
    "a counts request of an answered for a kind that has no answers": ("counts", "request", {"kind": "allergy", "answered": True}),
    "a counts request of hasText and no kind": ("counts", "request", {"hasText": True}),
    "a counts request of hasText for a kind that carries no text": ("counts", "request", {"kind": "medication", "hasText": True}),
    "a counts request of noneKnown for a kind that is not allergy": ("counts", "request", {"kind": "note", "noneKnown": True}),
    "a counts request of notSupplement for a kind that is not medication": (
        "counts", "request", {"kind": "allergy", "notSupplement": True}),
    "a counts request of a class and no kind": ("counts", "request", {"class": "ecg"}),
    "a counts request of a class for a kind that has none": ("counts", "request", {"kind": "medication", "class": "ecg"}),
    "a counts request of a class a report has not": ("counts", "request", {"kind": "report", "class": "questionnaire"}),
    "a counts request of a class a lab result has not": ("counts", "request", {"kind": "lab-result", "class": ["imaging"]}),
    "a counts request of an empty list of classes": ("counts", "request", {"kind": "report", "class": []}),
    "a counts request of a condition status for a kind that is not condition": (
        "counts", "request", {"kind": "allergy", "conditionStatus": "current"}),
    "an entries request of a condition status and no kind": ("entries", "request", {"conditionStatus": "current"}),
    "an entries request of a condition status that is a status code": (
        "entries", "request", {"kind": "condition", "conditionStatus": "active"}),
    "an entries request of an empty list of condition statuses": (
        "entries", "request", {"kind": "condition", "conditionStatus": []}),
    "an entries request of a condition status for a list of two kinds": (
        "entries", "request", {"kind": ["condition", "allergy"], "conditionStatus": "past"}),
    "an entries lab result row of a flag meaning that is a code": ("entries", "answer", {"items": [{
        "ref": "lab-result@e:25a4876c740b", "name": "x", "flagMeaning": "H"}]}),
    "an entries lab result row of a flagged component with no flag": ("entries", "answer", {"items": [{
        "ref": "lab-result@e:25a4876c740b", "name": "x", "flaggedComponents": [{"name": "Systolic", "value": "210"}]}]}),
    "an entries lab result row of an empty list of flag words": ("entries", "answer", {"items": [{
        "ref": "lab-result@e:25a4876c740b", "name": "x", "flagWords": []}]}),
    "an entries lab result row of a value absent for no reason": ("entries", "answer", {"items": [{
        "ref": "lab-result@e:25a4876c740b", "name": "x", "notKnown": [{"property": RESULT_VALUE, "reasons": []}]}]}),
    "an entries lab result row of a list of one flag meaning": ("entries", "answer", {"items": [{
        "ref": "lab-result@e:25a4876c740b", "name": "x", "flagMeaning": ["high"]}]}),
    "an entries request of a status list that is empty": ("entries", "request", {"status": []}),
    "an entries request of a notStatus that is all": ("entries", "request", {"notStatus": "all"}),
    "an entries request of a hasText for a kind that carries no text": (
        "entries", "request", {"kind": "medication", "hasText": True}),
    "an entries request of an answered and no kind": ("entries", "request", {"answered": False}),
    "an entries request of a class a report has not": ("entries", "request", {"kind": ["report"], "class": "questionnaire"}),
    "a count of a class that is none": ("counts", "answer", [{"kind": "report", "records": 1, "current": 1, "entries": 1,
                                                               "class": "scan"}]),
    "a count of a group that is none": ("counts", "answer", [{"kind": "condition", "records": 1, "current": 1, "entries": 1,
                                                               "conditionStatus": "gone"}]),
    "a count that is negative": ("counts", "answer", [{"kind": "x", "records": -1, "current": 0, "entries": 0}]),
    "a count under the word the query uses": ("counts", "answer", [{"kind": "x", "records": 1, "withCurrent": 0,
                                                                   "entries": 0}]),
    "a review item of a kind it has none of": ("review", "answer", [{"kind": "gone", "about": ID, "names": []}]),
    "a review name of no sort": ("review", "answer", [{"kind": "clock-behind", "about": ID,
                                                       "names": [{"iri": ID, "is": "act"}]}]),
    "a review answer body that carries an id": ("review", "answer", [{**UNANSWERED, "answers": {
        **ANSWERS, "isMe": {**ANSWERS["isMe"], "id": ID}}}]),
    "a review answer for being the person's that says notAbout": ("review", "answer", [{**UNANSWERED, "answers": {
        **ANSWERS, "isMe": ANSWERS["notMe"]}}]),
    "a review answers with no body for not being the person's": ("review", "answer", [{**UNANSWERED, "answers": {
        "isMe": ANSWERS["isMe"]}}]),
    "a review item of another kind carrying answers": ("review", "answer", [{**UNANSWERED, "kind": "profile-held-back"}]),
    "a left out record named by short reference": ("leftOut", "answer", [{"record": "medication@r:25a4876c740b",
                                                                          "reason": ID}]),
    "an import that began no records but said so in text": ("imports", "answer", {"items": [{**IMPORT_ROW, "added": "2"}]}),
    "an import of a kind that is none": ("imports", "answer", {"items": [{**IMPORT_ROW, "kind": "sync"}]}),
    "an import that names whom it is for by no judgment": ("imports", "answer", {"items": [
        {**IMPORT_ROW, "importedFor": {"person": "person:6a7d1b8e4f20"}}]}),
    "an activity of a kind that is none": ("activity", "answer", {"items": [{"id": ID, "kind": "question"}]}),
    "an audit of an action that is none": ("audit", "answer", {"items": [{**VALID["audit answer"][0]["items"][0],
                                                                         "action": "match"}]}),
    "an audit request of a limit above a whole number": ("audit", "request", {"limit": 1.5}),
    "a person that is a short reference": ("people", "answer", ["person:7c2d9e415a8b"]),
    "a subject's profile that is counted in text": ("subjects", "answer", [{"id": ID, "name": None, "profiles": [
        {"id": OTHER, "counted": "yes", "judgments": []}]}]),
    "an import read with no findings": ("importRead", "answer", {**IMPORT_ROW, "records": [], "notCarried": [], "adapterGaps": []}),
    "an import read that does not say what its adapter reported": ("importRead", "answer", {**IMPORT_ROW, "records": [], "notCarried": [], "findings": []}),
    "an import read whose gap names no kind": ("importRead", "answer", {**IMPORT_ROW, "records": [], "notCarried": [], "findings": [],
        "adapterGaps": [{"document": DOCUMENT, "gaps": [{"at": "/entry/1", "value": None, "record": None}]}]}),
    "an import read of a key it does not take": ("importRead", "answer", {**IMPORT_ROW, "records": [], "notCarried": [], "adapterGaps": [],
                                                                         "findings": [], "pod": "x"}),
    "an import read of no import": ("importRead", "request", {}),
    "a messages request of no conversation": ("messages", "request", {}),
    "a message at position zero": ("messages", "answer", [{**MESSAGE, "position": 0}]),
    "a message whose citations are one name, not a list": ("messages", "answer", [{**MESSAGE, "cited": ID}]),
    "a message with a reference of its own the query does not give": ("messages", "answer", [{**MESSAGE, "ref": "msg:25a4876c740b"}]),
    "a message with no words": ("messages", "answer", [{k: v for k, v in MESSAGE.items() if k != "words"}]),
    "a conversation no one took part in": ("conversations", "answer", [{
        "conversation": ID, "messages": 1, "firstAt": "x", "lastAt": "x", "tookPart": []}]),
    "a made-from request that names a thing and a message": ("madeFromMessages", "request", {"thing": ID, "message": OTHER}),
    "a made-from row of a kind that is none": ("madeFromMessages", "answer", [{**MADE_FROM, "kind": "message"}]),
    "an AI involvement in a way that is none": ("aiInvolvement", "answer", [{
        **INVOLVEMENT, "involvement": "https://ns.cascadeprotocol.org/cascade#AIAuthored"}]),
    "an AI involvement of a statement of a kind that is none": ("aiInvolvement", "answer", [{**INVOLVEMENT, "kind": "import"}]),
    "a reference of no kind": ("refOf", "answer", "thing:25a4876c740b"),
    "a resolved thing of no sort": ("refResolve", "answer", {**REFERRED, "is": "act"}),
    "a found reference with no place": ("refFind", "answer", [{"reference": "x"}]),
    "a check of references that is no list": ("refCheck", "request", {"refs": "x"}),
    "a check that says nothing of what is invalid": ("refCheck", "answer", {}),
    "a look of no files": ("look", "request", {"patients": True}),
    "a look asking for patients in text": ("look", "request", {"files": {}, "patients": "yes"}),
    "a looked-at source with no count of its records": ("look", "answer", [
        {k: v for k, v in LOOKED.items() if k != "records"}]),
    "a looked-at patient with no answer to whether it is the subject": ("look", "answer", [
        {**LOOKED, "patients": [{"name": "Gus Lindqvist"}]}]),
    "a looked-at patient that matches by a word that is none": ("look", "answer", [
        {**LOOKED, "patients": [{"matches": "probably"}]}]),
    "a looked-at patient with no name given as null": ("look", "answer", [
        {**LOOKED, "patients": [{"name": None, "matches": "unknown"}]}]),
    "a subject's profile whose date of birth is a number": ("subjects", "answer", [{"id": ID, "name": None, "profiles": [
        {"id": OTHER, "counted": True, "judgments": [], "birthDate": 1971}]}]),
}
# What these do not have: a query of queries/reads/ whose columns could be compared with their rows.
BY_NO_QUERY = {"imports", "people", "refOf", "refResolve", "refFind", "refCheck", "candidates", "look"}


def schema_of(call, part):
    return lookup(uri(call, part))


@cache
def reads_of():
    """The reads whose answer says which queries give its rows: each with the answer's `x-cascade-reads` and its
    `x-cascade-runtime-adds`."""
    found = {}
    for call in READS:
        if f"{call}.schema.json" not in documents():
            continue
        answer, _ = schema_of(call, "answer")
        if "x-cascade-reads" in answer:
            found[call] = (answer["x-cascade-reads"], answer.get("x-cascade-runtime-adds", []))
    return found


def parts(schema, resolver):
    """The schemas `schema` is made of, through its `$ref`, `allOf`, `anyOf` and `oneOf`: those of an alternative too."""
    schema, resolver = followed(schema, resolver)
    found = [(schema, resolver)]
    for key in ("allOf", "anyOf", "oneOf"):
        for part in schema.get(key, []):
            found += parts(part, resolver)
    return found


def is_scalar(schema):
    types = schema.get("type", [])
    return bool(SCALARS & set([types] if isinstance(types, str) else types)) or bool({"enum", "const", "pattern"} & set(schema))


def leaves(schema, resolver, path=""):
    """Each path of keys under `schema` that holds no keys of its own, with its schema, as the paths of
    `x-cascade-reads` say them: a key by its name, each item of a list by `[]`. Where a thing can be a scalar or an object
    or a list, it is a leaf."""
    found = parts(schema, resolver)
    objects = [part for part in found if "properties" in part[0]]
    lists = [part for part in found if "items" in part[0]]
    under = []
    if objects and not lists and not any(is_scalar(part) for part, _ in found):
        under = [(f"{path}.{key}" if path else key, value, inner)
                 for part, inner in objects for key, value in part["properties"].items()]
    elif lists and not objects and not any(is_scalar(part) for part, _ in found):
        under = [(f"{path}[]", part["items"], inner) for part, inner in lists]
    if not under:
        return {path: found}
    found = {}
    for where, value, inner in under:
        for leaf, schemas in leaves(value, inner, where).items():
            found.setdefault(leaf, []).extend(schemas)
    return found


def selected(query):
    return {str(variable) for variable in prepareQuery((ROOT / query).read_text(encoding="utf-8")).algebra.PV}


def mapped(call):
    """What the answer says each column of each of its queries fills: the paths, `None` for a column it leaves out."""
    return {query["query"]: query["columns"] for query in reads_of()[call][0]}


@cache
def leaves_of(call):
    return leaves(*schema_of(call, "answer"))


def relative(path):
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


QUERY_FILES = sorted(relative(path) for path in (QUERIES / "reads").glob("*.rq"))
def limits_a_column(query):
    """Whether a call that reads `query` limits the key of some column to words (`enum`)."""
    return any(path is not None and any("enum" in part for part, _ in leaves_of(call).get(path, []))
               for call in reads_of() if query in mapped(call) for path in mapped(call)[query].values())


FIXTURE_RESULTS = [(fixture.name, relative(entry.query), entry.result)
                   for fixture in FIXTURES for entry in manifest_entries(fixture.manifest)
                   if entry.query is not None and relative(entry.query) in QUERY_FILES
                   and limits_a_column(relative(entry.query))]


class TestReadSchemas:
    """The schemas of the calls that read · api/*.schema.json

    Each call of `pod.store` or `pod.refs`, and each store-layer read not yet one, has one JSON Schema (draft 2020-12),
    `api/<call>.schema.json`, its request and its answer in its `$defs`, the answer as the JavaScript call gives it.
    What the calls share is in `api/reads.schema.json`. A read a query of `queries/reads/` gives the rows of names the
    query and, for each column the query selects, the key it fills (`x-cascade-reads`), and lists the keys the
    runtime adds (`x-cascade-runtime-adds`). An entry's row is one arm of `entries.schema.json` for each kind.
    """

    class TestGivenEveryRead:
        @pytest.mark.parametrize("call", READS)
        def test_has_a_request_and_an_answer_in_its_defs(self, call):
            """has a request and an answer in its defs

            The request is an object, and the call's schema is its request, as a write's is.
            """
            document = documents()[f"{call}.schema.json"]
            assert (sorted({"request", "answer"} - set(document["$defs"])), document["$ref"],
                    schema_of(call, "request")[0].get("type")) == ([], "#/$defs/request", "object")

        @pytest.mark.parametrize("call, part, value", SAMPLES)
        def test_takes_a_request_and_an_answer_made_of_its_call(self, call, part, value):
            """takes a request and an answer made of its call

            An answer that holds no row, a thing the pod does not hold (null), a key a row leaves out and a key it has
            as null are each of the schema.
            """
            assert errors(call, value, part) == []

        @pytest.mark.parametrize("call, part, value", list(BROKEN.values()), ids=list(BROKEN))
        def test_fails_a_request_or_an_answer_with_one_thing_broken(self, call, part, value):
            """fails a request or an answer with one thing broken"""
            assert errors(call, value, part) != []

    class TestGivenAQueryOfReads:
        @pytest.mark.parametrize("query", QUERY_FILES)
        def test_has_a_read_schema_whose_row_keys_fill_the_columns_it_selects(self, query):
            """has a read schema whose row keys fill the columns it selects

            Every column the query selects is filled by a key of an answer of the schemas that name the query, or
            is listed as left out (`null`), and each column a schema lists is one the query selects.
            """
            named = {call: mapped(call)[query] for call in reads_of() if query in mapped(call)}
            assert sorted(named) != []
            assert {call: sorted(set(columns) ^ selected(query)) for call, columns in named.items()} == {
                call: [] for call in named}
            assert [(call, path) for call, columns in named.items() for path in columns.values()
                    if path is not None and path not in leaves_of(call)] == []

        @pytest.mark.parametrize("call", sorted(reads_of()))
        def test_names_every_key_of_the_answer_a_column_or_a_key_the_runtime_adds(self, call):
            """names every key of the answer a column or a key the runtime adds

            Each key of the answer that holds no keys of its own is filled by a column of one of the call's queries or
            is listed as one the runtime adds, and no key is both. A column that is left out fills none.

            It compares sets of paths, so it does not see two columns' paths swapped, nor a key's type, nullability
            or `required` (the samples `VALID` and `BROKEN` are the check of those), and it checks the runtime-added
            keys only against the leaves of the schema, not against what the runtime produces: the runtime's own check
            of its answers against these schemas (step S0c) is the check of the types and of the keys it adds.
            """
            filled = {path for columns in mapped(call).values() for path in columns.values() if path is not None}
            adds = set(reads_of()[call][1])
            assert (sorted(set(leaves_of(call)) ^ (filled | adds)), sorted(filled & adds)) == ([], [])

        def test_names_a_query_for_each_read_that_has_one(self):
            """names a query for each read that has one

            A read with no query of `queries/reads/` to give its rows is one of `BY_NO_QUERY`, and no other is.
            """
            assert sorted(set(READS) ^ (set(reads_of()) | BY_NO_QUERY)) == []
            assert sorted(set(reads_of()) & BY_NO_QUERY) == []

        @pytest.mark.parametrize("fixture, query, result", FIXTURE_RESULTS,
                                 ids=[f"{name} {query.rsplit('/', 1)[1]}" for name, query, _ in FIXTURE_RESULTS])
        def test_states_a_saved_answer_in_the_terms_of_the_schema(self, fixture, query, result):
            """states a saved answer in the terms of the schema

            A fixture's saved answer to the query has the query's columns, and each value of a column whose key the
            schema limits to some words is one of them. It can fail only on that: a query's columns are also checked
            against the schema by the test above, so the cases are those of a query that has such a column (today
            `kind` of `activity.rq`, `audit.rq`, `import.rq`, `review.rq` and `made-from-messages.rq`, `disagreement`
            of `disagreements.rq`, and `kind` and `involvement` of `ai-involvement.rq`); a column whose key has no enum, and a value that is a wrong
            word of a kind the schema does not limit, it does not see.
            """
            names, rows = listed(result)
            assert sorted(names) == sorted(selected(query))
            calls = [(call, found[query]) for call, found in ((call, mapped(call)) for call in reads_of()) if query in found]
            assert calls
            limits = [(column, {word for part, _ in leaves_of(call).get(path, []) for word in part.get("enum", [])})
                      for call, columns in calls for column, path in columns.items() if path is not None]
            assert [(column, str(row[column])) for row in rows for column, words in limits
                    if words and column in row and str(row[column]) not in words] == []

    class TestGivenTheEntriesOfEveryKind:
        ARMS = sorted(VECTORS["kinds"]["marked"])

        def test_has_a_row_for_each_kind_that_has_entries_and_no_other(self):
            """has a row for each kind that has entries, and no other

            The kinds the request takes, the arms of a row and the kind words of the reference vectors are the same
            words, and the arms of `row` are those.
            """
            defs = documents()["entries.schema.json"]["$defs"]
            row = [part["$ref"].rsplit("/", 1)[1] for part in defs["row"]["anyOf"]]
            assert (sorted(defs["kind"]["enum"]), sorted(row)) == (self.ARMS,) * 2

        @pytest.mark.parametrize("word", ARMS)
        def test_names_each_kind_by_the_class_whose_reference_is_its_word(self, word):
            """names each kind by the class whose reference is its word

            An arm's `x-cascade-class` is a class `ontologies/cascade.ttl` declares whose `cascade:refKind` is the
            arm's word, and the arm's reference is of that word and the entry's marker.
            """
            arm = documents()["entries.schema.json"]["$defs"][word]
            kind = terms().namespace_manager.expand_curie(arm["x-cascade-class"])
            assert ((kind, RDF.type, OWL.Class) in terms(), terms().value(kind, CASCADE.refKind),
                    arm["properties"]["ref"]["pattern"]) == (True, Literal(word), f"^{word}@e:[0-9a-f]{{12}}$")

        @pytest.mark.parametrize("word", ARMS)
        def test_holds_the_default_fields_of_its_kind_and_no_other_key_than_its_reference(self, word):
            """holds the default fields of its kind, and no other key than its reference

            An arm's `x-cascade-default-fields` are the keys it holds besides its reference, each a key a row of any
            kind can hold, and the arm lists them once.
            """
            defs = documents()["entries.schema.json"]["$defs"]
            arm = defs[word]
            fields = arm["x-cascade-default-fields"]
            assert (len(fields), set(fields) == set(arm["properties"]) - {"ref"}, set(fields) <= set(defs["summary"]["properties"])) == (
                len(set(fields)), True, True)

        @pytest.mark.parametrize("word", ["immunization", "procedure", "note"])
        def test_gives_beside_a_date_that_names_a_basis_what_it_was_read_from(self, word):
            """gives beside a date that names a basis what it was read from

            A planned act's and a note's date could be taken for another, so the arm of each holds `dateBasis` among its
            default fields, beside `date`.
            """
            fields = documents()["entries.schema.json"]["$defs"][word]["x-cascade-default-fields"]
            assert {"date", "dateBasis"} <= set(fields)

        @pytest.mark.parametrize("word", ["immunization", "procedure", "encounter"])
        def test_gives_the_status_of_an_act_whether_it_is_asked_for_or_not(self, word):
            """gives the status of an act whether it is asked for or not

            An act that was broken off, put on hold or is under way has a date and a name as one that was done has, and is
            not negative, so the arm of each kind of act holds `status` among its default fields.
            """
            assert "status" in documents()["entries.schema.json"]["$defs"][word]["x-cascade-default-fields"]

        @pytest.mark.parametrize("kind, words", [("report", "reportClass"), ("note", "noteClass"),
                                                 ("lab-result", "labResultClass")])
        def test_takes_in_a_filter_the_words_of_the_class_of_its_row(self, kind, words):
            """takes in a filter the words of the class of its row

            The `class` of a request of a kind takes each word the `class` of that kind's row takes and no other,
            because both name the one list, and the words of `class` are the union of the three lists.
            """
            defs = documents()["entries.schema.json"]["$defs"]
            row = [part for part in defs[kind]["allOf"] if "properties" in part][0]["properties"]["class"]
            every = sorted(defs["classWord"]["enum"])
            asked = sorted(word for word in every if errors("entries", {"kind": kind, "class": word}) == [])
            union = sorted(set(defs["reportClass"]["enum"]) | set(defs["noteClass"]["enum"])
                           | set(defs["labResultClass"]["enum"]))
            assert (row, asked, every) == ({"$ref": f"#/$defs/{words}"}, sorted(defs[words]["enum"]), union)

        @pytest.mark.parametrize("words, scheme, file", [("flagMeaning", "ResultFlagMeanings", "entries"),
                                                         ("conditionStatusGroup", "ConditionStatusGroups", "entries"),
                                                         ("exposureStartBasis", "MedicationExposureStartBases", "entries"),
                                                         ("exposureEndBasis", "MedicationExposureEndBases", "entries"),
                                                         ("dateBasis", "DisplayDateBases", "entries"),
                                                         ("disagreements", "EntryDisagreements", "entries"),
                                                         ("observedAsOfBasis", "ObservedAsOfBases", "record")])
        def test_takes_the_words_of_the_vocabularys_groups(self, words, scheme, file):
            """takes the words of the vocabulary's groups

            A row's `flagMeaning` and `dateBasis`, a request's `conditionStatus`, a member's exposure `startBasis` and `endBasis`
            and a revision's `observedAsOfBasis` take the `skos:notation` of each concept of the scheme that says what each means, and no other word, so a
            reader names no code.
            """
            defs = documents()[f"{file}.schema.json"]["$defs"]
            notations = sorted(str(terms().value(concept, SKOS.notation))
                               for concept in terms().subjects(SKOS.inScheme, CASCADE[scheme]))
            words = defs[words]
            assert sorted(words.get("items", words)["enum"]) == notations

    class TestGivenTheReviewKinds:
        def test_has_the_kinds_the_query_binds_and_the_reference_clash_the_runtime_finds(self):
            """has the kinds the query binds, and the reference clash the runtime finds

            Every word the query binds to `?kind` is a kind of an item, and a kind the query does not bind is the one
            the runtime finds beside it.
            """
            source = "\n".join(line for line in (ROOT / "queries" / "reads" / "review.rq").read_text(encoding="utf-8").splitlines()
                               if not line.lstrip().startswith("#"))
            # ?no holds the status words that say "no", which are no kind.
            source = re.sub(r"VALUES \?no \{[^}]*\}", "", source)
            bound = set(re.findall(r'"([a-z]+(?:-[a-z]+)+)"', source))
            kinds = set(documents()["review.schema.json"]["$defs"]["kind"]["enum"])
            assert (sorted(bound - kinds), sorted(kinds - bound)) == ([], ["reference-clash"])
