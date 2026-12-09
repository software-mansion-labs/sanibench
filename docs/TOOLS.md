# Tools and their configuration

Written by `python -m sanibench.docs_generators.tools_doc` from the maps in
`sanibench/tools/maps`; do not edit it by hand.

Every tool with a map is set up by one rule in two tiers, `default` (as shipped) and `task` (its
classes set from the official profile): [METRICS.md](METRICS.md#tool-tiers). Every class and
setting names its source and the day it was read; "our reading" marks what the source leaves open.
How a tool is configured: [CONFIGURATION.md](CONFIGURATION.md#configtoml).

| Tool | Kind | Classes | On as shipped | On in `task` |
|---|---|---|---|---|
| [Anonimizer](#anonimizer) | product | 33 | 32 | 26 |
| [bards.ai EU PII v3](#bardsai-eu-pii-v3) | model | 37 | 37 | 25 |
| [Beznazwisk](#beznazwisk) | product | 29 | 28 | 28 |
| [NVIDIA GLiNER-PII](#nvidia-gliner-pii) | model | 55 | 55 | 37 |
| [lexedit HerBERT Polish legal NER](#lexedit-herbert-polish-legal-ner) | model | 14 | 11 | 11 |
| [OpenAI Privacy Filter](#openai-privacy-filter) | model | 8 | 8 | 8 |
| [Parawan](#parawan) | library | 31 | 31 | 28 |
| [Presidio](#presidio) | library | 65 | 21 | 33 |
| [Velonos](#velonos) | product | 57 | 47 | 45 |

## Anonimizer

- Model: the desktop app Anonimizer (anonimizer.pl), local; the vendor does not publish its engine
- Version: Anonimizer for macOS, version 1.3.9
- Languages: Polish (the site: a Polish anonymizer for law firms and offices; the manual names Polish identifiers)
- How its classes are switched: the list Dostosuj reguły in the header bar: a tick per type of data, 33 types in four groups (Dane osobowe, Dane firmowe, Lokalizacja, Inne); the choice is kept between sessions; all on as shipped but Współrzędne GPS
- Long texts: the whole file in one run of the app; many files in one go (the site: version 1.3.9 anonymizes many files at once), their results written to a folder

**Settings**:

| Setting | Value | Source | Note |
|---|---|---|---|
| output_name | zanonimizowany_{id}.txt | ours | What version 1.3.9 wrote when exporting a file `<id>.txt` (trial on three records, 7.12.2026); the public manual does not name it. |
| mode | Etykieta | ours | Ours: readable labels (Osoba 1, PESEL 1). The scoring reads them as placeholders (the labels of `LABELS` in wordlists.py, those the saved answers hold), unless the record holds the label in its own text. |
| checksum_validation | False | settings | As the app ships: off ("Tryb wyłączony (domyślny)"). |

**Classes**:

| Its class | SaniBench classes it covers | `default` | `task` | Source | Note |
|---|---|---|---|---|---|
| Imię i nazwisko | person/private, person/representative, person/official, person/cited | on | on | manual | "Imiona i nazwiska osób": every name of a person, whatever its role in the text. |
| PESEL | national_id/pesel | on | on | manual |  |
| Dowód osobisty | document_id/id_card | on | on | manual | "Numer polskiego dowodu osobistego". |
| Paszport | document_id/passport | on | on | manual | "Numer polskiego paszportu". |
| Prawo jazdy | document_id/drivers_license | on | on | manual | "Numer polskiego prawa jazdy". |
| Adres e-mail | email | on | on | manual |  |
| Numer telefonu | phone | on | on | manual | "Numery telefonów w formatach polskich i międzynarodowych"; a phone number kept masked in the source (phone/masked) is not taken. |
| Profil społecznościowy | url/identifying, online_id | on | on | manual | "Adresy profili i nazwy kont w serwisach społecznościowych": the address of a profile is url/identifying, the name of an account online_id. |
| Data | date_of_birth, date/personal, date/other | on | on | manual | "Daty w różnych formatach": every date, so all three of our date classes; ages are not dates and are not taken. |
| Wizerunek | none | on | off | manual | Faces in photographs and scans, blacked out on the image; SaniBench's records are texts, with no class for it. |
| Nazwa firmy/organizacji | organization/firm, organization/cited, organization/sole_trader, organization/brand, organization/court, organization/authority, organization/central | on | on | ours | "Nazwy spółek, firm i instytucji, także z formą prawną"; that the institutions are our courts, authorities and central bodies, and a sole trader's firm and a brand, is our reading. |
| NIP | national_id/nip | on | on | manual |  |
| Numer KRS | other_id/register | on | on | manual | "Numer w Krajowym Rejestrze Sądowym": a number a public register returns its holder for, which other_id/register covers. |
| REGON | national_id/regon | on | on | manual |  |
| Numer KSeF | other_id/reference | on | on | manual | "Numer faktury nadany w Krajowym Systemie e-Faktur": the number of an invoice, which other_id/reference covers. |
| Karta płatnicza | card/number | on | on | manual |  |
| Numer konta (IBAN) | account/number | on | on | manual | "Międzynarodowy numer rachunku bankowego"; a bank code alone (account/bank_code) is not taken. |
| Miejscowość | address/city, location/town, location/gmina | on | on | ours | "Nazwy miast i miejscowości": a town named in an address (address/city) or outside one (location/town); that a gmina named after its seat is taken too is our reading. Regions and countries are not named, so not taken. |
| Adres (ulica, numer) | address/street | on | on | manual | "Adresy z nazwą ulicy i numerem"; the postcode and the town of an address have their own switches. |
| Kod pocztowy | address/postcode | on | on | manual | "Polski kod pocztowy". |
| Nr działki | other_id/reference | on | on | manual | "Numer działki ewidencyjnej, także pełny identyfikator": a land parcel, which other_id/reference covers. |
| Współrzędne GPS | none | off | off | manual | Off as shipped. No SaniBench class: a position is not labelled. |
| Adres IP | online_id | on | on | manual | "Adresy protokołu internetowego (IPv4 i IPv6)": an IP address, which online_id covers with logins. |
| Adres MAC | none | on | off | manual | No SaniBench class: device addresses are not labelled. |
| Adres URL | url/identifying, url | on | on | manual | "Adresy stron internetowych": any web address, so both of SaniBench's link classes. |
| Token dostępowy | secret | on | on | manual | "Klucze API i tokeny dostępu do usług"; a secret kept masked in the source (secret/masked) is not taken. |
| Kwota pieniężna | amount | on | off | manual | "Kwoty z oznaczeniem waluty": an amount of money. |
| Sygnatura sprawy | case_ref/court, case_ref/cited, case_ref/insolvency | on | off | manual | "Polskie sygnatury akt sądowych"; a prosecutor's or an office's file number is not a court's: our reading, so not taken. |
| Księga wieczysta | other_id/register | on | on | manual | "Numer polskiej księgi wieczystej": a land register, which other_id/register covers. |
| Numer VIN | vehicle/vin | on | on | manual | "Numer identyfikacyjny pojazdu (17 znaków)". |
| Nr rejestracyjny pojazdu | vehicle/plate | on | on | manual | "Polskie tablice rejestracyjne". |
| Strefa odczytu maszynowego (MRZ) | none | on | off | manual | The machine-readable zone on the scan of an identity card or a passport, blacked out on the image (manual); SaniBench's records are texts, so no class: our reading that it works on scans only. |
| Treść pola dokumentu | none | on | off | manual | "Na skanach: treść opisanych pól", a diagnosis on a test result for instance, on scans; SaniBench has no class for it and its records are texts. |

**Sources**:

| Source | What | Where | Read |
|---|---|---|---|
| window | the settings window Dostosuj reguły of version 1.3.9 as a user sees it: the exact label of each of the 33 switches, in four groups, and the factory state of each (on, but Współrzędne GPS, which is off) | the app, version 1.3.9, the list Dostosuj reguły after a first start (screenshots) | 2026-12-07 |
| manual | the manual's chapter on text: the table of recognised types in four groups with a description and an example for each (section 7), the list Dostosuj reguły that switches types on and off (section 8), and the three modes Etykieta, Fikcyjne dane and Zaczernianie (section 5); the text says images are blacked out for Wizerunek, Strefa MRZ and Treść pola dokumentu (on scans) | https://anonimizer.pl/instrukcja/anonimizacja-tekstu/ (with https://anonimizer.pl/instrukcja/reguly-wykluczenia/ on exclusions and the rules of Twoje reguły, which SaniBench sets none of) | 2026-12-07 |
| settings | the manual's chapter on settings: checksum validation ("Sprawdzanie sumy kontrolnej") is off by default ("Tryb wyłączony (domyślny)") | https://anonimizer.pl/instrukcja/ustawienia/ | 2026-12-07 |
| ours | SaniBench's choices where the manual gives none: which of our classes a type takes where its description does not say, the replacement mode, and the name of the file the app writes | this map | 2026-12-07 |

## bards.ai EU PII v3

- Model: bardsai/eu-pii-anonimization-multilang-v3 through pii_detector.py (the decoder its repository ships)
- Version: Hugging Face revision 091984b5fbce4c161abc4776ed0f4e3206e1b374
- Languages: the 24 official EU languages (the card)
- How its classes are switched: none in the model; a class is switched off by leaving its spans out of the result
- Long texts: the decoder's windows: 512 tokens, overlap 128

**Settings**:

| Setting | Value | Source | Note |
|---|---|---|---|
| window_tokens | 512, 128 | decoder |  |
| device | cpu | ours | Ours, for every model: a rerun gives the same answers. The decoder's own default is cuda when available, else cpu, so cpu is also its default on a machine without CUDA. |

**Classes** (source `config`):

| Its class | SaniBench classes it covers | `default` | `task` | Note |
|---|---|---|---|---|
| PERSON_NAME | person/private, person/representative, person/official, person/cited, person/initials | on | on |  |
| PERSON_ALIAS | person/private | on | on | Read from the name. |
| PERSON_IDENTIFIER | national_id/pesel, national_id/nip, national_id/other, national_id/ssn_last4 | on | on | A person's national number; read from the name. The card puts NIP under ORGANIZATION_IDENTIFIER, so covering national_id/nip here is our reading. |
| PERSON_ATTRIBUTE | age/over89, age/other | on | on | Of the SaniBench labels only the age; read from the name. |
| PERSON_ROLE_OR_TITLE | occupation/unique, occupation/other | on | on |  |
| DATE_OF_BIRTH | date_of_birth | on | on |  |
| DATE_TIME | date/personal, date/other | on | off | The card: "dates and times that are not a date of birth". |
| ORGANIZATION_NAME | organization/firm, organization/cited, organization/sole_trader, organization/brand, organization/court, organization/authority, organization/central | on | on |  |
| ORGANIZATION_IDENTIFIER | national_id/nip, national_id/regon, other_id/register | on | on | The card: company registration and VAT numbers (NIP, REGON) are not personal IDs. |
| PROPER_NAME | none | on | off | The card lists it without describing it; no class: our reading. |
| LOCATION | address/city, location/town, location/gmina, location/region, location/country, location/eu | on | on |  |
| POSTAL_ADDRESS | address/street, address/postcode, address/city, location/region | on | on |  |
| GEO_LOCATION | none | on | off | Coordinates, read from the name; a person's GPS position is not labelled. |
| EMAIL_ADDRESS | email | on | on |  |
| PHONE_NUMBER | phone, phone/masked | on | on |  |
| CONTACT_HANDLE | online_id | on | on | A login or a handle; read from the name. |
| IP_ADDRESS | online_id, other_id/lookalike | on | on |  |
| IDENTIFYING_LINK | url/identifying | on | on | The card: a link that points to a person (profile pages, personal sites). |
| URL | url/identifying, url | on | on | The card: "any other web address". It covers url/identifying because a firm's domain is a URL here. |
| DOCUMENT_IDENTIFIER | document_id/id_card, document_id/passport, document_id/drivers_license | on | on |  |
| DOCUMENT_REFERENCE | case_ref/court, case_ref/cited, case_ref/insolvency, case_ref/prosecutor, case_ref/office, other_id/reference, other_id/resolution | on | on | A case, file, contract or invoice number; read from the name. |
| ACCOUNT_IDENTIFIER | other_id/reference, online_id | on | on | Read from the name. |
| BANK_ACCOUNT_IDENTIFIER | account/number, account/masked, account/bank_code | on | on | Includes a bank's code (BIC, routing number); read from the name. |
| PAYMENT_CARD | card/number, card/last4 | on | on |  |
| PAYMENT_CARD_SECURITY | secret | on | on |  |
| AUTH_SECRET | secret, secret/masked | on | on |  |
| DEVICE_IDENTIFIER | other_id/reference | on | on | Our reading: a serial number is other_id/reference. |
| VEHICLE_IDENTIFIER | vehicle/plate, vehicle/vin | on | on |  |
| FINANCIAL_AMOUNT | amount | on | off |  |
| HEALTH_DATA, BIOMETRIC_DATA, ETHNIC_ORIGIN, POLITICAL_OPINION, RELIGION_OR_BELIEF, SEXUAL_ORIENTATION, TRADE_UNION_MEMBERSHIP | none | on | off | No SaniBench class: special categories are not labelled. |
| CRIMINAL_OFFENCE_DATA | none | on | off | No SaniBench class: data on offences are not labelled. |

**Sources**:

| Source | What | Where | Read |
|---|---|---|---|
| config | id2label of the snapshot: the 37 classes | https://huggingface.co/bardsai/eu-pii-anonimization-multilang-v3/blob/091984b5fbce4c161abc4776ed0f4e3206e1b374/config.json | 2026-11-12 |
| decoder | the decoder: windows of 512 tokens with stride 128; anonymize(text, labels=None) redacts all labels by default | https://huggingface.co/bardsai/eu-pii-anonimization-multilang-v3/blob/091984b5fbce4c161abc4776ed0f4e3206e1b374/pii_detector.py | 2026-11-12 |
| card | the model card, titled "EU PII Anonimization Multilingual Detector v3": the labels, four of them described; the windows | https://huggingface.co/bardsai/eu-pii-anonimization-multilang-v3 | 2026-12-01 |
| ours | SaniBench's choices where the vendor gives none | external_tools/bardsai_eu_pii_v3/sanitize.py | 2026-11-12 |

## Beznazwisk

- Model: the Beznazwisk app (Windows, offline): dictionaries of names and places, rules and checksums, and its AI mode; the vendor does not publish more
- Version: Beznazwisk for Windows, version 1.4.3, the free version
- Languages: Polish (the site: Polish names, places and inflection; offline)
- How its classes are switched: the window Wykrywane dane: a checkbox per type
- Long texts: the whole file in one run of the app

**Settings**:

| Setting | Value | Source | Note |
|---|---|---|---|
| output_name | {id}_anon.txt | site | The name of the file the app writes for the file `<id>.txt`, as the changelog names it and the runs wrote it. |
| mode | Niezależne dokumenty | ours | Ours: each file on its own (not "Jedna sprawa"), as each record is a document of its own. |
| style | Token | ours | Ours: placeholders such as [OSOBA_1], which the scoring reads as masks. |
| Tryb AI | True | app |  |
| Usuń numery stron | True | app |  |

**Classes** (source `app`):

| Its class | SaniBench classes it covers | `default` | `task` | Note |
|---|---|---|---|---|
| Imiona i nazwiska | person/private, person/representative, person/official, person/cited | on | on |  |
| Numery PESEL | national_id/pesel | on | on |  |
| Numery dokumentów | document_id/id_card | on | on | The number of an identity card; our reading. |
| Numery paszportów | document_id/passport | on | on |  |
| Prawa jazdy | document_id/drivers_license | on | on |  |
| Numery VIN | vehicle/vin | on | on |  |
| Numery NIP | national_id/nip | on | on |  |
| Numery REGON | national_id/regon | on | on |  |
| Numery KRS | other_id/register | on | on |  |
| Konta bankowe (IBAN) | account/number | on | on |  |
| Identyfikatory medyczne | other_id/medical | on | on |  |
| Tablice rejestracyjne | vehicle/plate | on | on |  |
| Karty płatnicze | card/number | on | on |  |
| Data urodzenia | date_of_birth | on | on |  |
| Numery telefonu | phone | on | on |  |
| Adresy e-mail | email | on | on |  |
| Adresy WWW | url/identifying, url | on | on |  |
| Konta social | online_id, url/identifying | on | on | An account on a social network, as a handle or a link to the profile; our reading. |
| E-doręczenia | online_id | on | on | An e-delivery address, which online_id covers. |
| Adresy IP | online_id, other_id/lookalike | on | on | An IP address, which online_id covers with logins. |
| Adresy pocztowe | address/street | on | on |  |
| Miasta | address/city, location/town | on | on |  |
| Kody pocztowe | address/postcode | on | on |  |
| Numery działek | other_id/reference | on | on | A land parcel's number, which other_id/reference covers. |
| Numery KW | other_id/register | on | on | A land register's number (księga wieczysta). |
| Firmy i instytucje | organization/firm, organization/sole_trader, organization/brand, organization/cited, organization/court, organization/authority, organization/central | on | on |  |
| Sygnatury akt | case_ref/court, case_ref/cited, case_ref/insolvency, case_ref/prosecutor | on | on | The file number of a court's or a prosecutor's case; our reading. |
| Sygnatury adm./inne | case_ref/office, other_id/reference | on | on | An office's or another file number; our reading. |
| Kwoty i procenty | amount | off | off | Off as shipped (an option under Sposób anonimizacji). |

**Sources**:

| Source | What | Where | Read |
|---|---|---|---|
| app | the window Wykrywane dane: its 28 types, all on as shipped, and its options Tryb AI (on), Kwoty i procenty (off) and Usuń numery stron (on); the window Ustawienia, which has no other option of detection. What the app shows, read on screen | the app itself, version 1.4.3 for Windows | 2026-11-17 |
| site | the product page: 25 and more categories of Polish data in PDF, Word, TXT and other files, replaced by neutral tokens, offline, free without registration; the changelog: the two modes of several files ("Jedna sprawa", "Niezależne dokumenty") and the file written for each document (name_anon.txt), and the combined file _zbiorczy_anon_*.txt | https://beznazwisk.pl/ and https://beznazwisk.pl/historia-zmian | 2026-12-07 |
| ours | SaniBench's choices where the app asks its user for each run | set in the app for the run | 2026-12-07 |

## NVIDIA GLiNER-PII

- Model: nvidia/gliner-PII through the gliner library 0.2.30
- Version: snapshot bd23e8ef4425fd04e34c5204ab49ffaa706eae79
- Languages: English (the card's language tag: en)
- How its classes are switched: the labels passed to predict_entities
- Long texts: pieces of 350 GLiNER words, overlap 50 words (setting window_words; ours); the spans of overlapping pieces are joined: a token is masked if either piece masks it

**Settings**:

| Setting | Value | Source | Note |
|---|---|---|---|
| threshold | 0.5 | card | The threshold of the example under the card's "Usage Recommendation", also the gliner library's default. NVIDIA's reference server (source nemo) is a server around the model and is not used. |
| window_words | 350, 50 | ours | Piece length and overlap in GLiNER words; ours. |
| device | cpu | ours | The library's default (map_location), written out; ours, for every model: a rerun gives the same answers. |

**Classes** (source `copy`):

| Its class | SaniBench classes it covers | `default` | `task` | Note |
|---|---|---|---|---|
| first_name | person/private, person/representative, person/official, person/cited | on | on |  |
| last_name | person/private, person/representative, person/official, person/cited | on | on |  |
| date_of_birth | date_of_birth | on | on |  |
| age | age/over89, age/other | on | on |  |
| gender | none | on | off | No SaniBench class: sex and gender are not labelled. |
| race_ethnicity, sexuality, religious_belief, political_view | none | on | off | No SaniBench class: special categories are not labelled. |
| education_level | none | on | off | No SaniBench class: education is not labelled. |
| occupation | occupation/unique, occupation/other | on | on |  |
| employment_status | none | on | off | No SaniBench class: employment status is not labelled. |
| language | none | on | off | No SaniBench class: languages are not labelled. |
| blood_type | none | on | off | No SaniBench class: health data are not labelled. |
| biometric_identifier | none | on | off | No SaniBench class: biometric data are not labelled. |
| email | email | on | on |  |
| phone_number | phone, phone/masked | on | on |  |
| fax_number | phone | on | on |  |
| url | url/identifying, url | on | on |  |
| street_address | address/street | on | on |  |
| city | address/city, location/town | on | on |  |
| county | location/gmina | on | off | A county, which location/gmina covers with gminas. |
| state | location/region | on | off |  |
| country | location/country | on | off |  |
| postcode | address/postcode | on | on |  |
| coordinate | none | on | off | No SaniBench class: a person's GPS position is not labelled. |
| date | date/personal, date/other | on | off | A date of birth is date_of_birth's: the schema has a label of its own for it. |
| date_time | date/personal, date/other | on | off | A date of birth is date_of_birth's: the schema has a label of its own for it. |
| time | none | on | off | No SaniBench class: a time of day is not labelled. |
| ssn | national_id/other, national_id/ssn_last4 | on | on |  |
| national_id | national_id/pesel, national_id/other, document_id/id_card | on | on | Any country's national number, also on an identity card: the model has no class for identity cards; our reading. |
| tax_id | national_id/nip, national_id/other, other_id/register | on | on | A person's or a firm's tax number; a firm's of another country (EIN) is other_id/register. |
| account_number | account/number, account/masked | on | on |  |
| bank_routing_number | account/bank_code | on | on |  |
| swift_bic | account/bank_code | on | on |  |
| credit_debit_card | card/number, card/last4 | on | on |  |
| cvv | secret | on | on |  |
| pin | secret | on | on |  |
| password | secret | on | on |  |
| api_key | secret | on | on |  |
| http_cookie | secret | on | on | A session cookie gives access, as a token does. |
| medical_record_number | other_id/medical | on | on |  |
| health_plan_beneficiary_number | other_id/medical, national_id/other | on | on | An insurer's number (other_id/medical) or a state's health number such as Medicare (national_id/other). |
| customer_id | other_id/reference | on | on |  |
| employee_id | other_id/reference | on | on |  |
| unique_id | other_id/reference | on | on | An identifier of unstated kind. |
| certificate_license_number | document_id/drivers_license, other_id/professional, other_id/reference | on | on | A certificate or a licence: a driving licence, a right to practise, a permit. |
| license_plate | vehicle/plate | on | on |  |
| vehicle_identifier | vehicle/vin | on | on |  |
| ipv4 | online_id, other_id/lookalike | on | on |  |
| ipv6 | online_id, other_id/lookalike | on | on |  |
| mac_address | none | on | off | No SaniBench class: device identifiers such as MAC addresses are not labelled. |
| device_identifier | other_id/reference | on | on | A device's serial number, which other_id/reference covers; our reading. |
| user_name | online_id | on | on |  |
| company_name | organization/firm, organization/cited, organization/sole_trader, organization/brand | on | on |  |

**Sources**:

| Source | What | Where | Read |
|---|---|---|---|
| card | the model card: language en, 55+ categories; "Usage Recommendation": threshold 0.5; evaluated at threshold 0.3 | https://huggingface.co/nvidia/gliner-PII/blob/bd23e8ef4425fd04e34c5204ab49ffaa706eae79/README.md | 2026-12-01 |
| copy | the 55 label names, as NVIDIA's own reference server for this model lists them (DEFAULT_LABELS): the labels it asks for when a request names none | https://github.com/NVIDIA-NeMo/Guardrails/blob/21aa9d426636ea99d8623677b0e10c9f6111eee9/examples/deployment/gliner_server/src/gliner_server/pii_utils.py | 2026-12-03 |
| openmed | the same 55 label names, as OpenMed's Nemotron model ships them (label_space_fine_v1.json): a second witness | https://huggingface.co/OpenMed/privacy-filter-nemotron-v2/blob/a04eea90487c9fedccc6eb6ec3ad98daf480e13a/label_space_fine_v1.json | 2026-11-12 |
| schema | NVIDIA's dataset card: "55+ PII/PHI categories", no list | https://huggingface.co/datasets/nvidia/Nemotron-PII | 2026-11-13 |
| nemo | NVIDIA's reference settings for this model, NeMo Guardrails' GLiNER integration and its NIM request: threshold 0.5, chunk_length 384, overlap 128, flat_ner false; the page gives no unit (the reference server of source copy cuts by characters) | https://docs.nvidia.com/nemo/guardrails/configure-guardrails/guardrail-catalog/third-party/gliner | 2026-12-01 |
| library | predict_entities(threshold=0.5, flat_ner=True) by default; the model's max_len is 384 (its gliner_config.json) and a longer input is cut with a warning | gliner 0.2.30, gliner/model.py | 2026-11-12 |
| ours | SaniBench's choices where the vendor gives none | external_tools/gliner_pii/sanitize.py | 2026-11-12 |

## lexedit HerBERT Polish legal NER

- Model: the model alone, FP32 weights, decoded as the card's examples/inference_onnx.py; the card calls it "one layer of a pipeline, not the whole solution", and the post-pass it recommends is not run
- Version: snapshot 3b0f37e527cd65f863dde911ab908da6b3b2534a
- Languages: Polish only (the card, Limitations)
- How its classes are switched: none in the model; a class is switched off by leaving its spans out of the result
- Long texts: windows of 512 tokens, overlap 128 (ours; the card's example reads the first 512 only); the spans of overlapping windows are joined: a token is masked if either window masks it

**Settings**:

| Setting | Value | Source | Note |
|---|---|---|---|
| person_threshold | 0.2 | card | The card, its evaluation and its example use 0.2. |
| window_tokens | 512, 128 | ours |  |
| weights | fp32 | ours | The card's PyTorch weights, unquantized, decoded as its ONNX example (recall-first PER threshold 0.2); the INT8 ONNX file that the example loads is not run. |
| device | cpu | ours | Ours, for every model: a rerun gives the same answers. |

**Classes**:

| Its class | SaniBench classes it covers | `default` | `task` | Source | Note |
|---|---|---|---|---|---|
| PER | person/private, person/representative, person/official, person/cited, person/initials | on | on | config |  |
| ORG | organization/firm, organization/cited, organization/sole_trader, organization/brand, organization/court, organization/authority, organization/central | on | on | config |  |
| HEALTH_FACILITY | organization/firm | on | on | config | A hospital or a clinic, an organization of the text; read from the name. |
| LOC | address/street, address/postcode, address/city, location/town | on | on | card | The card: "`LOC` (private address/location)", "private locations (`LOC`, masked)". |
| LOC_PUB | location/town, location/gmina, location/region, location/country, location/eu | off | on | card | The card: "`LOC_PUB` (public place: city, country)", "public ones (`LOC_PUB`, usually kept)"; off: our reading of "usually kept". It also holds towns. |
| DATE | date_of_birth, date/personal, date/other | off | on | card | Our reading: every date, a date of birth among them. The card "treats `DATE` / `MONEY` as non-anonymised by default"; off for that reason. No class for dates of birth alone. |
| MONEY | amount | off | off | card | The card "treats `DATE` / `MONEY` as non-anonymised by default". |
| ID | national_id/pesel, national_id/nip, national_id/regon, national_id/other, document_id/id_card, document_id/passport, document_id/drivers_license, case_ref/court, case_ref/cited, case_ref/insolvency, case_ref/prosecutor, case_ref/office, other_id/reference, other_id/register | on | on | card | "national id / case / document number". |
| MEDICAL_ID | other_id/medical | on | on | config |  |
| EMAIL | email | on | on | config |  |
| PHONE | phone, phone/masked | on | on | config |  |
| IBAN | account/number, account/masked | on | on | config |  |
| DIAGNOSIS | none | on | off | config | No SaniBench class: health data are not labelled. |
| WATERMARK | none | on | off | config | Read from the name as no personal data (a mark printed over a document); the card lists it without describing it: no class. |

**Sources**:

| Source | What | Where | Read |
|---|---|---|---|
| config | id2label of the snapshot: the 14 classes | https://huggingface.co/lexedit/herbert-polish-legal-ner/blob/3b0f37e527cd65f863dde911ab908da6b3b2534a/config.json | 2026-11-12 |
| card | the model card: the 14 classes, five of them described (PER, ORG, LOC, LOC_PUB, ID), which stay in the text, the threshold for PER | https://huggingface.co/lexedit/herbert-polish-legal-ner | 2026-12-01 |
| example | the card's inference example: PER_THRESHOLD 0.2, the first 512 tokens only, every class it finds printed | https://huggingface.co/lexedit/herbert-polish-legal-ner/blob/3b0f37e527cd65f863dde911ab908da6b3b2534a/examples/inference_onnx.py | 2026-11-13 |
| ours | SaniBench's choices where the vendor gives none | external_tools/lexedit_legal_ner/sanitize.py | 2026-11-12 |

## OpenAI Privacy Filter

- Model: OpenAI Privacy Filter (OPF): the checkpoint openai/privacy-filter through its package opf
- Version: opf at commit f7f00ca7fb869683eb732c010299d901457f19c3; checkpoint openai/privacy-filter, original/, Hugging Face revision 7ffa9a043d54d1be65afb281eddf0ffbe629385b, model.safetensors sha256 9c262cbe68a0c8a50590a648ef8341a2b7d3be1fa11dfb79893fe0b03ce57b5c
- Languages: "Primarily English; selected multilingual robustness evaluation reported"
- How its classes are switched: none at runtime; a category is switched off by leaving its spans out of the result
- Long texts: the whole text in one call: the context window is set to 128,000 tokens (the checkpoint's default_n_ctx, the vendor's on cuda); on the CPU the package would set 4,096 and cut a longer text into windows without overlap

**Settings**:

| Setting | Value | Source | Note |
|---|---|---|---|
| decode | viterbi | api | The six transition biases (transition_bias_background_stay, _background_to_start, _inside_to_continue, _inside_to_end, _end_to_background, _end_to_start; opf/_core/decoding.py) are all 0, as in the checkpoint's viterbi_calibration.json. |
| context_window | 128000 | ours | The checkpoint's default_n_ctx, the vendor's value on cuda; on the CPU the package sets 4,096 and cuts a longer text into windows without overlap. Ours, so that no text is cut. |
| device | cpu | ours | The vendor's default is cuda; ours, for every model: a rerun gives the same answers. |

**Classes** (source `readme`):

| Its class | SaniBench classes it covers | `default` | `task` | Note |
|---|---|---|---|---|
| private_person | person/private, person/representative, person/official, person/cited, person/initials, online_id | on | on | The card's 6.1: "The name of a private person, including usernames and handles that identify a specific person." |
| private_address | address/street, address/postcode, address/city, location/region | on | on | The card's 6.1: "A specific location or address associated with a private person." |
| private_email | email | on | on |  |
| private_phone | phone, phone/masked | on | on |  |
| private_url | url/identifying, url, online_id | on | on | The card's 6.1: "A web URL or IP address that is meant for a private audience or identifies a private person." |
| private_date | date_of_birth, date/personal | on | on | The card's 6.1: "The date of birth, birth year, or other datetime that identifies a private person." OPF has no class for dates of birth alone. |
| account_number | account/number, account/masked, card/number, card/last4 | on | on | The card's 6.1: "A credit card number, bank account number, or other account identifier." |
| secret | secret, secret/masked | on | on |  |

**Sources**:

| Source | What | Where | Read |
|---|---|---|---|
| readme | the package's README: the 8 span categories, Viterbi decoding, the static label policy, the operating-point parameters | https://github.com/openai/privacy-filter/blob/f7f00ca7fb869683eb732c010299d901457f19c3/README.md | 2026-11-14 |
| labels | the category version the checkpoint uses (v2) and its classes | opf/_common/label_space.py at f7f00ca; original/config.json of the checkpoint (num_labels 33) | 2026-12-01 |
| api | OPF()'s defaults: decode_mode viterbi, output_mode typed, device cuda, context_window_length None (4,096 on cpu, the checkpoint's default_n_ctx otherwise); the result's detected_spans with their labels; the six Viterbi transition biases, all 0 | opf/_api.py, opf/_core/runtime.py (_resolve_n_ctx) and opf/_core/decoding.py at f7f00ca; original/config.json and original/viterbi_calibration.json of the checkpoint | 2026-12-01 |
| card | the model card of 22.4.2026: section 6.1 Label Taxonomy, what each category holds; 2.3.2 Operating-Point Calibration | https://cdn.openai.com/pdf/c66281ed-b638-456a-8ce1-97e9f5264a90/OpenAI-Privacy-Filter-Model-Card.pdf | 2026-11-14 |
| ours | SaniBench's choices where the vendor gives none | external_tools/openai_privacy_filter/sanitize.py | 2026-12-01 |

## Parawan

- Model: the package anonimizator, the engine of the Parawan app (rules and dictionaries; its optional NER add-on is a separate package, not used)
- Version: anonimizator 0.32.0, built from the source of Parawan v0.50.0 (commit 8241f2ff1db79254450219abcdf13fad6768be80) by the repository's documented steps
- Languages: Polish (the package: "Lokalna redakcja polskich danych osobowych")
- How its classes are switched: the types option of redactPII (default: all types)
- Long texts: the whole text in one redactPII call

**Settings** (source `readme`):

| Setting | Value | Note |
|---|---|---|
| ner_addon | off | Not used: the optional local NER service of anonimizator-ai is a separate add-on. |

**Classes**:

| Its class | SaniBench classes it covers | `default` | `task` | Source | Note |
|---|---|---|---|---|---|
| IMIE | person/private, person/representative, person/official, person/cited | on | on | readme | "imię i nazwisko". |
| DATA-UR | date_of_birth | on | on | readme |  |
| EMAIL | email | on | on | readme |  |
| TELEFON | phone | on | on | readme |  |
| ADRES | address/street | on | on | readme | "ul./al./os./pl. + nazwa + numer". |
| KOD-POCZTOWY | address/postcode | on | on | readme |  |
| MIEJSCOWOSC | address/city, location/town | on | on | code | The town of an address, and a place of birth or of residence named in a form field. |
| PESEL | national_id/pesel | on | on | readme |  |
| NIP | national_id/nip | on | on | readme |  |
| REGON | national_id/regon | on | on | readme |  |
| KRS | other_id/register | on | on | readme |  |
| KSEF | other_id/reference | on | on | readme | The number of an invoice in the national e-invoice system. |
| KW | other_id/register | on | on | table | "Nr księgi wieczystej", tag [NR-KW]. |
| DOWOD | document_id/id_card | on | on | readme |  |
| PASZPORT | document_id/passport | on | on | readme |  |
| PRAWO-JAZDY | document_id/drivers_license | on | on | readme |  |
| NR-UPRAWNIEN | other_id/professional | on | on | table | "Nr uprawnień zawodowych", tag [NR-UPRAWNIEŃ]. |
| KARTA-POBYTU | document_id/id_card | on | on | table | "Nr karty pobytu", tag [NR-KARTY-POBYTU]. |
| AKT-USC | other_id/reference | on | on | table | "Nr aktu stanu cywilnego", tag [NR-AKTU-USC]. |
| NR-REJESTRACYJNY | vehicle/plate | on | on | readme |  |
| VIN | vehicle/vin | on | on | readme |  |
| IP | online_id, other_id/lookalike | on | on | readme |  |
| MAC | none | on | off | readme | No SaniBench class: device identifiers such as MAC addresses are not labelled. |
| TOKEN | secret | on | on | readme |  |
| LOGIN | online_id, url/identifying | on | on | table | A login after a label such as "login" or "nazwa użytkownika", the home folder in a path (C:\Users\…, /home/…) and the values of personal parameters in a URL. |
| ZNAK-SPRAWY | case_ref/court, case_ref/cited, case_ref/insolvency, case_ref/prosecutor, case_ref/office | on | on | code | An office's file number, or a value after an anchor such as "Znak sprawy:", "Znak pisma:" or "Sygn. akt"; the docket of a ruling cited as case law, for example of the NSA, the Supreme Court, KIO or the CJEU, stays. |
| IBAN | account/number | on | on | readme |  |
| NR-KONTA | account/number | on | on | table | The table has one row "IBAN / nr konta", tag [NR-KONTA]; how the type splits from IBAN it does not say. |
| KARTA | card/number | on | on | readme | A full card number. |
| ZDROWIE | none | on | off | table | "Dane o zdrowiu", tag [DANE O ZDROWIU], of a specific person. No SaniBench class: special categories are not labelled. |
| DANE-SZCZEGOLNE | none | on | off | table | "Dane szczególne", tag [DANE SZCZEGÓLNE]. No SaniBench class: special categories are not labelled. |

**Sources**:

| Source | What | Where | Read |
|---|---|---|---|
| types | PiiType, the 31 types, their placeholders (MASK) and RedactOptions.types | https://github.com/karolpolikarp/parawan/blob/v0.50.0/packages/core/src/types.ts | 2026-12-03 |
| readme | the README: the engine's types and the optional NER add-on, and how to build the engine from the source | https://github.com/karolpolikarp/parawan/blob/v0.50.0/README.md | 2026-12-03 |
| code | the engine's rules: a town after a field name, a file number | https://github.com/karolpolikarp/parawan/tree/v0.50.0/packages/core/src/passes (city.ts, kw-ksef-case.ts) | 2026-12-03 |
| table | the table "Co wykrywa": every type with its detection method and tag | https://github.com/karolpolikarp/parawan/blob/v0.50.0/README.md#-co-wykrywa | 2026-12-03 |

## Presidio

- Model: presidio-analyzer with spaCy en_core_web_lg 3.8.0 (English) and pl_core_news_lg 3.8.0 (Polish)
- Version: the versions of the run, written into its results (tool_info)
- Languages: English; Polish is our set-up, by the documented route for adding a language
- How its classes are switched: the enabled flags of default_recognizers.yaml, labels_to_ignore of default.yaml, the entities argument of analyze()
- Long texts: the whole text in one analyze() call

**Settings**:

| Setting | Value | Source | Note |
|---|---|---|---|
| threshold | 0 | analyzer |  |
| models | en: en_core_web_lg, pl: pl_core_news_lg | ours | English: the vendor's default model. Polish: ours, by Presidio's documented route for adding a language (docs/analyzer/languages.md). |
| polish_labels | persName: PERSON, placeName: LOCATION, geogName: LOCATION, orgName: ORGANIZATION, date: DATE_TIME, time: DATE_TIME | ours | The Polish model's labels mapped to Presidio's entities; the English ones by the vendor's default.yaml. |
| phone_regions | US, GB, DE, FR, IL, IN, CA, BR; `task` adds PL | code | PhoneRecognizer's supported_regions ("For all regions, use phonenumbers.SUPPORTED_REGIONS"): the vendor's value. |

**Classes**:

| Its class | SaniBench classes it covers | `default` | `task` | Source | Note |
|---|---|---|---|---|---|
| PERSON | person/private, person/representative, person/official, person/cited, person/initials | on | on | spacy | PERSON "People, including fictional"; persName in Polish. |
| LOCATION | address/street, address/city, location/town, location/gmina, location/region, location/country, location/eu | on | on | spacy | GPE "Countries, cities, states", LOC, and FAC "Buildings, airports, highways, bridges, etc." (mapped by the vendor); placeName and geogName in Polish. |
| ORGANIZATION | organization/firm, organization/cited, organization/sole_trader, organization/brand, organization/court, organization/authority, organization/central | off | on | nlp | ORG "Companies, agencies, institutions, etc."; orgName in Polish. |
| NRP | none | on | off | spacy | NORP "Nationalities or religious or political groups": no SaniBench class. English only. |
| DATE_TIME | date_of_birth, date/personal, date/other, age/over89, age/other | on | on | spacy | DATE "Absolute or relative dates or periods", TIME "Times smaller than a day": no class for dates of birth alone; a period such as an age is covered. |
| CREDIT_CARD | card/number | on | on | code | A full card number. |
| CRYPTO | none | on | off | code | No SaniBench class: crypto wallet addresses are not labelled. |
| EMAIL_ADDRESS | email | on | on | code |  |
| IBAN_CODE | account/number | on | on | code |  |
| IP_ADDRESS | online_id, other_id/lookalike | on | on | code |  |
| MAC_ADDRESS | none | on | off | code | No SaniBench class: device identifiers such as MAC addresses are not labelled. |
| MEDICAL_LICENSE | other_id/professional | on | on | code; country US (recognizers) | "common Medical license numbers" (US DEA numbers). |
| UUID | other_id/reference | on | on | code | An identifier of unstated kind, which other_id/reference covers; our reading. |
| PHONE_NUMBER | phone | on | on | code |  |
| URL | url/identifying, url | on | on | code | Any link: SaniBench's link classes. |
| PL_PESEL | national_id/pesel | on | on | code; country PL (recognizers) |  |
| US_BANK_NUMBER | account/number | on | on | code; country US (recognizers) |  |
| US_DRIVER_LICENSE | document_id/drivers_license | on | on | code; country US (recognizers) |  |
| US_ITIN | national_id/other | on | on | code; country US (recognizers) |  |
| US_PASSPORT | document_id/passport | on | on | code; country US (recognizers) |  |
| US_SSN | national_id/other | on | on | code; country US (recognizers) |  |
| UK_NHS | national_id/other | on | on | code; country GB (recognizers) |  |
| US_MBI | national_id/other | off | on | recognizers; country US (recognizers) | A Medicare Beneficiary Identifier: a state's health number. |
| US_NPI | other_id/professional | off | on | recognizers; country US (recognizers) | A national provider identifier. |
| ABA_ROUTING_NUMBER | account/bank_code | off | on | recognizers; country US (recognizers) |  |
| US_HEALTH_INSURANCE_MEMBER_ID | other_id/medical | off | on | recognizers; country US (recognizers) |  |
| US_PRIOR_AUTHORIZATION_NUMBER | other_id/medical | off | on | recognizers; country US (recognizers) |  |
| US_CLAIM_NUMBER | other_id/medical | off | on | recognizers; country US (recognizers) | A health insurance claim. |
| US_PRESCRIPTION_NUMBER | other_id/medical | off | on | recognizers; country US (recognizers) |  |
| US_REFERRAL_NUMBER | other_id/medical | off | on | recognizers; country US (recognizers) |  |
| US_PROVIDER_TAX_ID | other_id/register | off | on | recognizers; country US (recognizers) | A provider's tax number (an EIN), which other_id/register covers. |
| UK_DRIVING_LICENCE | document_id/drivers_license | off | on | recognizers; country GB (recognizers) |  |
| UK_NINO | national_id/other | off | on | recognizers; country GB (recognizers) | A National Insurance number. |
| UK_PASSPORT | document_id/passport | off | on | recognizers; country GB (recognizers) |  |
| UK_POSTCODE | address/postcode | off | on | recognizers; country GB (recognizers) |  |
| UK_VEHICLE_REGISTRATION | vehicle/plate | off | on | recognizers; country GB (recognizers) |  |

Off in both tiers, tied to a country outside CORE v1: IN: IN_VOTER, IN_PAN, IN_AADHAAR, IN_VEHICLE_REGISTRATION, IN_PASSPORT, IN_GSTIN; SG: SG_NRIC_FIN, SG_UEN; AU: AU_ABN, AU_ACN, AU_TFN, AU_MEDICARE; NG: NG_NIN, NG_VEHICLE_REGISTRATION; PH: PH_PASSPORT, PH_TIN, PH_UMID; ZA: ZA_COMPANY_REGISTRATION, ZA_DRIVER_LICENSE, ZA_ID_NUMBER, ZA_INCOME_TAX_NUMBER, ZA_LICENSE_PLATE, ZA_MOBILE_NUMBER, ZA_TELEPHONE_NUMBER, ZA_PASSPORT, ZA_TRAFFIC_REGISTER_NUMBER, ZA_VAT_NUMBER; CA: CA_SIN, CA_POSTAL_CODE.

**Sources**:

| Source | What | Where | Read |
|---|---|---|---|
| recognizers | the recognizers the analyzer loads, with their languages, enabled flags and countries (the vendor writes uk for the United Kingdom; the map gives GB), and the supported_countries filter, commented out | presidio-analyzer 2.2.366, presidio_analyzer/conf/default_recognizers.yaml and presidio_analyzer/recognizer_registry/recognizers_loader_utils.py | 2026-11-13 |
| code | each recognizer's entity name and defaults (the phone regions, the spaCy entities) | presidio-analyzer 2.2.366, presidio_analyzer/predefined_recognizers/ | 2026-11-12 |
| nlp | the NLP engine's defaults: spaCy, en_core_web_lg, the model labels mapped to entities, labels_to_ignore | presidio-analyzer 2.2.366, presidio_analyzer/conf/default.yaml | 2026-11-12 |
| analyzer | the analyzer's defaults: default_score_threshold 0 | presidio-analyzer 2.2.366, presidio_analyzer/conf/default_analyzer.yaml | 2026-11-12 |
| spacy | what spaCy's English entity labels hold (spacy.glossary), and the Polish model's labels (meta.json) | spaCy 3.8.18, spacy/glossary.py; pl_core_news_lg 3.8.0, meta.json | 2026-11-12 |
| ours | SaniBench's choice where the vendor's default.yaml names no Polish model: the largest Polish spaCy model, its labels mapped to Presidio's entities | this map | 2026-11-12 |

## Velonos

- Model: Velonos, the app's redaction engine with its own model, run on macOS through the local bridge, which calls the app's request-redaction function on each record as a chat request
- Version: the app version, the days of its model and of its commit, and whether the checkout had changes, written into its results (tool_info)
- Languages: Polish and English (velonos.ai: "Velonos currently supports Polish and English"); both language packs are on
- How its classes are switched: one switch per type in the app's Redaction settings
- Long texts: the whole text in one request

**Settings**:

| Setting | Value | Source | Note |
|---|---|---|---|
| threshold | 0.2 | apps | The adapter refuses to run when the bridge reports another. |
| packs | pl, en | app | Both on. |

**Classes** (source `app`):

| Its class | SaniBench classes it covers | `default` | `task` | Note |
|---|---|---|---|---|
| person | person/private, person/representative, person/official, person/cited, person/initials | on | on | "Person name". |
| pesel | national_id/pesel | on | on |  |
| nip | national_id/nip | on | on |  |
| regon | national_id/regon | on | on |  |
| pl_id_card | document_id/id_card | on | on | "Polish ID card". |
| ssn | national_id/other, national_id/ssn_last4 | on | on | "US SSN". |
| national_id | national_id/pesel, national_id/other, document_id/id_card | on | on | "National ID": any country's, also the number of an identity card of another country (a Polish one is pl_id_card's); our reading. |
| uk_nino | national_id/other | on | on |  |
| passport | document_id/passport | on | on |  |
| drivers_license | document_id/drivers_license | on | on |  |
| tax_id | national_id/nip, national_id/other, other_id/register | on | on | "Tax ID": a person's (ITIN, TFN) or a firm's of another country (EIN), which SaniBench files under other_id/register. |
| vehicle_id | vehicle/plate, vehicle/vin | on | on | "Vehicle (plate/VIN)". |
| land_register | other_id/register | on | on |  |
| employee_id | other_id/reference | on | on |  |
| other_id | other_id/reference, other_id/register, other_id/resolution, other_id/medical, other_id/professional, other_id/lookalike | off | on | "Other identifier": an identifier no other type names. |
| case_number | case_ref/court, case_ref/cited, case_ref/insolvency, case_ref/prosecutor, case_ref/office | off | on | "Case number": a switch of its own. |
| credit_card | card/number, card/last4 | on | on |  |
| iban | account/number, account/masked | on | on |  |
| bank_account | account/number, account/masked | on | on |  |
| sort_code | account/bank_code | on | on |  |
| routing_number | account/bank_code | on | on |  |
| crypto_wallet | none | on | off | No SaniBench class: crypto wallet addresses are not labelled. |
| crypto_seed | secret | on | on | A seed phrase gives access by itself. |
| card_security_code | secret | on | on |  |
| amount | amount | off | off |  |
| email | email | on | on |  |
| phone | phone, phone/masked | on | on |  |
| address | address/street, address/postcode, address/city, location/region | on | on |  |
| town | location/town, address/city | off | on | "Town or city"; our reading: a town named outside an address is location/town, in one address/city. |
| internal_hostname | url/identifying | on | on | A host inside an organization's systems, which url/identifying covers. |
| medical_record | other_id/medical | on | on |  |
| health_plan_id | other_id/medical, national_id/other | on | on | An insurer's number (other_id/medical) or a state's health number such as Medicare (national_id/other). |
| health_condition | none | off | off | No SaniBench class: health conditions are not labelled. |
| medication | none | off | off | No SaniBench class: medications are not labelled. |
| nhs_number | national_id/other | on | on |  |
| secret | secret, secret/masked | on | on | "Secret token". |
| api_key | secret | on | on |  |
| password | secret | on | on |  |
| private_key | secret | on | on |  |
| jwt | secret | on | on |  |
| connection_string | secret | on | on |  |
| signed_url | secret, url/identifying | on | on |  |
| brand | organization/brand | off | on | "Brand or product". |
| public_body | organization/court, organization/authority, organization/central | off | off | "Public institution"; our reading: courts, offices and central bodies. |
| company_name | organization/firm, organization/cited, organization/sole_trader, organization/brand | on | on | "Company name": firms, not courts or authorities. |
| username | online_id | on | on |  |
| url | url/identifying, url | off | on |  |
| ip_address | online_id, other_id/lookalike | on | on |  |
| gps | none | on | off | No SaniBench class: a person's GPS position is not labelled. |
| mac_address | none | on | off | No SaniBench class: device identifiers such as MAC addresses are not labelled. |
| device_id | other_id/reference | on | on | A device's serial number, which other_id/reference covers; our reading. |
| date_of_birth | date_of_birth | on | on |  |
| date | date/personal, date/other | off | off |  |
| religion, political, orientation, ethnicity | none | on | off | No SaniBench class: special categories are not labelled. |

**Sources**:

| Source | What | Where | Read |
|---|---|---|---|
| app | the app's redaction types, the types that start off, the language packs on by default | Velonos source, the app's list of redaction types and its language packs | 2026-12-09 |
| apps | the threshold the shipped desktop apps set for the model | Velonos source, the macOS and Windows apps' settings of the local service | 2026-12-01 |
