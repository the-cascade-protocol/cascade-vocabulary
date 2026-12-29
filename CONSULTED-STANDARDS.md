# Consulted standards

These are the standards we look to before we decide anything ourselves. Each is a lot of careful work by people who know their field, and most of what we need has already been argued in one of them. We take what we can from them, but we don't promise to follow any of them to the letter: they sometimes disagree with each other, and sometimes a patient's record is better served another way. When that happens, [PRINCIPLES.md](PRINCIPLES.md) decides, and the term's comment says what we did and why.

## Health records
- **FHIR R4.** The version of HL7's FHIR that US certified health IT must offer, so it is what patient portals actually send.
- **US Core.** The US profile of FHIR that certification requires; it says which elements a US system must fill and what they mean here.
- **FHIR R5.** The newer version; it names some things R4 cannot say, such as when a prescription's status changed, and R4 systems can send them as extensions.
- **C-CDA.** The document format US systems exchange visit summaries and records in, so most downloaded records arrive as one.
- **C-CDA on FHIR.** HL7's own mapping between C-CDA and FHIR, worked out by people who maintain both, so when we ask what a C-CDA element means, someone has already argued it.
- **CumulativeMedicationDuration (eCQM).** The method quality measures agree on for how long a supply of medicine lasts.

## Codes
- **LOINC.** The universal codes for lab tests and clinical observations.
- **SNOMED CT.** The clinical terms most systems code problems, findings and allergies in.
- **RxNorm.** The US national library's normalized names for medicines.
- **UCUM.** Units written so a computer can't misread them.
- **CVX.** CDC's codes for vaccines.
- **ICD-10-CM.** US diagnosis codes; often the only code a problem has.
- **HL7 Terminology.** HL7's shared code systems for things like statuses and roles.

[cascade-reference-tables](https://github.com/the-cascade-protocol/cascade-reference-tables) says which of these may be published and how.

## The web of data
- **RDF and SHACL.** W3C's standards for writing facts as plain files and checking their shape, so anyone's tools can read a pod.
- **PROV-O and PAV.** W3C's and the research community's terms for who made something, from what and when.
- **DCMI terms, FOAF and vCard.** Widely used words for documents, people and contact details.
- **OBO Relations Ontology.** The biomedical ontology community's shared relations between things.
