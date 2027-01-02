import json
import math
import re

import pytest
from jsonschema import Draft202012Validator
from rdflib import BNode
from rdflib.collection import Collection
from rdflib.namespace import OWL, RDF, RDFS, SH

from api import API, BRINGING, CALLS, arms, documents, errors, followed, keys, lookup, registry, uri
from contract import CASCADE, PROV, ROOT, crate_entities
from ontologies import shapes, terms

JSON_LD = {"@id", "@type"}
DECLARED = (OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty, RDF.Property)
UNCONDITIONAL = {CASCADE.JudgmentShape, CASCADE.VerdictMembersShape, CASCADE.PersonJudgmentShape}
# The keys of each call at each API version, the ones it needs before the bar and the others after: a change to a
# key's name or to whether it is needed is a new version, a new row and api/version.json's number moved to it.
PINNED = {
    "0.1.0": {
        "enter": "id records | saidBy",
        "judge same": "id verdict members | saidBy",
        "judge different": "id verdict members | saidBy",
        "judge erroneous": "id verdict members | saidBy",
        "judge agreed": "id verdict members | saidBy",
        "judge declined": "id verdict members | saidBy",
        "judge taking": "id verdict members | saidBy",
        "judge stoppedTaking": "id verdict members | saidBy",
        "judge notSureIfTaking": "id verdict members | saidBy",
        "annotate": "id text about purpose | saidBy",
        "retract": "id what | saidBy",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "enter records[]": "kind fields |",
        "enter answer records[]": "ref version entry |",
        "notWritten<0>": "written invalid |",
        "notWritten<1>": "written refused |",
    },
    "0.2.0": {
        "enter": "id records | saidBy",
        "judge same": "id verdict members | saidBy",
        "judge different": "id verdict members | saidBy",
        "judge erroneous": "id verdict members | saidBy",
        "judge agreed": "id verdict members | saidBy",
        "judge declined": "id verdict members | saidBy",
        "judge taking": "id verdict members | saidBy",
        "judge stoppedTaking": "id verdict members | saidBy",
        "judge notSureIfTaking": "id verdict members | saidBy",
        "annotate": "id text about purpose | saidBy",
        "retract": "id what | saidBy",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "notWritten<0>": "written invalid |",
        "notWritten<1>": "written refused |",
    },
    "0.3.0": {
        "enter": "id records | saidBy draftedByModel",
        "judge same": "id verdict members | saidBy draftedByModel",
        "judge different": "id verdict members | saidBy draftedByModel",
        "judge erroneous": "id verdict members | saidBy draftedByModel",
        "judge agreed": "id verdict members | saidBy draftedByModel",
        "judge declined": "id verdict members | saidBy draftedByModel",
        "judge taking": "id verdict members | saidBy draftedByModel",
        "judge stoppedTaking": "id verdict members | saidBy draftedByModel",
        "judge notSureIfTaking": "id verdict members | saidBy draftedByModel",
        "annotate": "id text about purpose | saidBy draftedByModel",
        "retract": "id what | saidBy draftedByModel",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "model": "iri label | version",
        "notWritten<0>": "written invalid |",
        "notWritten<1>": "written refused |",
    },
    "0.4.0": {
        "enter": "id records | saidBy draftedByModel",
        "judge same": "id verdict members | saidBy draftedByModel",
        "judge different": "id verdict members | saidBy draftedByModel",
        "judge erroneous": "id verdict members | saidBy draftedByModel",
        "judge agreed": "id verdict members | saidBy draftedByModel",
        "judge declined": "id verdict members | saidBy draftedByModel",
        "judge taking": "id verdict members | saidBy draftedByModel",
        "judge stoppedTaking": "id verdict members | saidBy draftedByModel",
        "judge notSureIfTaking": "id verdict members | saidBy draftedByModel",
        "annotate": "id text about purpose | saidBy draftedByModel",
        "retract": "id what | saidBy draftedByModel",
        "import": "files | id sourceSchema match claimProfiles",
        "connect": "files | id match",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "import answer": "wrote claimedProfiles unclaimedProfiles disclaimedProfiles heldBackProfiles profiles unchanged"
                         " | activity matched changeTimesDropped notCarried schemaRulesBroken",
        "import answer changeTimesDropped[]": "record changeTime |",
        "import answer notCarried[]": "document path place count first |",
        "import answer schemaRulesBroken[]": "document path at message |",
        "import answer claimedProfiles[]": "profile judgment |",
        "import answer profiles[]": "ref claimed |",
        "connect answer": "wrote | activity matched",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "model": "iri label | version",
        "notWritten<0>": "written invalid |",
        "notWritten<1>": "written refused |",
    },
    "0.5.0": {
        "enter": "id records | saidBy draftedByModel",
        "judge same": "id verdict members | saidBy draftedByModel",
        "judge different": "id verdict members | saidBy draftedByModel",
        "judge erroneous": "id verdict members | saidBy draftedByModel",
        "judge agreed": "id verdict members | saidBy draftedByModel",
        "judge declined": "id verdict members | saidBy draftedByModel",
        "judge taking": "id verdict members | saidBy draftedByModel",
        "judge stoppedTaking": "id verdict members | saidBy draftedByModel",
        "judge notSureIfTaking": "id verdict members | saidBy draftedByModel",
        "judge about": "id verdict subject members | saidBy draftedByModel",
        "judge notAbout": "id verdict subject members | saidBy draftedByModel",
        "annotate": "id text about purpose | saidBy draftedByModel",
        "retract": "id what | saidBy draftedByModel",
        "import": "files | id sourceSchema match claimProfiles",
        "connect": "files | id match",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "import answer": "wrote claimedProfiles unclaimedProfiles disclaimedProfiles heldBackProfiles profiles unchanged"
                         " | activity matched changeTimesDropped notCarried schemaRulesBroken",
        "import answer changeTimesDropped[]": "record changeTime |",
        "import answer notCarried[]": "document path place count first |",
        "import answer schemaRulesBroken[]": "document path at message |",
        "import answer claimedProfiles[]": "profile judgment |",
        "import answer profiles[]": "ref claimed |",
        "connect answer": "wrote | activity matched",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "model": "iri label | version",
        "notWritten<0>": "written invalid |",
        "notWritten<1>": "written refused |",
    },
    "0.6.0": {
        "enter": "id records | saidBy draftedByModel",
        "judge same": "id verdict members | saidBy draftedByModel",
        "judge different": "id verdict members | saidBy draftedByModel",
        "judge erroneous": "id verdict members | saidBy draftedByModel",
        "judge agreed": "id verdict members | saidBy draftedByModel",
        "judge declined": "id verdict members | saidBy draftedByModel",
        "judge taking": "id verdict members | saidBy draftedByModel",
        "judge stoppedTaking": "id verdict members | saidBy draftedByModel",
        "judge notSureIfTaking": "id verdict members | saidBy draftedByModel",
        "judge about": "id verdict subject members | saidBy draftedByModel",
        "judge notAbout": "id verdict subject members | saidBy draftedByModel",
        "judge before": "id verdict earlier later | saidBy draftedByModel",
        "annotate": "id text about purpose | saidBy draftedByModel",
        "retract": "id what | saidBy draftedByModel",
        "import": "files | id sourceSchema match claimProfiles",
        "connect": "files | id match",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "import answer": "wrote claimedProfiles unclaimedProfiles disclaimedProfiles heldBackProfiles profiles unchanged"
                         " | activity matched changeTimesDropped notCarried schemaRulesBroken",
        "import answer changeTimesDropped[]": "record changeTime |",
        "import answer notCarried[]": "document path place count first |",
        "import answer schemaRulesBroken[]": "document path at message |",
        "import answer claimedProfiles[]": "profile judgment |",
        "import answer profiles[]": "ref claimed |",
        "connect answer": "wrote | activity matched",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "model": "iri label | version",
        "notWritten<0>": "written invalid |",
        "notWritten<1>": "written refused |",
    },
    "0.7.0": {
        "enter": "id records | saidBy draftedByModel",
        "judge same": "id verdict members | saidBy draftedByModel",
        "judge different": "id verdict members | saidBy draftedByModel",
        "judge erroneous": "id verdict members | saidBy draftedByModel",
        "judge agreed": "id verdict members | saidBy draftedByModel",
        "judge declined": "id verdict members | saidBy draftedByModel",
        "judge taking": "id verdict members | saidBy draftedByModel",
        "judge stoppedTaking": "id verdict members | saidBy draftedByModel",
        "judge notSureIfTaking": "id verdict members | saidBy draftedByModel",
        "judge about": "id verdict subject members | saidBy draftedByModel",
        "judge notAbout": "id verdict subject members | saidBy draftedByModel",
        "judge before": "id verdict earlier later | saidBy draftedByModel",
        "judge givenForLink": "id verdict from to | saidBy draftedByModel",
        "judge isAboutLink": "id verdict from to | saidBy draftedByModel",
        "annotate": "id text about purpose | saidBy draftedByModel",
        "retract": "id what | saidBy draftedByModel",
        "import": "files | id sourceSchema match claimProfiles",
        "connect": "files | id match",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "import answer": "wrote claimedProfiles unclaimedProfiles disclaimedProfiles heldBackProfiles profiles unchanged"
                         " | activity matched changeTimesDropped notCarried schemaRulesBroken",
        "import answer changeTimesDropped[]": "record changeTime |",
        "import answer notCarried[]": "document path place count first |",
        "import answer schemaRulesBroken[]": "document path at message |",
        "import answer claimedProfiles[]": "profile judgment |",
        "import answer profiles[]": "ref claimed |",
        "connect answer": "wrote | activity matched",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "model": "iri label | version",
        "notWritten<0>": "written invalid |",
        "notWritten<1>": "written refused |",
    },
    "0.8.0": {
        "enter": "id records | saidBy draftedByModel",
        "judge same": "id verdict members | saidBy draftedByModel",
        "judge different": "id verdict members | saidBy draftedByModel",
        "judge erroneous": "id verdict members | saidBy draftedByModel",
        "judge agreed": "id verdict members | saidBy draftedByModel",
        "judge declined": "id verdict members | saidBy draftedByModel",
        "judge taking": "id verdict members | saidBy draftedByModel",
        "judge stoppedTaking": "id verdict members | saidBy draftedByModel",
        "judge notSureIfTaking": "id verdict members | saidBy draftedByModel",
        "judge about": "id verdict subject members | saidBy draftedByModel",
        "judge notAbout": "id verdict subject members | saidBy draftedByModel",
        "judge before": "id verdict earlier later | saidBy draftedByModel",
        "judge givenForLink": "id verdict from to | saidBy draftedByModel",
        "judge isAboutLink": "id verdict from to | saidBy draftedByModel",
        "annotate": "id text about purpose | saidBy draftedByModel",
        "retract": "id what | saidBy draftedByModel",
        "import": "files | id sourceSchema match",
        "connect": "files | id match",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "import answer": "wrote unclaimedProfiles disclaimedProfiles heldBackProfiles profiles unchanged"
                         " | activity matched changeTimesDropped notCarried schemaRulesBroken",
        "import answer changeTimesDropped[]": "record changeTime |",
        "import answer notCarried[]": "document path place count first |",
        "import answer schemaRulesBroken[]": "document path at message |",
        "import answer profiles[]": "ref claimed |",
        "connect answer": "wrote | activity matched",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "model": "iri label | version",
        "notWritten<0>": "written invalid |",
        "notWritten<1>": "written refused |",
    },
    "0.9.0": {
        "enter": "id records | saidBy draftedByModel",
        "judge same": "id verdict members | saidBy draftedByModel",
        "judge different": "id verdict members | saidBy draftedByModel",
        "judge erroneous": "id verdict members | saidBy draftedByModel",
        "judge agreed": "id verdict members | saidBy draftedByModel",
        "judge declined": "id verdict members | saidBy draftedByModel",
        "judge taking": "id verdict members | saidBy draftedByModel",
        "judge stoppedTaking": "id verdict members | saidBy draftedByModel",
        "judge notSureIfTaking": "id verdict members | saidBy draftedByModel",
        "judge about": "id verdict subject members | saidBy draftedByModel",
        "judge notAbout": "id verdict subject members | saidBy draftedByModel",
        "judge before": "id verdict earlier later | saidBy draftedByModel",
        "judge givenForLink": "id verdict from to | saidBy draftedByModel",
        "judge isAboutLink": "id verdict from to | saidBy draftedByModel",
        "annotate": "id text about purpose | saidBy draftedByModel",
        "retract": "id what | saidBy draftedByModel",
        "import": "files | id sourceSchema match",
        "connect": "files | id match",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "import answer": "wrote unclaimedProfiles disclaimedProfiles heldBackProfiles profiles unchanged"
                         " | activity matched changeTimesDropped notCarried schemaRulesBroken",
        "import answer changeTimesDropped[]": "record changeTime |",
        "import answer notCarried[]": "document path place count first |",
        "import answer schemaRulesBroken[]": "document path at message |",
        "import answer profiles[]": "ref claimed |",
        "connect answer": "wrote | activity matched",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "model": "iri label | version",
        "notWritten<0>": "written invalid |",
        "notWritten<0> invalid[]": "key ref |",
        "notWritten<1>": "written refused |",
    },
    "0.10.0": {
        "enter": "id records | saidBy draftedByModel",
        "judge same": "id verdict members | saidBy draftedByModel",
        "judge different": "id verdict members | saidBy draftedByModel",
        "judge erroneous": "id verdict members | saidBy draftedByModel",
        "judge agreed": "id verdict members | saidBy draftedByModel",
        "judge declined": "id verdict members | saidBy draftedByModel",
        "judge taking": "id verdict members | saidBy draftedByModel",
        "judge stoppedTaking": "id verdict members | saidBy draftedByModel",
        "judge notSureIfTaking": "id verdict members | saidBy draftedByModel",
        "judge about": "id verdict subject members | saidBy draftedByModel",
        "judge notAbout": "id verdict subject members | saidBy draftedByModel",
        "judge before": "id verdict earlier later | saidBy draftedByModel",
        "judge givenForLink": "id verdict from to | saidBy draftedByModel",
        "judge isAboutLink": "id verdict from to | saidBy draftedByModel",
        "annotate": "id text about purpose | saidBy draftedByModel",
        "retract": "id what | saidBy draftedByModel",
        "import": "files | id sourceSchema match",
        "connect": "files | id match",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "import answer": "wrote unclaimedProfiles disclaimedProfiles heldBackProfiles profiles"
                         " | activity matched changeTimesDropped notCarried schemaRulesBroken",
        "import answer changeTimesDropped[]": "record changeTime |",
        "import answer notCarried[]": "document path place count first |",
        "import answer schemaRulesBroken[]": "document path at message |",
        "import answer profiles[]": "ref claimed |",
        "connect answer": "wrote | activity matched",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "model": "iri label | version",
        "notWritten<0>": "written invalid |",
        "notWritten<0> invalid[]": "key ref |",
        "notWritten<1>": "written refused |",
    },
    "0.11.0": {
        "enter": "id records | saidBy draftedByModel",
        "judge same": "id verdict members | saidBy draftedByModel",
        "judge different": "id verdict members | saidBy draftedByModel",
        "judge separate": "id verdict from to | saidBy draftedByModel",
        "judge erroneous": "id verdict members | saidBy draftedByModel",
        "judge agreed": "id verdict members | saidBy draftedByModel",
        "judge declined": "id verdict members | saidBy draftedByModel",
        "judge taking": "id verdict members | saidBy draftedByModel",
        "judge stoppedTaking": "id verdict members | saidBy draftedByModel",
        "judge notSureIfTaking": "id verdict members | saidBy draftedByModel",
        "judge about": "id verdict subject members | saidBy draftedByModel",
        "judge notAbout": "id verdict subject members | saidBy draftedByModel",
        "judge before": "id verdict earlier later | saidBy draftedByModel",
        "judge givenForLink": "id verdict from to | saidBy draftedByModel",
        "judge isAboutLink": "id verdict from to | saidBy draftedByModel",
        "annotate": "id text about purpose | saidBy draftedByModel",
        "retract": "id what | saidBy draftedByModel",
        "import": "files | id sourceSchema match",
        "connect": "files | id match",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "import answer": "wrote unclaimedProfiles disclaimedProfiles heldBackProfiles profiles"
                         " | activity matched changeTimesDropped notCarried schemaRulesBroken",
        "import answer changeTimesDropped[]": "record changeTime |",
        "import answer notCarried[]": "document path place count first |",
        "import answer schemaRulesBroken[]": "document path at message |",
        "import answer profiles[]": "ref claimed |",
        "connect answer": "wrote | activity matched",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "model": "iri label | version",
        "notWritten<0>": "written invalid |",
        "notWritten<0> invalid[]": "key ref |",
        "notWritten<1>": "written refused |",
    },
    "0.12.0": {
        "enter": "id records | saidBy draftedByModel",
        "judge same": "id verdict members | saidBy draftedByModel",
        "judge different": "id verdict members | saidBy draftedByModel",
        "judge separate": "id verdict from to | saidBy draftedByModel",
        "judge erroneous": "id verdict members | saidBy draftedByModel",
        "judge agreed": "id verdict members | saidBy draftedByModel",
        "judge declined": "id verdict members | saidBy draftedByModel",
        "judge taking": "id verdict members | saidBy draftedByModel",
        "judge stoppedTaking": "id verdict members | saidBy draftedByModel",
        "judge notSureIfTaking": "id verdict members | saidBy draftedByModel",
        "judge about": "id verdict subject members | saidBy draftedByModel",
        "judge notAbout": "id verdict subject members | saidBy draftedByModel",
        "judge before": "id verdict earlier later | saidBy draftedByModel",
        "judge givenForLink": "id verdict from to | saidBy draftedByModel",
        "judge isAboutLink": "id verdict from to | saidBy draftedByModel",
        "annotate": "id text about purpose | saidBy draftedByModel",
        "retract": "id what | saidBy draftedByModel",
        "import": "files | id sourceSchema match",
        "connect": "files | id match",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "import answer": "wrote unclaimedProfiles disclaimedProfiles heldBackProfiles profiles"
                         " | activity matched changeTimesDropped notCarried schemaRulesBroken",
        "import answer changeTimesDropped[]": "record changeTime |",
        "import answer notCarried[]": "document path place count first |",
        "import answer schemaRulesBroken[]": "document path at message |",
        "import answer profiles[]": "ref claimed |",
        "connect answer": "wrote | activity matched",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "model": "iri label | version",
        "notWritten<0>": "written invalid |",
        "notWritten<0> invalid[]": "key ref |",
        "notWritten<1>": "written refused |",
    },
    "0.13.0": {
        "enter": "id records | saidBy draftedByModel",
        "judge same": "id verdict members | saidBy draftedByModel",
        "judge different": "id verdict members | saidBy draftedByModel",
        "judge separate": "id verdict from to | saidBy draftedByModel",
        "judge erroneous": "id verdict members | saidBy draftedByModel",
        "judge agreed": "id verdict members | saidBy draftedByModel",
        "judge declined": "id verdict members | saidBy draftedByModel",
        "judge taking": "id verdict members | saidBy draftedByModel",
        "judge stoppedTaking": "id verdict members | saidBy draftedByModel",
        "judge notSureIfTaking": "id verdict members | saidBy draftedByModel",
        "judge about": "id verdict subject members | saidBy draftedByModel",
        "judge notAbout": "id verdict subject members | saidBy draftedByModel",
        "judge before": "id verdict earlier later | saidBy draftedByModel",
        "judge givenForLink": "id verdict from to | saidBy draftedByModel",
        "judge isAboutLink": "id verdict from to | saidBy draftedByModel",
        "annotate": "id text about purpose | saidBy draftedByModel",
        "retract": "id what | saidBy draftedByModel",
        "import": "files | id sourceSchema match",
        "connect": "files | id match",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "import answer": "wrote unclaimedProfiles disclaimedProfiles heldBackProfiles profiles"
                         " | activity matched changeTimesDropped notCarried schemaRulesBroken",
        "import answer changeTimesDropped[]": "record changeTime |",
        "import answer notCarried[]": "document path place count first |",
        "import answer schemaRulesBroken[]": "document path at message |",
        "import answer profiles[]": "ref claimed |",
        "connect answer": "wrote | activity matched",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "model": "iri label | version",
        "notWritten<0>": "written invalid |",
        "notWritten<0> invalid[]": "key ref |",
        "notWritten<1>": "written refused |",
    },
    "0.14.0": {
        "enter": "id records | saidBy draftedByModel",
        "judge same": "id verdict members | saidBy draftedByModel",
        "judge different": "id verdict members | saidBy draftedByModel",
        "judge separate": "id verdict from to | saidBy draftedByModel",
        "judge erroneous": "id verdict members | saidBy draftedByModel",
        "judge agreed": "id verdict members | saidBy draftedByModel",
        "judge declined": "id verdict members | saidBy draftedByModel",
        "judge taking": "id verdict members | saidBy draftedByModel",
        "judge stoppedTaking": "id verdict members | saidBy draftedByModel",
        "judge notSureIfTaking": "id verdict members | saidBy draftedByModel",
        "judge about": "id verdict subject members | saidBy draftedByModel",
        "judge notAbout": "id verdict subject members | saidBy draftedByModel",
        "judge before": "id verdict earlier later | saidBy draftedByModel",
        "judge givenForLink": "id verdict from to | saidBy draftedByModel",
        "judge isAboutLink": "id verdict from to | saidBy draftedByModel",
        "annotate": "id text about purpose | saidBy draftedByModel",
        "retract": "id what | saidBy draftedByModel",
        "import": "files | id sourceSchema match sourceName receivedAt",
        "connect": "files | id match",
        "enter answer": "records |",
        "judge answer": "judgment |",
        "annotate answer": "annotation |",
        "retract answer": "retracted |",
        "import answer": "wrote unclaimedProfiles disclaimedProfiles heldBackProfiles profiles"
                         " | activity matched changeTimesDropped notCarried schemaRulesBroken",
        "import answer changeTimesDropped[]": "record changeTime |",
        "import answer notCarried[]": "document path place count first |",
        "import answer schemaRulesBroken[]": "document path at message |",
        "import answer profiles[]": "ref claimed |",
        "connect answer": "wrote | activity matched",
        "enter records[]": "kind fields |",
        "enter answer records[]<0>": "ref version entry |",
        "enter answer records[]<1>": "ref |",
        "model": "iri label | version",
        "notWritten<0>": "written invalid |",
        "notWritten<0> invalid[]": "key ref |",
        "notWritten<1>": "written refused |",
    },
}
# A version that changed only the reads (look, and subjects' names and dates of birth) pins the keys of the one before.
PINNED["0.15.0"] = PINNED["0.14.0"]
# So did one that added a result's flag meaning and a condition status filter to entries and counts.
PINNED["0.16.0"] = PINNED["0.15.0"]
# So did one that added the unstated condition status group.
PINNED["0.17.0"] = PINNED["0.16.0"]
# So did one that added look's unread files, each source's system and a C-CDA document's records by kind.
PINNED["0.18.0"] = PINNED["0.17.0"]
# One that names whom an import is for: import's for, its answer's importedFor, and judge's importedFor arm.
PINNED["0.19.0"] = {
    **PINNED["0.18.0"],
    "judge importedFor": "id verdict subject members | saidBy draftedByModel",
    "import": "files | id sourceSchema match sourceName for receivedAt",
    "import answer": "wrote unclaimedProfiles disclaimedProfiles heldBackProfiles profiles"
                     " | activity importedFor matched changeTimesDropped notCarried schemaRulesBroken",
}
# One that added entries' records sort word pins the keys of the one before.
PINNED["0.20.0"] = PINNED["0.19.0"]
# So did one that added counts' by and fields on the from include.
PINNED["0.21.0"] = PINNED["0.20.0"]
# One that lets enter take a nested value and say the dosages it merged: an enter answer's records[] takes dosagesMerged.
PINNED["0.22.0"] = {**PINNED["0.21.0"], "enter answer records[]<0>": "ref version entry | dosagesMerged",
                    "enter answer records[]<0> dosagesMerged[]": "node count |"}
# One that added the fields of a dosage a member shows, one for each dosage term, and a dispense's dosages, pins the keys of the one before.
PINNED["0.23.0"] = PINNED["0.22.0"]
# So did one that added what a member shows of a status reason, and of a dispense's type and performer.
PINNED["0.24.0"] = PINNED["0.23.0"]
# So did one that let an observation take a lab result's value terms and its components, and a member show its components and a panel's members.
PINNED["0.25.0"] = PINNED["0.24.0"]
# So did one that moved a prescription's supply, repeats and dispensing window, in enter, under its dispense request.
PINNED["0.26.0"] = PINNED["0.25.0"]
# So did one that added what a medication member shows of its exposure.
PINNED["0.27.0"] = PINNED["0.26.0"]
# So did one that made conditionStatus take says-no for refuted, the group that also holds a condition stated as absent.
PINNED["0.28.0"] = PINNED["0.27.0"]
# So did one that added what an entry's date was read from, and a member's issue and effective dates.
PINNED["0.29.0"] = PINNED["0.28.0"]
# So did one that added what a revision's observation time was read from, and when a document was made.
PINNED["0.30.0"] = PINNED["0.29.0"]
# So did one that added whether a result is a laboratory's, the value kinds a result can have, how, where and on what specimen it was made, and specimens.
PINNED["0.31.0"] = PINNED["0.30.0"]
# What conditions, allergies, vaccinations and procedures say, and what every kind has, are answers alone: no request
# changes.
PINNED["0.32.0"] = PINNED["0.31.0"]
# So did one that added what a patient profile's and an organization's version says, and the names of a patient with no one name.
PINNED["0.33.0"] = PINNED["0.32.0"]
# So did one that added what a medication's product and order, a note, a document and a family history say.
PINNED["0.34.0"] = PINNED["0.33.0"]
# So did one that added visits, clinicians and who took part in what each record says.
PINNED["0.35.0"] = PINNED["0.34.0"]
# So did one that added whether an entry read alone says no.
PINNED["0.36.0"] = PINNED["0.35.0"]
# So did one that added the time each revision and member is ranked by, and when a file was received.
PINNED["0.37.0"] = PINNED["0.36.0"]
# So did one that added whether a medication's active prescriptions give directions that differ.
PINNED["0.38.0"] = PINNED["0.37.0"]
# So did one that added which member a result's value is from.
PINNED["0.39.0"] = PINNED["0.38.0"]
# One that says what an entry's records disagree on, and lets judge acknowledge it.
PINNED["0.40.0"] = {**PINNED["0.39.0"], "judge acknowledged": "id verdict warning members | saidBy draftedByModel"}
# One that added two words an entry's records may leave open: one was stopped, and no stop date was given.
PINNED["0.41.0"] = PINNED["0.40.0"]
# One whose calls that say something take when it was said.
PINNED["0.42.0"] = {
    label: f"{sets} saidAt" if label.split()[0] in ("enter", "judge", "annotate", "retract") and "answer" not in label
    and "[]" not in label else sets for label, sets in PINNED["0.41.0"].items()}
# One that says when one record calls an allergy over and another active, and lets judge say whether it is still there.
PINNED["0.43.0"] = {**PINNED["0.42.0"], **{f"judge {verdict}": "id verdict members | saidBy draftedByModel saidAt"
                                           for verdict in ("stillPresent", "noLongerPresent", "notSureIfPresent")}}
# One that added four words of a result whose records give another value or flag.
PINNED["0.44.0"] = PINNED["0.43.0"]
# One that gives, on the row, each component of a result that its source flagged.
PINNED["0.45.0"] = PINNED["0.44.0"]
# One that says of an act that was done that its source gave the same number to a plan: a word more, and no key.
PINNED["0.46.0"] = PINNED["0.45.0"]
# One whose still-active is said of a condition too, which is then among the current ones; no key is new.
PINNED["0.47.0"] = PINNED["0.46.0"]
# One that added a word: a list says that a medication is not taken, beside a record that says it is.
PINNED["0.48.0"] = PINNED["0.47.0"]
# One that gives, on a result's row, why it has no value, in its source's words or by a code.
PINNED["0.49.0"] = PINNED["0.48.0"]
# One that gives, on a result's row, the words its source wrote for a flag, and a word that another record has some.
PINNED["0.50.0"] = PINNED["0.49.0"]
# One whose rows of vaccinations and procedures give the status without being asked.
PINNED["0.51.0"] = PINNED["0.50.0"]
# One that added a word: a medication whose status is not known is listed until the day its source says its use ends.
PINNED["0.52.0"] = PINNED["0.51.0"]
# So did one that added what an adapter reported of a document to an import read, and to a record read when asked.
PINNED["0.53.0"] = PINNED["0.52.0"]
# One that says of an allergy, a vaccination or a procedure that a record of another entry says no to it.
PINNED["0.54.0"] = PINNED["0.53.0"]
ANNOTATE ={"id": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20", "text": "Why?", "about": ["allergy@r:25a4876c740b"],
            "purpose": "question"}
NESTED = {"id": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20", "records": [
    {"kind": "medication", "fields": {"drugName": "Prednisone", "prescribedOrReported": "prescribed", "structuredDosage": [
        {"dosageText": "1 tablet daily", "dosageDoseQuantity": {"decimalValue": 1, "writtenValue": "1", "unitText": "tablet"}},
        {"dosageText": "2 tablets daily", "dosageDoseQuantity": {"decimalValue": 2, "writtenValue": "2", "unitText": "tablet"}}]}},
    {"kind": "allergy", "fields": {"allergenName": "Peanut", "reaction": [
        {"reactionManifestationText": "Hives", "reactionSeverity": "mild"}, {"reactionManifestationText": "Wheezing"}]}},
    {"kind": "lab-result", "fields": {"testName": "Potassium", "referenceRange": [
        {"referenceRangeTypeCode": {"system": "http://terminology.hl7.org/CodeSystem/referencerange-meaning", "code": "normal"},
         "referenceRangeLow": {"decimalValue": 3.5, "writtenValue": "3.5", "ucumUnit": "mmol/L"}},
        {"referenceRangeTypeText": "Critical", "referenceRangeAgeLow": {"writtenValue": "18", "ucumUnit": "a"}}]}},
    {"kind": "immunization", "fields": {"vaccineName": "Influenza", "vaccineDoseQuantity": {
        "decimalValue": 0.5, "writtenValue": "0.5", "ucumUnit": "mL"}}},
    {"kind": "observation", "fields": {"testName": "Blood pressure", "testCode": {"system": "http://loinc.org", "code": "85354-9"},
        "component": [
            {"testCode": {"system": "http://loinc.org", "code": "8480-6"}, "resultValueKind": "https://ns.cascadeprotocol.org/cascade#QuantityResultValue",
             "resultQuantity": {"decimalValue": 120, "writtenValue": "120", "ucumUnit": "mm[Hg]"},
             "referenceRange": {"referenceRangeHigh": {"decimalValue": 130, "writtenValue": "130", "ucumUnit": "mm[Hg]"}}},
            {"testCode": {"system": "http://loinc.org", "code": "8462-4"}, "resultValueKind": "https://ns.cascadeprotocol.org/cascade#QuantityResultValue",
             "resultQuantity": {"decimalValue": 80, "writtenValue": "80", "ucumUnit": "mm[Hg]"}}]}}]}
ENTER = {"id": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20",
         "records": [{"kind": "condition", "fields": {"conditionName": "Asthma", "onsetDate": "2019"}}]}
JUDGE = {"id": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20", "verdict": "same",
         "members": ["medication@r:3a850ad07e16", "urn:uuid:d2d84b12-5b41-8ad3-aeee-ca2e7c70e781"]}
RETRACT = {"id": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20", "what": "annotation:a09473d7c660",
           "saidBy": "person:7c2d9e415a8b"}
MODEL = {"iri": "https://app.example/models/drafter", "label": "Drafter", "version": "2026-11"}
IMPORT = {"files": {"summary.xml": "PENsaW5pY2FsRG9jdW1lbnQvPg=="}, "id": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20"}
CONNECT = {"files": {"hospital/connect.json": "e30=", "hospital/capability.json": ""}}
IMPORTED = {"wrote": ["provenance/import.ttl"], "activity": "urn:uuid:9b2f6d1e-7c4a-4e3b-8f5d-2a6c1e0b9d47",
            "unclaimedProfiles": ["urn:uuid:d2d84b12-5b41-8ad3-aeee-ca2e7c70e781"],
            "disclaimedProfiles": [], "heldBackProfiles": [],
            "profiles": [{"ref": "patient-profile:3e1c0b2a9d84", "claimed": False}]}
TAKEN = {**{call: {**body, "draftedByModel": MODEL} for call, body in
          {"annotate": ANNOTATE, "enter": ENTER, "judge": JUDGE, "retract": RETRACT}.items()},
         "import": IMPORT, "connect": CONNECT}
BEFORE = {"id": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20", "verdict": "before", "earlier": "revision:3a850ad07e16",
          "later": "urn:cascade:revision-setting:ni:///sha-256;pZwniqxsmezwxoW4B9sX2hU-Y68o-dbvN49d85yHgVQ"}
GIVEN_FOR = {"id": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20", "verdict": "givenForLink",
             "from": "medication@r:3a850ad07e16", "to": ["condition@r:58858af9286c"]}
IS_ABOUT = {**GIVEN_FOR, "verdict": "isAboutLink", "from": "annotation:359dcd3d3e76"}
WHOLE = [*((call, "request", TAKEN[call]) for call in sorted(TAKEN)), ("enter", "request", NESTED), ("judge", "request", BEFORE),
         ("judge", "request", GIVEN_FOR), ("judge", "request", IS_ABOUT), ("import", "answer", IMPORTED),
         *((call, "request", {**TAKEN[call], "saidAt": said}) for call in ("annotate", "enter", "judge", "retract")
           for said in ("2026-03-01T09:00:00Z", "2026-03-01T09:00:00.125-05:00", "unknown")),
         ("import", "request", {**IMPORT, "sourceName": "Cascade North Portal \u2014 Kestrel " + "n" * 169,
                                "receivedAt": "2026-10-06T12:00:00Z"}),
         ("enter", "answer", {"records": [{"ref": "medication@r:25a4876c740b", "version": "medication@v:9a53f8337314",
                                           "entry": "medication@e:41376997974d", "dosagesMerged": [
                                               {"node": "urn:uuid:9b2f6d1e-7c4a-4e3b-8f5d-2a6c1e0b9d47", "count": 2}]}]}),
         ("judge", "answer", {"written": False, "invalid": [{"key": "subject", "ref": "person:ffffffffffff"},
                                                             {"key": "members", "ref": "person:ffffffffffff"}]})]
# Bodies the runtime refuses by a rule, after its `invalid` check, and the schema takes: it leaves them to the pod.
RULE_REFUSED = {
    "an enter whose nested value names no property of its node": ("enter", {**ENTER, "records": [{
        "kind": "allergy", "fields": {"allergenName": "Peanut", "reaction": {"text": "hives"}}}]}),
    "an enter whose field holds an empty list": ("enter", {**ENTER, "records": [{"kind": "allergy", "fields": {
        "allergenName": []}}]}),
    "a Same of one member twice": ("judge", {**JUDGE, "members": [JUDGE["members"][0]] * 2}),
    "a Before of one revision as both": ("judge", {**BEFORE, "later": BEFORE["earlier"]}),
    "a link from one of its to": ("judge", {**GIVEN_FOR, "to": [GIVEN_FOR["from"], *GIVEN_FOR["to"]]}),
}
BROKEN_REFERENCES = ["person:Sally", "condition:58858af9286c", "judgment:xyz", "annotation:A09473D7C660",
                     "medication@r:xyz", "allergy@v:", "doc:25a4876c740b0", "patient-profile:xyz", "revision@v:25a4876c740b"]


VECTORS = json.loads((ROOT / "tests" / "vectors" / "references" / "vectors.json").read_text(encoding="utf-8"))
MARKED_FORMS = {"r": "recordReference", "v": "versionReference", "e": "entryReference"}


def form_of(vector):
    """The `$defs` of `api/common.schema.json` a valid reference's kind and marker name."""
    words = vector["kind"].split("-")
    return MARKED_FORMS.get(vector.get("marker"), "".join([words[0], *(word.capitalize() for word in words[1:])]) + "Reference")


BROKEN = {
    "a body that is no object": ("retract", "request", [RETRACT]),
    "a key its call does not take": ("annotate", "request", {**ANNOTATE, "pod": "ben"}),
    "a key its call needs, left out": ("annotate", "request", {k: v for k, v in ANNOTATE.items() if k != "purpose"}),
    "an id that is no urn:uuid:": ("annotate", "request", {**ANNOTATE, "id": "question-1"}),
    **{f"{call} said at {said!r}": (call, "request", {**TAKEN[call], "saidAt": said}) for call in ("annotate", "enter", "judge", "retract")
       for said in ("2026-03-01", "2026-03-01T09:00:00", "2026-03-01 09:00:00Z", "today", "", None)},
    "a name that is no string": ("retract", "request", {**RETRACT, "what": 42}),
    "members that are no list": ("judge", "request", {**JUDGE, "members": JUDGE["members"][0]}),
    "a Before that names no later": ("judge", "request", {k: v for k, v in BEFORE.items() if k != "later"}),
    "a link that names no from": ("judge", "request", {k: v for k, v in GIVEN_FOR.items() if k != "from"}),
    "a link that names no to": ("judge", "request", {k: v for k, v in IS_ABOUT.items() if k != "to"}),
    "a link of an empty to": ("judge", "request", {**GIVEN_FOR, "to": []}),
    "a link of a to that is no list": ("judge", "request", {**GIVEN_FOR, "to": GIVEN_FOR["to"][0]}),
    "a link of a from that is a list": ("judge", "request", {**GIVEN_FOR, "from": GIVEN_FOR["to"]}),
    "a Before of a key more": ("judge", "request", {**BEFORE, "members": [BEFORE["earlier"], BEFORE["later"]]}),
    "a Different of one member": ("judge", "request", {**JUDGE, "verdict": "different", "members": JUDGE["members"][:1]}),
    "a verdict written as its term": ("judge", "request", {**JUDGE, "verdict": "Same"}),
    "a record with no kind": ("enter", "request", {**ENTER, "records": [{"fields": {"conditionName": "Asthma"}}]}),
    "a record of a key more": ("enter", "request", {**ENTER, "records": [{**ENTER["records"][0], "id": "a"}]}),
    "a scalar property holding a nested value": ("enter", "request", {**ENTER, "records": [{
        "kind": "allergy", "fields": {"allergenName": {"reactionManifestationText": "Peanut"}}}]}),
    "a node property holding a string": ("enter", "request", {**ENTER, "records": [{
        "kind": "allergy", "fields": {"allergenName": "Peanut", "reaction": "hives"}}]}),
    "a nested value holding a list of lists": ("enter", "request", {**ENTER, "records": [{
        "kind": "allergy", "fields": {"allergenName": "Peanut", "reaction": [[{"reactionSeverity": "mild"}]]}}]}),
    "dosages merged naming a count of one": ("enter", "answer", {"records": [{
        "ref": "medication@r:25a4876c740b", "version": "medication@v:9a53f8337314", "entry": "medication@e:41376997974d",
        "dosagesMerged": [{"node": "urn:uuid:9b2f6d1e-7c4a-4e3b-8f5d-2a6c1e0b9d47", "count": 1}]}]}),
    "fields that are no object": ("enter", "request", {**ENTER, "records": [{"kind": "allergy", "fields": ["Codeine"]}]}),
    "a drafting model with no label": ("judge", "request", {**JUDGE, "draftedByModel": {"iri": MODEL["iri"]}}),
    "a drafting model with no iri": ("enter", "request", {**ENTER, "draftedByModel": {"label": MODEL["label"]}}),
    "a drafting model of a key more": ("retract", "request", {**RETRACT, "draftedByModel": {**MODEL, "name": "x"}}),
    "a drafting model whose iri is no iri": ("annotate", "request", {**ANNOTATE, "draftedByModel": {**MODEL, "iri": "a model"}}),
    "a drafting model whose iri is a short reference": ("judge", "request", {**JUDGE, "draftedByModel": {
        **MODEL, "iri": "person:abcdefabcdef"}}),
    "a drafting model whose iri is a marked short reference": ("judge", "request", {**JUDGE, "draftedByModel": {
        **MODEL, "iri": "allergy@r:abcdefabcdef"}}),
    "a drafting model whose iri is a revision's reference": ("judge", "request", {**JUDGE, "draftedByModel": {
        **MODEL, "iri": "revision:abcdefabcdef"}}),
    "a drafting model whose label is spaces": ("enter", "request", {**ENTER, "draftedByModel": {**MODEL, "label": " \t "}}),
    "an answer neither written nor refused": ("judge", "answer", {"written": False}),
    "an answer both refused and invalid": ("judge", "answer", {"written": False, "refused": "no", "invalid": ["a"]}),
    "an answer of an empty invalid list": ("annotate", "answer", {"written": False, "invalid": []}),
    "an invalid reference named by no key (0.9.0)": ("judge", "answer", {"written": False, "invalid": ["person:ffffffffffff"]}),
    "an invalid entry of a key and no reference": ("judge", "answer", {"written": False, "invalid": [{"key": "subject"}]}),
    "an invalid entry of no key": ("judge", "answer", {"written": False, "invalid": [{"ref": "person:ffffffffffff"}]}),
    "a judgment answered by its full name": ("judge", "answer",
                                             {"judgment": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20"}),
    "a person answered with a version": ("enter", "answer", {"records": [{"ref": "person:7c2d9e415a8b",
                                                                          "version": "allergy@v:9a53f8337314"}]}),
    "an entry answered as a record's": ("enter", "answer", {"records": [{"ref": "allergy@r:25a4876c740b",
                                                                         "version": "allergy@v:9a53f8337314",
                                                                         "entry": "allergy@r:41376997974d"}]}),
    "an import of no files": ("import", "request", {k: v for k, v in IMPORT.items() if k != "files"}),
    "a file's bytes not in base64": ("import", "request", {**IMPORT, "files": {"summary.xml": "<ClinicalDocument/>"}}),
    "a file's bytes in base64url": ("connect", "request", {"files": {"hospital/connect.json": "e30_"}}),
    "files given as a list": ("connect", "request", {"files": [CONNECT["files"]]}),
    "a claim an import no longer takes (0.8.0)": ("import", "request", {**IMPORT, "claimProfiles": ["patient-profile:3e1c0b2a9d84"]}),
    "an import answering no profiles": ("import", "answer", {k: v for k, v in IMPORTED.items() if k != "profiles"}),
    "a profile answered by its full name": ("import", "answer", {**IMPORTED, "profiles": [
        {"ref": "urn:uuid:d2d84b12-5b41-8ad3-aeee-ca2e7c70e781", "claimed": False}]}),
    "a count an import answer no longer gives (0.10.0)": ("import", "answer", {**IMPORTED, "unchanged": 0}),
    "a source's name of spaces only": ("import", "request", {**IMPORT, "sourceName": " \t "}),
    "a source's name holding a control character": ("import", "request", {**IMPORT, "sourceName": "North\u0007"}),
    "a source's name ending in a line break": ("import", "request", {**IMPORT, "sourceName": "North\n"}),
    "a source's name of more than 200 characters": ("import", "request", {**IMPORT, "sourceName": "n" * 201}),
    "a connect answering profiles": ("connect", "answer", {"wrote": [], "profiles": []}),
}


def walk(node):
    """Every object in a JSON value, itself first."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


def as_list(value):
    return value if isinstance(value, list) else [value]


def fills(value):
    """The properties a key's schema says it fills, as written."""
    return [*as_list(value.get("x-cascade-property", [])), *as_list(value.get("x-cascade-path", []))]


def is_declared(written):
    """Whether `written` is a JSON-LD keyword or a property `ontologies/cascade.ttl` declares, by a prefix it binds."""
    if written in JSON_LD:
        return True
    try:
        term = terms().namespace_manager.expand_curie(written)
    except ValueError:
        return False
    return any((term, RDF.type, kind) in terms() for kind in DECLARED)


def term(written):
    return terms().namespace_manager.expand_curie(written)


def listed(node, predicate):
    head = shapes().value(node, predicate)
    return [] if head is None else list(Collection(shapes(), head))


def excluded(shape):
    """The verdicts whose judgments the rest of a shape's `sh:or` holds: those its first arm excludes, by `sh:hasValue`
    or `sh:in` on `cascade:verdict`, under `sh:not` or an `sh:and` of one."""
    arms_ = listed(shape, SH["or"])
    if not arms_:
        return set()
    first = arms_[0]
    nots = [*shapes().objects(first, SH["not"]),
            *(found for part in listed(first, SH["and"]) for found in shapes().objects(part, SH["not"]))]
    return {verdict for each in nots if shapes().value(each, SH.path) == CASCADE.verdict
            for verdict in [*shapes().objects(each, SH.hasValue), *listed(each, SH["in"])]}


def verdict_shapes(verdict):
    """The verdict's shape: each shape targeting `cascade:Judgment` whose first `sh:or` arm excludes the other
    verdicts, and the three every judgment meets."""
    return UNCONDITIONAL | {shape for shape in shapes().subjects(SH.targetClass, CASCADE.Judgment)
                            if verdict in excluded(shape)}


def constraints(shape):
    """The property shapes a shape holds a judgment of its verdict to: each arm of its `sh:or` after the first, or the
    shape itself, and the `sh:property` of each."""
    found = []
    for part in listed(shape, SH["or"])[1:] or [shape]:
        found += ([part] if shapes().value(part, SH.path) is not None else []) + list(shapes().objects(part, SH.property))
    return found


def path_terms(path):
    """The properties on a path: itself, or a sequence path's each."""
    if not isinstance(path, BNode):
        return [path]
    return list(Collection(shapes(), path)) if shapes().value(path, RDF.first) is not None else []


def constrained(shape, seen=None):
    """Every property on a path anywhere in the shape, through its blank nodes, a sequence path's each."""
    seen = set() if seen is None else seen
    for predicate, value in shapes().predicate_objects(shape):
        if predicate == SH.path:
            yield from path_terms(value)
        elif isinstance(value, BNode) and value not in seen:
            seen.add(value)
            yield from constrained(value, seen)


def counts(verdict, kind):
    return [int(value) for shape in verdict_shapes(verdict) for each in constraints(shape)
            if shapes().value(each, SH.path) == PROV.hadMember for value in shapes().objects(each, kind)]


def warned(schema, resolver):
    """The least members the shape asks of an Acknowledged of each of the warnings the arm's `warning` names, if it has one:
    the `sh:minCount` of each `sh:or` of it that exempts every other warning."""
    warning = keys(schema, resolver)[0].get("warning")
    if warning is None:
        return []
    named, found = {term(each) for each in warning[0]["x-cascade-values"].values()}, []
    for choice in shapes().objects(None, SH["or"]):
        options = list(shapes().items(choice))
        exempt = shapes().value(options[0], SH["not"]) if len(options) == 2 else None
        if exempt is not None and shapes().value(exempt, SH.path) == CASCADE.answersWarningOfKind:
            kinds = shapes().value(exempt, SH["in"])
            if kinds is not None and named <= set(shapes().items(kinds)):
                found.append(int(shapes().value(options[1], SH.minCount)))
    return found


def required(verdict):
    """The properties the verdict's shape needs: a sequence path's first."""
    return {path_terms(shapes().value(each, SH.path))[0] for shape in verdict_shapes(verdict)
            for each in constraints(shape) if any(int(value) >= 1 for value in shapes().objects(each, SH.minCount))}


def verdict_of(schema, resolver):
    return term(keys(schema, resolver)[0]["verdict"][0]["x-cascade-value"])


def filled(call):
    return lookup(uri(call, "request"))[0].get("x-cascade-filled", [])


def request_keys(schema, resolver, at=""):
    """Each key of a request, as `(where, schema)`, and the keys of each object a key's list holds."""
    taken, _ = keys(schema, resolver)
    for key, (value, inner) in taken.items():
        yield f"{at}{key}", value
        value, inner = followed(value, inner)
        if "items" in value:
            items, deeper = followed(value["items"], inner)
            if "properties" in items or "allOf" in items:
                yield from request_keys(items, deeper, f"{at}{key}[].")


def member_counts(schema, resolver):
    """The least and the most members a judge arm's keys name: one for each key filling `prov:hadMember` with one
    name, its `minItems` and `maxItems` for a list; a key it does not need counts in the most only."""
    taken, needed = keys(schema, resolver)
    least, most = 0, 0
    for key, (value, inner) in taken.items():
        if "prov:hadMember" not in fills(value):
            continue
        value, _ = followed(value, inner)
        many = value.get("type") == "array"
        least += (value.get("minItems", 0) if many else 1) if key in needed else 0
        most += value.get("maxItems", math.inf) if many else 1
    return least, most


def key_sets(schema, resolver, label):
    """The keys an object schema needs and the others it takes, by `label`; and likewise each object a key's list holds
    (`<label> <key>[]`) and each arm of a `oneOf` (`<label><n>`)."""
    schema, resolver = followed(schema, resolver)
    if "oneOf" in schema:
        return {found: sets for at, arm in enumerate(schema["oneOf"])
                for found, sets in key_sets(arm, resolver, f"{label}<{at}>").items()}
    taken, needed = keys(schema, resolver)
    found = {label: (needed, set(taken) - needed)}
    for key, (value, inner) in taken.items():
        value, inner = followed(value, inner)
        if "items" in value:
            items, deeper = followed(value["items"], inner)
            if {"properties", "allOf", "oneOf"} & set(items):
                found |= key_sets(items, deeper, f"{label} {key}[]")
    return found


def pinned(row):
    return {label: tuple(set(part.split()) for part in written.split("|")) for label, written in row.items()}


def version():
    return json.loads((API / "version.json").read_text(encoding="utf-8"))["version"]


def semantic(number):
    return tuple(int(part) for part in number.split("."))


ARMS = [(label, schema, resolver) for call in CALLS + BRINGING for label, schema, resolver in arms(call)]
JSON_ARMS = [(label, schema, resolver) for call in CALLS for label, schema, resolver in arms(call)]
VERDICT_ARMS = [(label, schema, resolver) for label, schema, resolver in ARMS if label.startswith("judge ")]


class TestApiSchemas:
    """The schemas of the calls that write · api/*.schema.json, api/version.json

    Each call that writes has one JSON Schema (draft 2020-12), `api/<call>.schema.json`, its request and its answer in
    its `$defs`; `judge`'s request is one arm per verdict, and `import` and `connect`, which bring files in, take them
    in base64. The forms of a reference, the answers of a call that wrote
    nothing and `saidBy` are in `api/common.schema.json`. A request's key names in `x-cascade-property` the property it
    fills, and what the runtime fills is listed once per call in `x-cascade-filled`, except for `import` and `connect`:
    they take files, and the runtime fills nothing an app could have written, so they list none. `api/version.json`
    holds the one API version number.
    """

    class TestGivenEverySchema:
        @pytest.mark.parametrize("name", sorted(documents()))
        def test_is_json_schema_whose_every_ref_resolves(self, name):
            """is JSON Schema whose every `$ref` resolves"""
            document = documents()[name]
            Draft202012Validator.check_schema(document)
            resolver = registry().resolver(document["$id"])
            for node in walk(document):
                if "$ref" in node:
                    resolver.lookup(node["$ref"])
            for node in walk(document):
                for form in node.get("x-cascade-named-by", []):
                    assert form in documents()["common.schema.json"]["$defs"]

        @pytest.mark.parametrize("name", sorted(documents()))
        def test_names_as_a_property_only_one_the_vocabulary_declares(self, name):
            """names as a property only one the vocabulary declares

            Each `x-cascade-property` and `x-cascade-filled` is `@id`, `@type` or a property `ontologies/cascade.ttl`
            declares, written by a prefix it binds; an `x-cascade-properties` is a prefix it binds, or a property of one.
            """
            written = [found for node in walk(documents()[name])
                       for found in [*fills(node), *node.get("x-cascade-filled", [])]]
            namespaces = [each for node in walk(documents()[name]) if "x-cascade-properties" in node
                          for each in as_list(node["x-cascade-properties"])]
            assert [each for each in written if not is_declared(each)] == []
            assert [each for each in namespaces if each.split(":")[0] not in dict(terms().namespaces())] == []

    class TestGivenTheNodeClassesTheVocabularyDefines:
        def test_lists_in_enter_each_property_a_record_holds_a_node_in(self):
            """lists in enter each property of a record kind whose range is a node class

            `enter.schema.json`'s `fields.properties` names the keys that take a nested value. They are derived here from
            `ontologies/cascade.ttl`: each property whose range is cascade:StructuredDosage, cascade:AllergyReaction,
            cascade:ReferenceRange, cascade:ObservationComponent, cascade:DispenseRequest, cascade:SampledData, cascade:ReportMedia,
            cascade:ConditionStage, cascade:ConditionEvidence, cascade:VaccinationProtocol, cascade:VaccinationReaction,
            cascade:FocalDevice, cascade:PersonName, cascade:Address, cascade:ContactPoint, cascade:Communication, cascade:Race,
            cascade:Ethnicity, cascade:TribalAffiliation, cascade:ContactParty, cascade:Ingredient, cascade:Batch,
            cascade:RequestedSubstitution, cascade:DispensedSubstitution, cascade:InitialFill, cascade:FamilyMemberCondition,
            cascade:HealthcareParticipant or cascade:Quantity and whose domain is a record kind, not one of those node classes
            (a dosage's doseQuantity and a range's low bound are keys of the nested value, not of the record). A property
            added for a new node-valued key that the list lacks fails here, not as a key that silently cannot be entered.
            """
            nodes = {CASCADE.StructuredDosage, CASCADE.AllergyReaction, CASCADE.ReferenceRange, CASCADE.Quantity,
                     CASCADE.ObservationComponent, CASCADE.DispenseRequest, CASCADE.SampledData, CASCADE.ReportMedia,
                     CASCADE.ConditionStage, CASCADE.ConditionEvidence, CASCADE.VaccinationProtocol,
                     CASCADE.VaccinationReaction, CASCADE.FocalDevice, CASCADE.PersonName, CASCADE.Address,
                     CASCADE.ContactPoint, CASCADE.Communication, CASCADE.Race, CASCADE.Ethnicity,
                     CASCADE.TribalAffiliation, CASCADE.ContactParty, CASCADE.Ingredient, CASCADE.Batch,
                     CASCADE.RequestedSubstitution, CASCADE.DispensedSubstitution, CASCADE.InitialFill,
                     CASCADE.FamilyMemberCondition, CASCADE.HealthcareParticipant}
            holders = {each for each in terms().subjects(RDFS.range, None)
                       if set(terms().objects(each, RDFS.range)) & nodes
                       and set(terms().objects(each, RDFS.domain)) and not set(terms().objects(each, RDFS.domain)) & nodes}
            derived = sorted(str(each).removeprefix(str(CASCADE)) for each in holders)
            listed = sorted(documents()["enter.schema.json"]["$defs"]["record"]["properties"]["fields"]["properties"])
            assert derived == listed

    class TestGivenTheReferenceVectors:
        """tests/vectors/references/vectors.json"""

        def test_names_each_valid_reference_in_the_form_of_its_kind_and_marker_and_no_full_name(self):
            """names each valid reference in the form of its kind and marker, and no full name"""
            assert [vector["reference"] for vector in VECTORS["valid"]
                    if errors("common", vector["reference"], form_of(vector))
                    or not errors("common", vector["reference"], "fullName")] == []

        def test_names_no_broken_short_reference_a_full_name(self):
            """names no broken short reference a full name

            A text whose scheme is a kind word is a short reference badly made, which the pod answers `invalid`, never
            a full name.
            """
            assert [text for text in BROKEN_REFERENCES if not errors("common", text, "fullName")] == []

        def test_lists_the_kind_words_of_the_vectors_each_time_it_lists_them(self):
            """lists the kind words of the vectors each time it lists them

            The words of the three marked forms and of the full name's `not` are `kinds.marked` of the vectors, and the
            full name's the unmarked ones too.
            """
            common, kinds = documents()["common.schema.json"]["$defs"], VECTORS["kinds"]
            listed_words = {name: re.findall(r"\^\(([^)]*)\)", common[name]["pattern"])
                            for name in ("recordReference", "versionReference", "entryReference")}
            listed_words["fullName"] = re.findall(r"\^\(([^)]*)\)", common["fullName"]["not"]["anyOf"][1]["pattern"])
            marked, unmarked = "|".join(kinds["marked"]), "|".join(kinds["unmarked"])
            assert listed_words == {"recordReference": [marked], "versionReference": [marked], "entryReference": [marked],
                                    "fullName": [marked, unmarked]}

        def test_holds_a_models_iri_off_exactly_the_kinds_its_defs_name(self):
            """holds a model's iri off exactly the kinds its `$defs` name

            The lookahead of `model`'s `iri` lists the marked kind words and the unmarked ones: the words of
            `recordReference` and the kinds the `*Reference` definitions of no marker are named for, no more and no fewer.
            """
            common = documents()["common.schema.json"]["$defs"]
            marked, unmarked = re.search(r"\^\(\?!\(\?:([^)]*)\)@\[rve\]:\[0-9a-f\]\{12\}\$\|\(\?:([^)]*)\):",
                                         common["model"]["properties"]["iri"]["pattern"]).groups()
            kebab = lambda name: re.sub(r"(?<!^)([A-Z])", lambda each: "-" + each.group(1).lower(), name).lower()
            defined = {kebab(name.removesuffix("Reference")) for name in common
                       if name.endswith("Reference") and "pattern" in common[name] and "@" not in common[name]["pattern"]}
            assert (marked.split("|"), sorted(unmarked.split("|"))) == (
                re.findall(r"\^\(([^)]*)\)", common["recordReference"]["pattern"])[0].split("|"), sorted(defined))

        def test_names_no_invalid_text_a_reference(self):
            """names no invalid text a reference"""
            assert [vector["text"] for vector in VECTORS["invalid"]
                    if not errors("common", vector["text"], "reference")] == []

    class TestGivenEveryArmOfARequest:
        @pytest.mark.parametrize("label, schema, resolver", ARMS, ids=[label for label, _, _ in ARMS])
        def test_says_what_each_key_fills(self, label, schema, resolver):
            """says what each key fills

            Each key, and each key of an object a key's list holds, carries `x-cascade-property` or, for a key whose
            keys are themselves properties, `x-cascade-properties`. On `import` and `connect` alone, an empty
            `x-cascade-property` says the key fills none: it changes how the call runs, as `import`'s `match`.
            """
            bringing = label.split()[0] in BRINGING
            assert [where for where, value in request_keys(schema, resolver)
                    if not fills(value) and "x-cascade-properties" not in value
                    and not (bringing and value.get("x-cascade-property") == [])] == []

        @pytest.mark.parametrize("label, schema, resolver", ARMS, ids=[label for label, _, _ in ARMS])
        def test_is_an_object(self, label, schema, resolver):
            """is an object

            Each arm states `"type": "object"`, so a validator that checks types strictly compiles it.
            """
            assert schema.get("type") == "object"

        @pytest.mark.parametrize("label, schema, resolver", JSON_ARMS, ids=[label for label, _, _ in JSON_ARMS])
        def test_names_a_path_in_x_cascade_path_and_never_in_x_cascade_property(self, label, schema, resolver):
            """names a path in `x-cascade-path`, and never in `x-cascade-property`

            `draftedByModel`, and `annotate`'s `text`, are each a path, the properties to follow in order, and a key
            names its properties in one of the two keywords, not both.
            """
            taken, _ = keys(schema, resolver)
            paths = {key for key, (value, _) in taken.items() if "x-cascade-path" in value}
            assert {"draftedByModel", *(["text"] if label == "annotate" else [])} <= paths
            assert [key for key in paths if "x-cascade-property" in taken[key][0]] == []

    class TestGivenEveryVerdictArmOfJudge:
        @pytest.mark.parametrize("label, schema, resolver", VERDICT_ARMS, ids=[label for label, _, _ in VERDICT_ARMS])
        def test_fills_only_properties_its_verdicts_shape_constrains(self, label, schema, resolver):
            """fills only properties its verdict's shape constrains

            The verdict is the term its `verdict` key's `x-cascade-value` names; each property its keys fill is on a
            path of a shape of that verdict.
            """
            shaped = {found for shape in verdict_shapes(verdict_of(schema, resolver)) for found in constrained(shape)}
            written = [each for value, _ in keys(schema, resolver)[0].values() for each in fills(value)]
            assert [each for each in written if each not in JSON_LD and term(each) not in shaped] == []

        @pytest.mark.parametrize("label, schema, resolver", VERDICT_ARMS, ids=[label for label, _, _ in VERDICT_ARMS])
        def test_fills_or_has_filled_every_property_its_verdicts_shape_requires(self, label, schema, resolver):
            """fills, or has filled, every property its verdict's shape requires

            A property a shape of the verdict gives an `sh:minCount` of one or more is filled by a key the arm needs or
            listed in `judge`'s `x-cascade-filled` or the arm's own: a key it does not need is not always there to fill
            it.
            """
            taken, needed = keys(schema, resolver)
            written = {term(each) for key, (value, _) in taken.items() if key in needed for each in fills(value)
                       if each not in JSON_LD}
            runtime = {term(each) for each in [*filled("judge"), *schema.get("x-cascade-filled", [])]
                       if each not in JSON_LD}
            assert sorted(required(verdict_of(schema, resolver)) - written - runtime) == []

        @pytest.mark.parametrize("label, schema, resolver", VERDICT_ARMS, ids=[label for label, _, _ in VERDICT_ARMS])
        def test_takes_as_many_members_as_its_verdicts_shape(self, label, schema, resolver):
            """takes as many members as its verdict's shape

            The least members its keys name is the greatest `sh:minCount` the verdict's shape gives `prov:hadMember`,
            and the most the least `sh:maxCount`, or none. An arm that names a warning takes as many as the shape asks of
            every kind it names.
            """
            verdict = verdict_of(schema, resolver)
            assert member_counts(schema, resolver) == (max([*counts(verdict, SH.minCount), *warned(schema, resolver)], default=0),
                                                       min(counts(verdict, SH.maxCount), default=math.inf))

        def test_replaces_only_within_one_family(self):
            """replaces only within one family

            A verdict's `x-cascade-replaces` lists the verdicts whose standing answer, by the same author over the same
            members, its judgment replaces: its own family, itself among them, and every verdict of the family lists
            the same.
            """
            families = {keys(schema, resolver)[0]["verdict"][0]["const"]: schema.get("x-cascade-replaces", [])
                        for _, schema, resolver in VERDICT_ARMS}
            assert [verdict for verdict, family in families.items()
                    if family and (verdict not in family or any(families.get(other) != family for other in family))] == []

    class TestChecksOfTheVerdictsShape:
        """Checks of the check on a verdict's shape · tests/test_api_schemas.py

        `verdict_shapes()` is what the verdict arm tests rest on, so it is held to verdicts whose shapes are known.
        """

        @pytest.mark.parametrize("verdict, found", [
            (CASCADE.Same, {CASCADE.SetVerdictShape}),
            (CASCADE.About, {CASCADE.AboutVerdictShape}),
            (CASCADE.Acknowledged, {CASCADE.AcknowledgedShape}),
            (CASCADE.Erroneous, set()),
        ], ids=["by sh:in", "by sh:hasValue", "under sh:and", "none of its own"])
        def test_finds_the_shapes_whose_first_arm_excludes_the_other_verdicts(self, verdict, found):
            """finds the shapes whose first arm excludes the other verdicts"""
            assert verdict_shapes(verdict) - UNCONDITIONAL == found

    class TestGivenTheApiVersion:
        def test_is_the_latest_pinned_and_pins_the_keys_of_every_call(self):
            """is the latest pinned, and pins the keys of every call

            `api/version.json`'s number is the latest this file pins, and each arm of each call's request, each object
            a key's list holds, the model `draftedByModel` names, each call's answer that wrote and each arm of the
            answers that wrote nothing, takes the keys and needs the ones pinned at it. A key renamed, added, taken away
            or made needed without a new version fails.
            """
            current = {}
            for label, schema, resolver in ARMS:
                current |= key_sets(schema, resolver, label)
            for call in CALLS + BRINGING:
                current |= key_sets(*lookup(uri(call, "written")), f"{call} answer")
            current |= key_sets(*lookup("https://ns.cascadeprotocol.org/api/common.schema.json#/$defs/notWritten"),
                                "notWritten")
            current |= key_sets(*lookup("https://ns.cascadeprotocol.org/api/common.schema.json#/$defs/model"), "model")
            assert (version(), current) == (max(PINNED, key=semantic), pinned(PINNED[version()]))

    class TestGivenABodyOfItsCallsShapeWithOneThingBroken:
        @pytest.mark.parametrize("call, part, value", WHOLE, ids=[
            " ".join([call, part, *([value["saidAt"]] if "saidAt" in value else [])]) for call, part, value in WHOLE])
        def test_takes_it_whole(self, call, part, value):
            """takes it whole

            Each body and answer the broken ones below are made from is of its call's schema.
            """
            assert errors(call, value, part) == []

        @pytest.mark.parametrize("call, value", list(RULE_REFUSED.values()), ids=list(RULE_REFUSED))
        def test_takes_what_only_a_rule_refuses(self, call, value):
            """takes what only a rule refuses

            The pod's `invalid` check comes before its rules, so a body only a rule refuses is of its call's schema: the
            schema leaves a value's form, and a member named twice, to the pod.
            """
            assert errors(call, value) == []

        @pytest.mark.parametrize("call, part, value", list(BROKEN.values()), ids=list(BROKEN))
        def test_fails_its_calls_schema(self, call, part, value):
            """fails its call's schema

            Each request or answer is one of its call's with one thing broken, so the schema must find a fault in it.
            """
            assert errors(call, value, part) != []

    class TestGivenTheRootCrate:
        def test_lists_every_file_of_api(self):
            """lists every file of api/"""
            listed_files = {path for path in crate_entities() if path.startswith("api/")}
            assert {f"api/{path.name}" for path in API.iterdir()} <= listed_files
