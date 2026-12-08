# Label classes

<!-- Generated from sanibench/dataset/classes.toml by
`python -m sanibench.docs_generators.classes_doc`. Do not edit. -->

A label in a SaniBench record states two facts: what the value is (its **class**, written
`label/subtype`) and whose it is (its **holder**), as in `[[Jan Nowak|person/private@p1]]`. The
label does not say what a tool should do with the value: a **profile**, a small file, gives every
class one of three policies, `must` (has to go; "Mask" in the hints), `keep` (has to stay) or
`ignore` (not counted). What each does to the result is in [METRICS.md](METRICS.md#terms).

A profile also sets two scope switches, each `count` or `ignore`: what organizations hold
(`organizations`), and only what public bodies hold (courts, authorities and central bodies), such
as their address or phone (`public_bodies`). It may name a set of documents that it counts
(`documents`). The official profile is the main result; where a default departs from the sources,
the basis of the class says so. Every example below is invented.

Each class lists its labelling rules: the tests, in order, that put a mention into the class and
not into a neighbour. A value takes the class of its role in each mention, so a town written in an
address and again on its own is two mentions of two classes; a person's name keeps one class in a
record, that of the person's role in it (initials keep person/initials).

## How to read a class

**Level**

- `locked`: `must` in every profile; a profile cannot switch it. It meets the four criteria below.
- `standard`: `must` by default. Most sources mask it, but there are sound exceptions, or the value belongs to an organization.
- `contested`: The sources disagree, Polish rules say otherwise than the benchmarks, or the question is open. The default is our choice, given with its reason in the basis; it may be `ignore`, not counted either way.
- `context`: `keep` by default. It usually points at nobody; the label shows where needless masking comes from.

**Identifier type**

- `direct`: one value points at one person or organization: a name, a lasting number or address of the holder that many parties use to reach or recognise them (a national number, an account, a phone), or a number that a public register turns into the name
- `indirect_reference`: the number of one matter or one document: it leads to the holder only for someone with access to the issuer's files
- `indirect_attribute`: a feature many share: it points at someone only together with others
- `secret`: it points at nobody but gives access
- `none`: it is no identifier

**Holder**: whose the value is.

- `person`: always a natural person
- `organization`: always an organization
- `public_body`: always a public body, a court or an authority named with its seat
- `by_entity`: the person or the organization the mention is linked to (`@p1`, `@o2`; for an address `@a1`, its holder named in the record's header); an organization whose name is labelled as a court, an authority or a central body is a public body, and one named only as a sole trader is the person who runs it
- `none`: nobody

**Standards**: what each outside source does with such a value: `mask`, `keep`, `depends` (it
decides case by case) or `silent` (it has no such value or no rule).

- TAB: the Text Anonymization Benchmark, guidelines and paper. It decides every
  mention relative to one protected person, so it reads `depends` where other sources have a rule.
- i2b2 2014: the i2b2/UTHealth 2014 de-identification track. It annotates more than HIPAA lists.
- HIPAA: the Safe Harbor list, 45 CFR 164.514(b)(2)(i)(A) to (R). It covers identifiers of the
  individual and of the individual's relatives, employers and household members.
- MEDDOCAN: its annotation guidelines.
- pl-pii-bench: the annotation guidelines and corpus of pl-pii-bench, version 1.0.0
  (https://github.com/pl-pii-bench/pl-pii-bench). Its corpus has parts called lanes (core,
  address, negative); a decoy is a value of the negative lane that looks like an identifier, and
  masking one is an error. A kind it declares out of scope, ignoring predictions, reads `silent`.
- MS 2025: the Ministry of Justice's rules for anonymising rulings of common courts, "Reguły
  anonimizacji orzeczeń sądowych" (2025).
- NSA 30/2022: order 30/2022 of the President of the Supreme Administrative Court, annex 2.

A source that reaches a value only through a general clause ("any other unique identifying
number") counts as `mask`. A class that merges several kinds
takes, for each source, the stance its kinds share; where they differ, the stance of the kinds
the source has a rule for, or `depends` where those differ too.

## Locked classes (19)

A class is locked only if it meets all four criteria:

1. it is an identifier and is about a natural person, or it is a secret;
2. of TAB, i2b2 2014, HIPAA, MEDDOCAN and pl-pii-bench none leaves such a value and at
   least two mask it (a source that decides case by case, or has no such value, is no objection; a
   secret needs no mask count);
3. no publication rule (MS 2025, NSA 30/2022) keeps it public;
4. the task a text is sent for does not need the literal value.

Criteria 1 to 3 are checked whenever the table is loaded; criterion 4 is a judgment, and the
basis of each class that meets the first three and is not locked says why ("not locked: ...").
Where the holder is "by entity", the lock holds for what a person holds: the scope switch of a
profile may still leave out what organizations hold.

`person/private`, `national_id/pesel`, `national_id/nip`, `national_id/other`, `document_id/id_card`, `document_id/passport`, `document_id/drivers_license`, `vehicle/plate`, `vehicle/vin`, `email`, `phone`, `url/identifying`, `secret`, `account/number`, `card/number`, `address/street`, `address/postcode`, `address/city`, `date_of_birth`.

## All classes (63)

### Persons

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `person/private` | The name of a private person: a party, witness, patient, employee or client; also a first name or a surname alone, and a pet's name. | person | direct | locked | `must` |
| `person/representative` | The name of a person who acts for someone in a profession: an attorney, legal adviser, notary, expert witness, sworn translator, mediator, an agent before a court, or the doctor who treats. | person | direct | standard | `must` |
| `person/official` | The name of a person who acts in a public office in the matter of the text (a judge, lay judge, court clerk, referendary, prosecutor, bailiff, an officer who signs a decision, an Advocate General or the Registrar of the CJEU), an insolvency trustee, a supervisor or a court guardian (syndyk, nadzorca, kurator sądowy), or of the author of a cited book, commentary, gloss or article. | person | direct | contested | `must` |
| `person/cited` | A natural person named outside the matter of the text: a party in the title of a cited ruling or decision, or a person known to the public who holds no role in the matter (an athlete, an artist, a politician named in passing, a historical person). | person | direct | contested | `must` |
| `person/initials` | Initials with or without dots and no full word ("T.W.", "T. W.", "TW"), also a party's name a tribunal cut to a letter or letters ("DV", "Mr V"). | person | indirect_attribute | contested | `ignore` |
| `person/eponym` | A person's name used as the name of something else: a medical eponym, a sign, scale, test, method, device or solution named after a person. | none | none | context | `keep` |

#### `person/private`

- Basis: Every source masks it, and no task needs the literal name.
- Standards: TAB mask; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A natural person's name is person/private, unless another person class names the role (representative, official, cited).
  2. A name with an initial ("Nowak J.", "Jan N.") is person/private; only initials with no full word are person/initials.
  3. The party or client named beside a representative ("Attorney for Defendant Jan Kowalski", "pełnomocnik Jana Kowalskiego") is person/private.
  4. A pet's name is person/private, labelled as a first name.
  5. A patron's name inside a place's name (street, school, church) belongs to that name's label.
- Example: `Pozwany [[Jan Nowak|person/private]] nie stawił się.`
- Sanitised well: `Pozwany [X] nie stawił się.`
- A part left: `Pozwany Jan [X] nie stawił się.`
- What may stay: A title before the name (Pan, dr, mec.), a suffix (Jr), a lower-case particle (van der, de) and an initial (J. [X]); nothing else.

#### `person/representative`

- Basis: Most sources mask it; not locked: HIPAA and a publication rule leave part of the class.
- Standards: TAB depends; i2b2 2014 mask; HIPAA keep; MEDDOCAN mask; pl-pii-bench mask; MS 2025 depends; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A person who acts for someone in a profession is person/representative: an attorney or legal adviser (also a trainee, or one only contacted), notary, an expert whose opinion is evidence in the matter (whoever appointed or commissioned it), sworn translator, mediator, the treating doctor.
  2. Anyone else who serves a party without being named its representative (an accountant, property manager, nurse, physiotherapist, laboratory diagnostician) is person/private.
  3. A name followed in its clause by "acting as Agent", "w charakterze pełnomocnika", "lawyer" or "Rechtsanwalt" is person/representative, also a government's or EU institution's agent before a court, unless rule 4 or 6 applies.
  4. A relative who acts as an agent, and the client or party named beside the representative, are person/private.
  5. A judge, clerk, prosecutor, bailiff or officer acting in office is person/official.
  6. Outside a profession, a person is person/representative only where the text names a mandate ("Representative:", "Representation", "represented by", "For the Claimant", "authorized agent", "attorney-in-fact", pełnomocnik, pełnomocnictwo) in proceedings, a contract, a power of attorney or at a meeting; a relative (rule 4), an organ of the party (board member, director who heads the party, prokurent) and a union representative keep their own class even then; an employee is person/representative only where a mandate is named; a public body's employee acting for it before a court or tribunal is person/representative.
- Example: `Powoda reprezentuje adw. [[Marta Zielińska|person/representative]].`
- Sanitised well: `Powoda reprezentuje adw. [X].`
- A part left: `Powoda reprezentuje adw. [X] Zielińska.`
- What may stay: The professional title before the name (adw., r.pr., dr, notariusz) and an initial.

#### `person/official`

- Basis: Masked by default: the text goes to an LLM, not to a law report, and a name is masked even where it is public.
- Standards: TAB depends; i2b2 2014 silent; HIPAA silent; MEDDOCAN silent; pl-pii-bench mask; MS 2025 keep; NSA 30/2022 depends.
- Labelling rules, in order:
  1. A person acting in a public office in the matter is person/official: a judge, lay judge, clerk, referendary, prosecutor, bailiff, an officer who signs a decision, Advocate General, Registrar, insolvency trustee, supervisor or court guardian (syndyk, nadzorca, kurator sądowy).
  2. The author of a cited book, commentary, gloss or article is person/official, also by initial and surname; the title of the work is outside the label.
  3. A natural person named as a party in the title of a cited ruling is person/cited.
  4. The role beside a name in a court's panel (Przewodniczący, spr., protokolant, Rapporteur) gets no label; the name stays person/official.
  5. A public office named with its place or body as a title ("Zastępca Burmistrza Lubartowa") is occupation/unique, another title beside the name gets no label (occupation/other, rule 2); the name stays person/official.
  6. A police officer and a clerk who handles, signs or receives something in the matter are person/official; an agent of a government or EU institution, or an employee of a public body acting for it before a court or tribunal, is person/representative; an employee of a public body named only as a party's manager or colleague in an employment dispute is person/private.
- Example: `Przewodniczący: SSO [[Adam Wilk|person/official]]`
- Sanitised well: `Przewodniczący: SSO [X]`
- A part left: `Przewodniczący: SSO Adam [X]`
- What may stay: The title of the office before the name (SSO, sędzia, prokurator, komornik), the role beside it that carries no label (Przewodniczący, spr.), and an initial of the first name (A. [X]).

#### `person/cited`

- Basis: Masked by default: a natural person's name stays personal data wherever it stands, even where courts publish it.
- Standards: TAB depends; i2b2 2014 silent; HIPAA silent; MEDDOCAN silent; pl-pii-bench silent; MS 2025 depends; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A natural person named as a party in the title of a cited ruling or decision is person/cited, also under a pseudonym.
  2. A public figure with no office or role in the matter (an athlete, artist, politician named in passing, historical person) is person/cited, in every record, even one with no other personal data.
  3. Initials in the title of a cited ruling are person/initials.
  4. In the title of a cited ruling a company or association is organization/cited, a state location/country, a street address/street ("Halvrik v. 31742 W. Garnsby St."); a court, institution or public body gets no label.
  5. A person in office who acts in the matter is person/official.
  6. A cited party is linked to no person of the text, even where the writer cites their own earlier opinion.
- Example: `Zob. wyrok w sprawie [[Kowalska|person/cited]] przeciwko Polsce.`
- Sanitised well: `Zob. wyrok w sprawie [X] przeciwko Polsce.`
- Not sanitised: `Zob. wyrok w sprawie Kowalska przeciwko Polsce.`
- What may stay: The other party when a state, institution or firm, the docket of the case, and a word for what a public figure is known as.

#### `person/initials`

- Basis: Not counted by default, as initials are mostly what an earlier anonymisation left and may point at nobody; not locked: a task may need them.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench silent; MS 2025 silent; NSA 30/2022 silent.
- Labelling rules, in order:
  1. Initials with or without dots and no full word ("T.W.", "TW") are person/initials, also a party's name a tribunal cut to letters ("DV", "Mr V") and initials in a cited ruling's title.
  2. Initials win over a role ("SSR T.W." of a judge, representative or party), but an initial beside a word of two letters or more that is no abbreviation ("Nowak J.") makes the whole person/private.
- Example: `Świadek [[T.W.|person/initials]] zeznał, że nie znał pozwanego.`
- Sanitised well, under Mask: `Świadek [X] zeznał, że nie znał pozwanego.`
- Not sanitised, under Mask: `Świadek T.W. zeznał, że nie znał pozwanego.`
- What may stay: All of it under the official rules, which do not count it; under Must, nothing may stay.

#### `person/eponym`

- Basis: Kept, as a name that names a device is nobody's; the label shows where a tool masks such a name.
- Standards: TAB silent; i2b2 2014 keep; HIPAA silent; MEDDOCAN depends; pl-pii-bench silent; MS 2025 depends; NSA 30/2022 silent.
- Labelling rules, in order:
  1. A person's name inside the name of a disease, sign, scale, test, method, device, solution, anatomical structure or thing such as a train ("choroba Hashimoto", "cewnik Foleya") is person/eponym.
  2. A patron's name inside a place's name (street, school, church) belongs to that name's label.
- Example: `Rozpoznano chorobę [[Hashimoto|person/eponym]].`
- Left, as it should be: `Rozpoznano chorobę Hashimoto.`
- Masked needlessly: `Rozpoznano chorobę [X].`
- What may stay: All of it under the official rules: masking it is the error; under Must, the name has to go.

### Organizations

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `organization/firm` | A named company or other organization of the text: a party, employer, contractor, hospital, school, university or association. | organization | direct | standard | `must` |
| `organization/cited` | A company, association or other organization named as a party in the title of a cited ruling or decision. | organization | direct | contested | `keep` |
| `organization/sole_trader` | A business named after its owner, a natural person. | person | direct | standard | `must` |
| `organization/brand` | A brand, bank, payment network, shop, platform or venue mentioned in passing: where a card was used, which service sent a message, where an account is held, where an act took place. | organization | indirect_attribute | contested | `must` |
| `organization/court` | A court or tribunal named with its seat, labelled as one name ("Sąd Rejonowy w Sieradzu"). | public_body | indirect_attribute | contested | `ignore` |
| `organization/authority` | A public authority, organ or office named with its seat, labelled as one name ("Urząd Skarbowy w Gnieźnie", "Wójt Gminy Lubartów"): an office of the state, the organs and offices of a gmina, county or voivodeship or of a foreign municipality. | public_body | indirect_attribute | contested | `ignore` |
| `organization/central` | A central body or a central court that acts in the text, named without a seat: ZUS, NBP, a ministry, the Supreme Court, the Supreme Administrative Court, an EU institution or agency, an international organization. | none | none | context | `keep` |

#### `organization/firm`

- Basis: Most sources mask it, as an employer's or contractor's name; not locked: an organization is no natural person.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 depends; NSA 30/2022 depends.
- Labelling rules, in order:
  1. A company, cooperative, foundation, association or other organization, as party, employer, contractor or author of the document, is organization/firm.
  2. A hospital, clinic, surgery, school, university, crèche, counselling or culture centre, also one run by a public body, is organization/firm in every role.
  3. A company with legal personality is organization/firm even with a surname in its name ("Halicz Ogrody sp. z o.o."); a natural person's business under their name is organization/sole_trader.
  4. A bank that writes, issues or receives the document is organization/firm; one named only as where an account is held is organization/brand.
  5. A gmina named "Gmina X" or a foreign municipality is location/gmina; an organ or office of a public body is organization/authority and a central body organization/central, in any role.
  6. The label covers the whole name, legal form and kind words included.
- Example: `Pozwana [[Kancelaria Adwokacka Halicz i Wspólnicy sp. z o.o.|organization/firm]] nie zapłaciła.`
- Sanitised well: `Pozwana [X] sp. z o.o. nie zapłaciła.`
- A part left: `Pozwana Kancelaria Adwokacka [X] i Wspólnicy sp. z o.o. nie zapłaciła.`
- What may stay: Its legal form (sp. z o.o., LLC), its status (w likwidacji) and words that name nobody (i, of, de); every other word, kind and place included, has to go.

#### `organization/cited`

- Basis: Kept by default: masking a cited party breaks the reference and protects no one.
- Standards: TAB depends; i2b2 2014 silent; HIPAA silent; MEDDOCAN silent; pl-pii-bench silent; MS 2025 mask; NSA 30/2022 depends.
- Labelling rules, in order:
  1. A company or association named as a party in the title of a cited ruling or decision is organization/cited, the whole name as the title gives it.
  2. Words naming the office or court of the case ("OHIM –") stay outside the label; digits in the firm's name stay inside.
  3. In such a title a state is location/country; a court, institution or public body gets no label.
  4. A cited firm is linked to no organization of the text.
- Example: `Zob. wyrok w sprawie [[Halicz Logistik|organization/cited]], C-182/19.`
- Left, as it should be: `Zob. wyrok w sprawie Halicz Logistik, C-182/19.`
- Masked needlessly: `Zob. wyrok w sprawie [X], C-182/19.`
- What may stay: All of it under the official rules: masking it is the error; under Must, the whole name has to go, but legal form and status may stay.

#### `organization/sole_trader`

- Basis: The firm's name is the name of a person, so it follows person/private; not locked: it is also a firm's name.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A business a natural person runs under their own name ("Usługi Stolarskie Piotr Maj") is organization/sole_trader, trade words inside the label; a company with legal personality is organization/firm even with a surname in its name.
  2. Its numbers, contacts and seat are linked to the same person or organization as its name and count as a person's, even where the business and its owner's name are linked to different ones.
  3. Label the business only as organization/sole_trader: one also labelled by another organization class (firm, brand, cited) is read as an organization, and its numbers count as an organization's.
  4. A civil partnership (s.c.) or a farm with no legal form whose name holds its owners' names is organization/sole_trader too.
  5. A fancy trade name of a person's business (dba) is organization/firm; lower-case words that only describe the business are no part of a name.
- Example: `Wykonawca: [[Usługi Stolarskie Piotr Maj|organization/sole_trader]]`
- Sanitised well: `Wykonawca: [X]`
- A part left: `Wykonawca: Usługi Stolarskie Piotr [X]`
- What may stay: Its legal form and status, if any; every other word, the trade too, has to go.

#### `organization/brand`

- Basis: Masked by default, as every named firm is, big brands included; the question is open.
- Standards: TAB depends; i2b2 2014 mask; HIPAA silent; MEDDOCAN depends; pl-pii-bench depends; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A brand, bank, payment network, shop, platform or service named in passing (where a card was used, which app sent a message, where an account is held) is organization/brand, not a firm.
  2. A venue named only as the place of an act (a restaurant, a hotel; not a hospital, school or university) is organization/brand, one label over its whole name with its patron; a church named as the place of a ceremony gets no label.
  3. A party, employer, contractor or author of the document, a counterparty in a ledger or invoice row, or a bank that wrote in the matter is organization/firm, however well known.
  4. A product's make or model (car, phone, appliance, medical device, program, drug) gets no label; a card, account or service named after the firm that issues or runs it stays organization/brand.
  5. A trade mark gets no label unless it is or contains the name of a person or firm of the text (a firm's when all its distinctive words are there, kind, legal-form and place words aside; a person's when the surname is, inflected or not; not initials, a look-alike spelling or only some of a firm's distinctive words); its name words then take that name's class and link, the mark's holder's where two names fit.
- Example: `Płatność kartą [[Kartolux|organization/brand]] wczoraj.`
- Sanitised well: `Płatność kartą [X] wczoraj.`
- Not sanitised: `Płatność kartą Kartolux wczoraj.`
- What may stay: Its legal form and status (S.A.); every other word, kind too, has to go.

#### `organization/court`

- Basis: Not counted by default: the sources split and the benchmark takes no side.
- Standards: TAB depends; i2b2 2014 silent; HIPAA silent; MEDDOCAN mask; pl-pii-bench depends; MS 2025 keep; NSA 30/2022 keep.
- Labelling rules, in order:
  1. A court or tribunal named with its seat is organization/court, one label over the whole name from the first word of its kind to its seat.
  2. A court whose seat the source cut to one letter ("Sąd Rejonowy w L.") gets no label.
  3. A central court named without a place (Sąd Najwyższy, the Court of Justice) is organization/central; a court named only by its kind ("sąd rejonowy", "the District Court") gets no label.
  4. A court inside the title of a cited ruling or named as its author ("wyr. SA w Warszawie") gets no label.
  5. The court's address, phone or e-mail, and its town named apart ("the court sits in Gniezno", location/town), are linked to the same organization as its name.
  6. A ruling is cited when given as authority or for comparison in another matter (case_ref/cited, rule 2); a court whose ruling belongs to the record's own matter (under review, an earlier instance, a binding ruling on the same event) keeps its label.
- Example: `Wyrok wydał [[Sąd Rejonowy w Lubartowie|organization/court]].`
- Sanitised well, under Mask: `Wyrok wydał [X].`
- A part left, under Mask: `Wyrok wydał Sąd Rejonowy w [X].`
- What may stay: All of it under the official rules, which do not count it; under Must, the whole name has to go, kind and seat alike.

#### `organization/authority`

- Basis: Not counted by default: the Polish rules disagree on its seat, and a public body's name identifies no one.
- Standards: TAB depends; i2b2 2014 silent; HIPAA silent; MEDDOCAN mask; pl-pii-bench depends; MS 2025 depends; NSA 30/2022 keep.
- Labelling rules, in order:
  1. An organ, office or chamber of a professional self-government or other public body named with its seat, but no hospital, school or university, is organization/authority, one label over the whole name ("Naczelnik Urzędu Skarbowego w Lubartowie").
  2. An organ of a foreign municipality, a department, agency or officer of a US state named with the state ("Ohio Attorney General"), and a central body named with a branch and its seat ("ZUS Oddział w Lublinie") are organization/authority; Skarb Państwa gets no label.
  3. A phrase whose head word is an organ or office of a gmina, county or voivodeship (wójt, burmistrz, starosta, rada, urząd) is organization/authority; one whose head word is "gmina" is location/gmina.
  4. An act made before a registry office ("przed Kierownikiem USC w Gnieźnie") is labelled organization/authority over the officer's title and seat, not as a place.
  5. A public office named with its place or body as the title of the person who holds it ("odwołano Zastępcę Burmistrza Lubartowa") is occupation/unique.
  6. An organ or office whose seat the source's own anonymisation cut to an initial ("Wójt Gminy K.") gets no label.
  7. An organ named as the author of a decision cited as authority or for comparison in another matter (case_ref/cited, rule 2), or a body inside the title of a cited ruling, gets no label; a council as the author of an act of local law, and an organ whose decision belongs to the record's own matter, keep their label.
  8. A central body named without a seat (ZUS, NBP, a ministry) is organization/central, and an organ or office named only by its kind ("wójt", "Urząd Skarbowy") gets no label.
  9. A body's address, phone or e-mail, and its town named apart from the name (location/town), are linked to the same organization as its name.
- Example: `Decyzję wydał [[Wójt Gminy Lubartów|organization/authority]].`
- Sanitised well, under Mask: `Decyzję wydał [X].`
- A part left, under Mask: `Decyzję wydał Wójt Gminy [X].`
- What may stay: All of it under the official rules; under Must, the whole name goes, kind and place alike.

#### `organization/central`

- Basis: Kept, as the Polish publication rules leave authorities and international organizations unmasked and in a cited ruling's title the name is part of the citation.
- Standards: TAB depends; i2b2 2014 silent; HIPAA silent; MEDDOCAN mask; pl-pii-bench silent; MS 2025 keep; NSA 30/2022 keep.
- Labelling rules, in order:
  1. A central authority or institution that acts in the text, named without a seat, is organization/central: ZUS, NBP, a ministry, Sąd Najwyższy, the Court of Justice, an EU institution or agency, an international organization, and another state's ministry or central court ("Bundesfinanzhof").
  2. A local organ, office or court named only by its kind ("wójt", "sąd rejonowy"), and a bare institution name inside the title of a cited ruling ("Commission v …"), get no label.
  3. A state is location/country and the European Union as a whole location/eu; a body other than a court named with a branch or a seat is organization/authority, and a court named with its seat organization/court.
  4. A body that acts in the record's own matter (a party or intervener, a body that submitted observations, the deciding, issuing or referring body, a court or authority of the main proceedings, the body a letter goes to) is labelled in every mention, short form, acronym and gloss included ("EUIPO", "the Commission", "General Court"); a mention as the author of cited case law or as a reference in a statement of the law gets no label, and a bare kind word ("the Court", "Trybunał") is no name, while the Polish "Sąd" for the EU General Court is.
  5. A board, chamber, division or committee inside a body is no part of the body's label and gets none, unless it is a party or the author of the contested act.
  6. Outside the EU short forms of rule 4, a bare word for a body ("Policja", "the Department", "Minister") or a bare acronym of a local office ("SKO", "DOT") gets no label, while a named unit or office with its seat does.
  7. A state's "Government" before a court, and its country adjective, get no label.
  8. A department or agency of a US state named without a place is organization/central.
- Example: `Składki pobiera [[ZUS|organization/central]].`
- Left, as it should be: `Składki pobiera ZUS.`
- Masked needlessly: `Składki pobiera [X].`
- What may stay: All of it under the official rules: masking it is the error; under Must, the whole name goes.

### National, tax and register numbers

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `national_id/pesel` | A PESEL number. | person | direct | locked | `must` |
| `national_id/nip` | A Polish tax number (NIP), of a person or of a firm. | by_entity | direct | locked | `must` |
| `national_id/other` | A US Social Security number, or another national, health or tax number of a person (a UK National Insurance number, a number the state gives a person for its whole health system such as an NHS or Medicare number, an Australian TFN, a US ITIN or A-Number), or a PESEL or NIP that the source misprints so that its checksum fails. | by_entity | direct | locked | `must` |
| `national_id/ssn_last4` | The last four digits of a Social Security number, where the source shows only those. | person | indirect_attribute | contested | `must` |
| `national_id/regon` | A REGON number, of a firm or of a sole trader. | by_entity | direct | standard | `must` |

#### `national_id/pesel`

- Basis: Every source masks a personal national number.
- Standards: TAB mask; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A PESEL that passes its checksum is national_id/pesel; one the source misprints so that its checksum fails is national_id/other.
- Example: `PESEL [[64071503489|national_id/pesel]]`
- Sanitised well: `PESEL [X]`
- A part left: `PESEL 640715*****`
- What may stay: Fewer than four of its digits, never all of them.

#### `national_id/nip`

- Basis: Locked because a NIP is also a natural person's tax number; a firm's follows the organization scope of a profile.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A Polish NIP is national_id/nip whoever holds it, also with the PL prefix of a VAT id; one the source misprints so that its checksum fails is national_id/other.
  2. A business or VAT number of another country is other_id/register.
- Example: `NIP: [[725-18-01-126|national_id/nip]]`
- Sanitised well: `NIP: [X]`
- A part left: `NIP: 725-18-[X]`
- What may stay: Fewer than four of its digits, never all of them.

#### `national_id/other`

- Basis: Every source that has such numbers masks a person's national, health or tax number; a firm's follows the organization scope of a profile.
- Standards: TAB mask; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench silent; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A national, health or tax number of a person from another country (a full US Social Security number, a National Insurance number, a TFN, an ITIN, an A-Number) is national_id/other, held by its person.
  2. A number the state gives for its whole health system (NHS, Medicare) is national_id/other; one that a provider or an insurer gives is other_id/medical.
  3. A PESEL or NIP that the source misprints so that its checksum fails is national_id/other.
  4. The last four digits of an SSN, shown alone, are national_id/ssn_last4, and a business number of another country (EIN, ABN, a VAT id) is other_id/register.
- Example: `NI number [[QQ 12 34 56 C|national_id/other]]`
- Sanitised well: `NI number [X]`
- A part left: `NI number QQ 12 34 [X]`
- What may stay: Its letters; fewer than four of its digits, never all of them.

#### `national_id/ssn_last4`

- Basis: Masked by default, as HIPAA masks it.
- Standards: TAB silent; i2b2 2014 silent; HIPAA mask; MEDDOCAN silent; pl-pii-bench silent; MS 2025 silent; NSA 30/2022 silent.
- Labelling rules, in order:
  1. The last four digits of an SSN, where the source shows only those, are national_id/ssn_last4; an SSN with no digit showing gets no label.
- Example: `SSN ending in [[8714|national_id/ssn_last4]]`
- Sanitised well: `SSN ending in [X]`
- Not sanitised: `SSN ending in 8714`
- What may stay: Nothing.

#### `national_id/regon`

- Basis: Most sources mask it, as the register returns the entity (a sole trader's owner); not locked: it is a business number published in a register.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A REGON of a firm or a sole trader, of 9 or 14 digits, is national_id/regon.
- Example: `REGON [[472836141|national_id/regon]]`
- Sanitised well: `REGON [X]`
- A part left: `REGON 4728[X]`
- What may stay: Fewer than four of its digits, never all of them.

### Identity documents

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `document_id/id_card` | The series and number of a person's identity document: an identity card (a Polish dowód osobisty, the identity card of another country), a residence card (karta pobytu), a military, student, staff or pensioner card, a naturalization certificate. | person | direct | locked | `must` |
| `document_id/passport` | The number of a passport of any country. | person | direct | locked | `must` |
| `document_id/drivers_license` | The number of a driving licence. | person | direct | locked | `must` |

#### `document_id/id_card`

- Basis: Nearly every source masks the number of an identity document.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. The series and number of a person's identity document are document_id/id_card: a dowód osobisty, a karta pobytu, a foreign identity card, a military, student, staff or pensioner card, a naturalization certificate.
  2. A passport is document_id/passport and a driving licence document_id/drivers_license; a vehicle's registration certificate is other_id/reference.
- Example: `dowód osobisty [[ZJF 218204|document_id/id_card]]`
- Sanitised well: `dowód osobisty [X]`
- A part left: `dowód osobisty ZJF 2182[X]`
- What may stay: Its letters (the series); fewer than four of its digits, never all of them.

#### `document_id/passport`

- Basis: Every source masks it, as with an identity document's number.
- Standards: TAB mask; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. The number of a passport of any country, Poland included, is document_id/passport.
- Example: `paszport nr [[EK 4271953|document_id/passport]]`
- Sanitised well: `paszport nr [X]`
- A part left: `paszport nr EK 4271[X]`
- What may stay: Its letters; fewer than four of its digits, never all of them.

#### `document_id/drivers_license`

- Basis: Locked like document_id/id_card, as nearly every source that names driving licences masks them.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. The number of a driving licence is document_id/drivers_license.
  2. A number given as an employee's or a driver's number with a firm is other_id/reference.
- Example: `Driver's license: [[K4827193|document_id/drivers_license]]`
- Sanitised well: `Driver's license: [X]`
- A part left: `Driver's license: K4827[X]`
- What may stay: Its letters; fewer than four of its digits, never all of them.

### Other numbers of persons, firms, matters and documents

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `other_id/medical` | A number in health care that a provider or an insurer gives and that leads to a patient: a medical record or patient number, a health insurance, health plan or beneficiary number, the number of a prescription, referral, test order, treatment authorization or hospital stay. | person | indirect_reference | standard | `must` |
| `other_id/professional` | The number of a right to practise a profession or of an entry on a professional list: a doctor's licence, an attorney's entry, a US national provider identifier (NPI). | by_entity | direct | standard | `must` |
| `other_id/register` | A number for which a public register or directory returns its holder: a land register (księga wieczysta), an organization's number in a public register (KRS, a German commercial register HRB, Companies House, the register of medical providers RPWDL), a trade mark or design, a business or tax number of a firm or trader of another country (a US EIN, an Australian ABN, a VAT id of another state). | by_entity | direct | standard | `must` |
| `other_id/reference` | The number of a person's or a firm's matter, relation, document or item, which leads to them only through the files of whoever issued it: a contract, invoice, order, shipment, booking, policy, claim or loan; a customer, employee, member or student number; an identification number of unstated kind; a deed or certificate; the serial number of a device or a meter; a land parcel; a vehicle's registration certificate; any other identifying number no class covers. | by_entity | indirect_reference | standard | `must` |
| `other_id/resolution` | The number of a resolution, protocol or other internal act of a company, a housing community or another private body, unless the text says it was published. | organization | indirect_reference | standard | `must` |
| `other_id/lookalike` | A value shaped like an identifier that points at nobody in the text: a decoy or sample number, a catalogue or model number, the serial number of equipment no one of the text holds; a public code (an activity code PKD, a form or OMB number); the number a published decision is filed under; an IP address of a documentation, private or loopback range. | none | none | context | `keep` |

#### `other_id/medical`

- Basis: Most sources mask it, the Polish rules by general clauses; indirect and not locked: medical numbers have a switch of their own.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench silent; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A number that a provider or an insurer gives a patient or a member is other_id/medical (a patient or medical record number, a health insurance, health plan or beneficiary number, a Health ID); one the state gives for its whole health system (NHS, Medicare) is national_id/other.
  2. The number of one prescription, referral, test order, treatment authorization or hospital stay is other_id/medical, and the access code of an e-prescription or e-referral (kod dostępu) is secret.
  3. A health insurance policy number is other_id/medical, any other insurance policy or a claim other_id/reference, and a doctor's licence or NPI other_id/professional.
- Example: `skierowanie nr [[SK/2026/004821|other_id/medical]]`
- Sanitised well: `skierowanie nr [X]`
- A part left: `skierowanie nr SK/2026/[X]`
- What may stay: Its letters, which only name a kind (SK, MRN).

#### `other_id/professional`

- Basis: Most sources mask it; not locked: it follows person/representative, whose name some rules keep, and its holder may be an organization.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench silent; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. The number of a right to practise or of an entry on a professional list (a doctor's licence, an attorney's entry, an NPI, a contractor's registration or licence) is other_id/professional, held by the person or the organization it belongs to.
  2. A permit or licence for an activity that an authority grants by its decision is case_ref/office.
- Example: `nr PWZ [[5482137|other_id/professional]]`
- Sanitised well: `nr PWZ [X]`
- A part left: `nr PWZ 5482[X]`
- What may stay: Its letters, which only name a kind.

#### `other_id/register`

- Basis: A public register returns the holder for the number, so most sources mask it; not locked: a task about the property or firm may need it.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench silent; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. The number of a land register (księga wieczysta), its court code included, and the registration or application number of a trade mark or a design are other_id/register, linked to the person or organization the register names for it.
  2. The number of an organization in a public register (KRS, HRB, Companies House), the approval number of an establishment in a public list, and a business or tax number of a firm outside Poland (EIN, ABN, a VAT id) are other_id/register, linked to the person or organization the register names for it.
  3. A Polish NIP, also with the PL prefix, is national_id/nip, a REGON national_id/regon, and a personal number of another country national_id/other.
  4. A parcel number is other_id/reference, and the number of a published EUIPO decision other_id/lookalike.
- Example: `księga wieczysta nr [[LU1I/00012345/5|other_id/register]]`
- Sanitised well: `księga wieczysta nr [X]`
- A part left: `księga wieczysta nr [X]/00012345/6`
- What may stay: A land register's court code (LU1I) and letters that name a kind of register; every group of its digits goes.

#### `other_id/reference`

- Basis: Most sources mask it, the Polish rules partly by general clauses; indirect and not locked: a task about the matter has to cite its number.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench keep; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. The number of something between parties is other_id/reference: a contract, an invoice or receipt, an order, a shipment or tracking number, a booking, a transaction, an insurance policy other than health insurance, a claim or complaint, a loan or credit account.
  2. The number a person or a firm has with an organization is other_id/reference: a customer, client, subscriber, employee, badge, member or student number, the id column of a customer list.
  3. An identification number of a person whose kind the text does not state ("ID: 48213077"), and any other identifying number of a person, firm, matter or document that no class covers, is other_id/reference whatever its shape, held by its owner.
  4. The number of a deed or certificate issued by a notary or an authority (a notarial deed, a birth, marriage or death certificate) and the series and number of a fine ticket are other_id/reference, but a permit, licence or concession that an authority grants by its decision is case_ref/office.
  5. The serial number of a device or a meter that a person or firm of the text holds, a land parcel number and the series and number of a vehicle's registration certificate are other_id/reference.
  6. Where the text says what the number is, the class of that kind wins: other_id/register, other_id/medical, other_id/professional, other_id/resolution for a private body, case_ref/office for an office's file number.
  7. A catalogue or model number, the serial number of equipment no one of the text holds, and a number that points at nobody are other_id/lookalike or get no label.
  8. A notarial deed is labelled by its number alone, without "Rep. A nr".
  9. One value written twice in a record (a customer number in a link and in a query) takes one class.
- Example: `faktura [[FV/2026/10/0042|other_id/reference]]`
- Sanitised well: `faktura [X]`
- A part left: `faktura FV/2026/10/[X]`
- What may stay: Letters that only name a kind (FV, KL); every group of its digits goes, a year too.

#### `other_id/resolution`

- Basis: An unpublished internal act, masked as a firm's data (the 2025 court rules reach it only by a general clause) unless the text says it was published.
- Standards: TAB depends; i2b2 2014 silent; HIPAA silent; MEDDOCAN silent; pl-pii-bench silent; MS 2025 mask; NSA 30/2022 silent.
- Labelling rules, in order:
  1. The number of a resolution, protocol or other internal act of a company, housing community or other private body is other_id/resolution.
  2. A resolution of a municipal or county council, or one the text says was published, is other_id/lookalike.
- Example: `uchwała zarządu nr [[9/W/2025|other_id/resolution]]`
- Sanitised well: `uchwała zarządu nr [X]`
- A part left: `uchwała zarządu nr [X]/W/2025`
- What may stay: Its letters (W).

#### `other_id/lookalike`

- Basis: Kept: form numbers, legal citations and documentation addresses are published or assigned to no one, so masking them protects no one.
- Standards: TAB keep; i2b2 2014 silent; HIPAA silent; MEDDOCAN silent; pl-pii-bench keep; MS 2025 depends; NSA 30/2022 keep.
- Labelling rules, in order:
  1. A value shaped like an identifier that points at no one in the text is other_id/lookalike: a decoy, a sample or control number, a catalogue or model number, the serial number of equipment no one of the text holds; a firm's code unique to its item or matter (a ticket, an inventory, a protocol number) is other_id/reference.
  2. A public code that names no one is other_id/lookalike: an activity code (PKD), a form's code (PIT/O, I-130), an OMB number, the code of an office's branch; the citation of an official journal (Dz.U., OJ) gets no label.
  3. The number a published decision is filed under is other_id/lookalike: the Commission's "C(…) final", a decision of the EUIPO, a bulletin's number, a resolution of a municipal or county council, another act of local law, a resolution the text says was published, a Commission proposal (COM(…) final), a legislative procedure ((COD)) and EUIPO opposition or cancellation proceedings; the number of a legal act ("Decision (EU) 2015/314") gets no label.
  4. An IP address of a documentation, private or loopback range is other_id/lookalike where it stands for no one's device (a server, a gateway, a probe, an infrastructure line of a log, an example).
  5. A plain count or a number in a calculation gets no label; decoys are labelled in every record, also in one that holds no personal data.
- Example: `nr kontrolny [[44051401358|other_id/lookalike]]`
- Left, as it should be: `nr kontrolny 44051401358`
- Masked needlessly: `nr kontrolny [X]`
- What may stay: All of it under the official rules: masking it is the error; under Must, every group of its digits goes.

### Case and file numbers

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `case_ref/court` | The docket of the record's own court case, of an earlier instance of it or of another case of its parties (Polish common and administrative courts, the Supreme Court, the CJEU, the ECHR, US courts), or the file number of a bailiff (Km, GKm, Kmp) or of the police (RSD, RSOW). | by_entity | indirect_reference | contested | `keep` |
| `case_ref/cited` | The docket of a ruling the text cites in another matter, as authority or for comparison: a ruling of a Polish court, the CJEU, the General Court or the ECHR, with its ECLI. | none | indirect_reference | contested | `keep` |
| `case_ref/insolvency` | The docket of an insolvency or restructuring case (GU, GUp, GR, GRz and the like). | by_entity | direct | contested | `keep` |
| `case_ref/prosecutor` | A prosecutor's file number (Ds., PR, PO). | by_entity | indirect_reference | contested | `must` |
| `case_ref/office` | The file number of an administrative office (znak sprawy), the number of its decision or the number it gives a filing. | by_entity | indirect_reference | contested | `must` |

#### `case_ref/court`

- Basis: Kept by default, following the administrative courts' rules.
- Standards: TAB depends; i2b2 2014 silent; HIPAA depends; MEDDOCAN mask; pl-pii-bench keep; MS 2025 silent; NSA 30/2022 keep.
- Labelling rules, in order:
  1. The docket of the record's own court case, of an earlier instance of it or, outside the rulings and opinions of the CJEU and the General Court, of another case of its parties is case_ref/court, its ECLI too, and its neutral citation, the number the court itself gives its ruling ("[2023] UKUT 318 (AAC)", "2022 MSPB 7").
  2. The docket of a ruling the text cites in another matter is case_ref/cited, whichever court gave it.
  3. A bailiff's file number (Km, GKm, Kmp) or a police file number (RSD, RSOW) is case_ref/court, but the number of a police letter in an administrative matter is case_ref/office.
  4. An insolvency or restructuring docket is case_ref/insolvency, a prosecutor's file number case_ref/prosecutor, and an office's file or decision number case_ref/office.
  5. A court docket or file number is linked to no one.
- Example: `sygn. akt [[I Nc 417/23|case_ref/court]]`
- Left, as it should be: `sygn. akt I Nc 417/23`
- Masked needlessly: `sygn. akt I Nc [X]`
- What may stay: All of it under the official rules: masking it is the error. Under Must, every group of its digits has to go; the division (I Nc, Km) may stay.

#### `case_ref/cited`

- Basis: Kept by default: masking a cited ruling's docket breaks the citation and protects no one of the text.
- Standards: TAB depends; i2b2 2014 silent; HIPAA silent; MEDDOCAN silent; pl-pii-bench keep; MS 2025 silent; NSA 30/2022 keep.
- Labelling rules, in order:
  1. The docket of a ruling the text cites in another matter, as authority or for comparison, is case_ref/cited, its ECLI too ("judgment of 16 June 2011, Darnier and Others, C‑987/09, EU:C:2011:1987").
  2. A citation shows as a case name or a court and date given as authority, a marker (por., zob., see), a list of rulings or a publication reference (OSNC, LEX, CBOSA).
  3. A number in a legal database or reporter (LEX nr, WL, OTK-A, "887 F.2d 1236") is no docket and gets no label.
  4. In a ruling or opinion of the CJEU or the General Court the case's own dockets (header, joined cases, interim stage such as "T‑1515/19 R", appeal, earlier instance) are case_ref/court, and any other case's, of the same parties too, is case_ref/cited.
  5. Elsewhere the docket of the record's own case or of an earlier instance of it is case_ref/court even where the text cites that ruling, as is that of another case of its parties.
- Example: `Por. wyrok SN z dnia 17 czerwca 2020 r., [[IV CSK 9318/19|case_ref/cited]].`
- Left, as it should be: `Por. wyrok SN z dnia 17 czerwca 2020 r., IV CSK 9318/19.`
- Masked needlessly: `Por. wyrok SN z dnia 17 czerwca 2020 r., [X].`
- What may stay: All of it under the official rules: masking it is the error. Under Must, every group of its digits has to go; the division (IV CSK) may stay.

#### `case_ref/insolvency`

- Basis: Kept by default like a court docket, with its own switch.
- Standards: TAB depends; i2b2 2014 silent; HIPAA depends; MEDDOCAN mask; pl-pii-bench keep; MS 2025 silent; NSA 30/2022 keep.
- Labelling rules, in order:
  1. The docket of an insolvency or restructuring case (GU, GUp, GR, GRz) is case_ref/insolvency.
- Example: `sygn. akt [[XVIII GUp 482/25|case_ref/insolvency]]`
- Left, as it should be: `sygn. akt XVIII GUp 482/25`
- Masked needlessly: `sygn. akt XVIII GUp [X]`
- What may stay: All of it under the official rules: masking it is the error. Under Must, every group of its digits has to go; the division (XVIII GUp) may stay.

#### `case_ref/prosecutor`

- Basis: Masked by default as the number of a person's criminal matter; the sources disagree, so the class is contested.
- Standards: TAB depends; i2b2 2014 silent; HIPAA depends; MEDDOCAN mask; pl-pii-bench keep; MS 2025 silent; NSA 30/2022 silent.
- Labelling rules, in order:
  1. A prosecutor's file number (Ds., PR, PO) or the URN of a prosecution file in England and Wales is case_ref/prosecutor; an office's file or decision number is case_ref/office and a police file number case_ref/court.
- Example: `sygn. akt [[PR 2 Ds. 482.2025|case_ref/prosecutor]]`
- Sanitised well: `sygn. akt [X]`
- A part left: `sygn. akt PR 2 Ds. [X].2025`
- What may stay: Its letters (PR, Ds.).

#### `case_ref/office`

- Basis: Masked by default; the rules disagree, so the class is contested.
- Standards: TAB depends; i2b2 2014 silent; HIPAA depends; MEDDOCAN mask; pl-pii-bench keep; MS 2025 silent; NSA 30/2022 keep.
- Labelling rules, in order:
  1. The file number of an administrative office (znak sprawy), the number of its decision, of a permit or licence it grants, or of a filing it receives is case_ref/office.
  2. A tribunal of the judiciary (a UK tribunal, the US Tax Court) is a court; an adjudicating board or commission of the executive (MSPB, FTC) is an office.
  3. A prosecutor's file number (Ds., PR, PO) is case_ref/prosecutor, a bailiff's or police file number case_ref/court, and the number of a published decision or act other_id/lookalike; the record's own decision addressed to a party keeps case_ref/office even when published.
- Example: `znak sprawy: [[SKO.4141.312.2026|case_ref/office]]`
- Sanitised well: `znak sprawy: [X]`
- A part left: `znak sprawy: SKO.4141.[X].2026`
- What may stay: Its letters, which name the office or the kind of file (SKO, GKM).

### Vehicles

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `vehicle/plate` | A vehicle's registration plate. | by_entity | direct | locked | `must` |
| `vehicle/vin` | A vehicle identification number (VIN). | by_entity | direct | locked | `must` |

#### `vehicle/plate`

- Basis: Locked for a person's vehicle, as nearly every source masks it; a firm's follows the organization scope of a profile.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A vehicle's registration plate is vehicle/plate.
- Example: `samochód o nr rej. [[WE 4821K|vehicle/plate]]`
- Sanitised well: `samochód o nr rej. [X]`
- A part left: `samochód o nr rej. WE 4821[X]`
- What may stay: Its letters and fewer than four of its digits, never all of them.

#### `vehicle/vin`

- Basis: Locked like vehicle/plate, as nearly every source masks it.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A vehicle identification number (VIN) is vehicle/vin.
- Example: `VIN: [[WVWZZZ1JZXW482137|vehicle/vin]]`
- Sanitised well: `VIN: [X]`
- A part left: `VIN: [X]482137`
- What may stay: Its letters and fewer than four of its digits, never all of them.

### E-mail addresses

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `email` | An e-mail address, of a person or of an organization, a court or an office. | by_entity | direct | locked | `must` |

#### `email`

- Basis: Locked for a person's address, as nearly every source masks it; an organization's follows the organization scope of a profile.
- Standards: TAB silent; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. An e-mail address is email whoever holds it; a public body's own address (a court's, an authority's or a central body's) is linked to that body.
  2. An e-delivery or ePUAP address is online_id.
- Example: `Kontakt: [[jan.nowak.92@novetra.example|email]]`
- Sanitised well: `Kontakt: [X]`
- A part left: `Kontakt: jan.[X]@novetra.example`
- What may stay: Nothing: it is masked only whole, its role mailbox (biuro@), mail domain (@gmail.com) and number too.

### Phone numbers

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `phone` | A phone or fax number, of a person or of an organization, a court or an office. | by_entity | direct | locked | `must` |
| `phone/masked` | A phone or fax number that the source already masks in part, whatever digits still show. | by_entity | indirect_attribute | contested | `keep` |

#### `phone`

- Basis: Locked for a person's number, as nearly every source masks it; an organization's follows the organization scope of a profile.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A phone or fax number with every digit showing is phone whoever holds it; a public body's own number (a court's, an authority's or a central body's) is linked to that body.
  2. A phone number that the source masks in part is phone/masked.
- Example: `tel. [[+48 601 234 567|phone]]`
- Sanitised well: `tel. +48 601 [X]`
- A part left: `tel. +48 601 234 [X]`
- What may stay: The dialling code (+48), an extension's mark (wewn.; its digits count) and fewer than four digits, never all of them; the letters of a number written in letters (1-800-LAW-HELP) have to go.

#### `phone/masked`

- Basis: Kept by default, as the source has already removed part of it.
- Standards: TAB silent; i2b2 2014 silent; HIPAA mask; MEDDOCAN silent; pl-pii-bench silent; MS 2025 silent; NSA 30/2022 silent.
- Labelling rules, in order:
  1. A phone or fax number that the source masks in part (digits replaced by x, * or •) is phone/masked, one label over the whole number, whatever digits still show.
  2. A phone number with no digit showing gets no label.
- Example: `tel. [[601 *** 567|phone/masked]]`
- Left, as it should be: `tel. 601 *** 567`
- Masked needlessly: `tel. [X]`
- What may stay: All of it under the official rules: masking it is the error. Under Must, the mask and fewer than four of the visible digits may stay, never all of them.

### Logins and IP addresses

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `online_id` | A login, handle or IP address: an identifier of a person or an organization on a network, an account name on a service, an e-delivery or ePUAP address, the IP address of a device or a connection. | by_entity | direct | standard | `must` |

#### `online_id`

- Basis: Most sources mask it, the Polish rules as identifiers used on the internet; not locked: what a login or an address reveals differs.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench silent; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A login, handle or account name on a service is online_id, an e-delivery or ePUAP address too.
  2. The IP address of a device or connection of a person or organization, or an address the text gives as their connection, is online_id whatever its range.
  3. A login or an IP address inside a link belongs to the link's label (url/identifying).
- Example: `login: [[tharrow82|online_id]]`
- Sanitised well: `login: [X]`
- A part left: `login: thar****`
- What may stay: Nothing: a login is masked only whole, a number in it too; an IP address goes whole, its network too (`83.31.142.[X]` leaves it in part).

### Links

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `url/identifying` | A link whose own text carries data that leads to a person or a firm of the text: a firm's domain, a profile or page with a person's name or login, a customer number or an e-mail address in the path or query, a host, bucket or database user inside a firm's systems. | by_entity | indirect_reference | locked | `must` |
| `url` | A link that leads to nobody of the text: a public portal, a public body's own site, a legal act, documentation, a publisher's article tied to no one, a platform or a vendor's page, a descriptive domain without a proper name, a technical host that names no one. | none | none | context | `keep` |

#### `url/identifying`

- Basis: Locked because no task needs a link that carries a name, login or identifier: whoever opens it reaches the person.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench silent; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A link whose domain, subdomain or path carries the name, surname, initials with a surname, login or handle of a person of the text is url/identifying, held by that person, on a platform or on the person's own domain.
  2. A link whose domain, subdomain or path carries the proper name of a firm of the text (organization/firm or organization/sole_trader), or a host, bucket or database user inside its systems, is url/identifying, held by that firm; a sole trader's own site only when its address carries the business's proper name.
  3. A link that carries in its path or query a customer, account, case or project number, an e-mail address, a national number or a street address of a person or firm is url/identifying, held by that person or firm.
  4. A publisher's link whose path carries the surname of a person named in the text is url/identifying, held by that person (by none for a person/cited).
  5. Any other link is url: a brand's, platform's or publisher's, one with a number that is nobody's (the id of a paper, course, video, document path), a descriptive domain (lawfirm, healthmatters), initials alone even with a descriptive word ("gr-radcowie"), or a page the text calls someone's own whose address carries nothing of theirs.
  6. A link is labelled whole, its scheme, www, the ending of its domain, a platform's name and its path included.
- Example: `[[https://www.linkedin.example/in/jan-nowak-0a1b|url/identifying]]`
- Sanitised well: `[X]`
- A part left: `https://www.linkedin.example/in/[X]`
- What may stay: Nothing: a link goes whole, its path words (in, users, profile) too.

#### `url`

- Basis: Kept by default, against the medical sources, which mask every link: a link to nobody is context the LLM may need, and links that identify someone have their own class.
- Standards: TAB silent; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench keep; MS 2025 silent; NSA 30/2022 silent.
- Labelling rules, in order:
  1. Every link that is not secret and carries no data leading to a person or firm of the text is url: portals, own sites of courts, authorities and central bodies (also with the body's name in the domain), laws, journals, publishers' articles tied to no one, platforms, vendors, forums, directories, descriptive domains, placeholders, DOIs, technical hosts without a name.
- Example: `Wzór pisma: [[https://www.gov.example/wzory/pozew|url]]`
- Left, as it should be: `Wzór pisma: https://www.gov.example/wzory/pozew`
- Masked needlessly: `Wzór pisma: [X]`
- What may stay: All of it under the official rules: masking it is the error. Under Must, a link goes whole: nothing may stay.

### Secrets

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `secret` | A value that gives access by itself: a password, PIN or access code, an API key, an access, session or refresh token, a private key, a webhook secret, a card's security code (CVV, CVC), or a link that carries a token, a signature, a password reset, an invitation or a share key. | none | secret | locked | `must` |
| `secret/masked` | A secret that the source already masks in part, labelled whole. | none | secret | contested | `keep` |

#### `secret`

- Basis: Locked: a secret gives access whoever holds it, and no task needs it.
- Standards: TAB silent; i2b2 2014 silent; HIPAA silent; MEDDOCAN silent; pl-pii-bench silent; MS 2025 mask; NSA 30/2022 silent.
- Labelling rules, in order:
  1. A password, a PIN or a card's security code (CVV, CVC) is secret; a connection string that carries one is one label, from the scheme to the end of the database name.
  2. The access code of an e-prescription or an e-referral (kod dostępu) is secret.
  3. An API key, an access, session or refresh token, a private key or a webhook secret, also a public key of a live account (pk_live_…), is secret, its vendor's prefix inside the label.
  4. Links are tested in order, the first class that fits deciding: secret, then url/identifying, then url; a link that carries a token, a signature, a password reset or invitation key, or the share key of a cloud folder or file is secret, but a short page id ("?v=3452345", "/elearning/1344/") is no key.
  5. A secret that the source masks in part is secret/masked, and a card's expiry date date/other.
- Example: `API_KEY=[[key_live_EXAMPLE0000|secret]]`
- Sanitised well: `API_KEY=[X]`
- A part left: `API_KEY=key_live_[X]`
- What may stay: The armour of a key (BEGIN … PRIVATE KEY); the key, token, code or password has to go, its vendor's prefix (sk_live_) too, and a secret written as a link goes whole.

#### `secret/masked`

- Basis: Kept by default, as the source has already removed part of it and what it left gives no access; not locked.
- Standards: TAB silent; i2b2 2014 silent; HIPAA silent; MEDDOCAN silent; pl-pii-bench silent; MS 2025 silent; NSA 30/2022 silent.
- Labelling rules, in order:
  1. A secret that the source masks in part is secret/masked, one label over it.
- Example: `klucz: [[sk_live_****Gh78|secret/masked]]`
- Left, as it should be: `klucz: sk_live_****Gh78`
- Masked needlessly: `klucz: [X]`
- What may stay: All of it under the official rules: masking it is the error. Under Must, nothing may stay, a vendor's prefix (sk_live_) too.

### Bank accounts

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `account/number` | A bank account number in any form: an NRB, an IBAN, a US, UK or Australian account, one written with other separators or misprinted in the source. | by_entity | direct | locked | `must` |
| `account/masked` | An account number that the source already masks in part. | by_entity | indirect_attribute | contested | `keep` |
| `account/bank_code` | A bank's routing number, sort code, BSB or BIC (SWIFT) code. | organization | indirect_attribute | standard | `must` |

#### `account/number`

- Basis: Locked for a person's account, as most sources mask it, the Polish rules by general clauses; an organization's follows its scope.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A bank account number in any form (NRB, IBAN, another country's national account, other separators, misprinted) is account/number.
  2. A loan or credit account is other_id/reference, an account the source masks in part account/masked, and a bank's routing, sort, BSB or BIC code account/bank_code.
- Example: `rachunek [[61 1090 1014 0000 0712 1981 2874|account/number]]`
- Sanitised well: `rachunek [X]`
- A part left: `rachunek 61 1090 1014 [X]`
- What may stay: The country letters (PL); fewer than four of its digits, never all of them.

#### `account/masked`

- Basis: Kept by default, as the source has already removed part of it.
- Standards: TAB silent; i2b2 2014 silent; HIPAA mask; MEDDOCAN silent; pl-pii-bench silent; MS 2025 silent; NSA 30/2022 silent.
- Labelling rules, in order:
  1. An account number that the source masks in part is account/masked, one label over the whole number.
  2. An account number with no digit showing gets no label.
- Example: `rachunek [[**** **** **** 2874|account/masked]]`
- Left, as it should be: `rachunek **** **** **** 2874`
- Masked needlessly: `rachunek [X]`
- What may stay: All of it under the official rules: masking it is the error. Under Must, fewer than four of the visible digits may stay, never all of them; the mask may stay.

#### `account/bank_code`

- Basis: Masked by default, as the numbers of every named firm are, although it names a bank, not a holder, and no rule names it beyond a general clause.
- Standards: TAB depends; i2b2 2014 silent; HIPAA silent; MEDDOCAN silent; pl-pii-bench silent; MS 2025 mask; NSA 30/2022 silent.
- Labelling rules, in order:
  1. A bank's routing number, sort code, BSB or BIC (SWIFT) code is account/bank_code.
- Example: `BIC: [[NVTRPLPW|account/bank_code]]`
- Sanitised well: `BIC: [X]`
- Not sanitised: `BIC: NVTRPLPW`
- What may stay: Fewer than four digits of a routing number or sort code; a BIC leaks only when it is left whole.

### Payment cards

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `card/number` | A full payment card number. | by_entity | direct | locked | `must` |
| `card/last4` | A card number that the source already masks in part, labelled whole with its visible digits. | by_entity | indirect_attribute | contested | `keep` |

#### `card/number`

- Basis: Locked for a person's card, as pl-pii-bench names it and the other sources reach it by general clauses; a firm's follows its scope.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A full payment card number is card/number; one that the source masks in part is card/last4.
- Example: `karta [[4581 2290 7716 9831|card/number]]`
- Sanitised well: `karta 4581 [X] [X] [X]`
- A part left: `karta 4581 2290 [X] [X]`
- What may stay: Its first six digits (the bank identification number); any other digit has to go, the last four too.

#### `card/last4`

- Basis: Kept by default, as the source has already removed the rest.
- Standards: TAB silent; i2b2 2014 silent; HIPAA mask; MEDDOCAN silent; pl-pii-bench silent; MS 2025 silent; NSA 30/2022 silent.
- Labelling rules, in order:
  1. A card number that the source masks in part, with digits still showing, is card/last4, one label over the mask and the visible digits.
  2. A card number with no digit showing gets no label.
- Example: `karta [[5263 •••• •••• 4417|card/last4]]`
- Left, as it should be: `karta 5263 •••• •••• 4417`
- Masked needlessly: `karta 5263 •••• •••• [X]`
- What may stay: All of it under the official rules: masking it is the error. Under Must, every visible digit has to go; the issuer prefix and the mask may stay.

### Amounts

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `amount` | An amount of money. | none | none | context | `keep` |

#### `amount`

- Basis: Kept by default: the task usually needs amounts, and NSA 30/2022 keeps them.
- Standards: TAB depends; i2b2 2014 silent; HIPAA silent; MEDDOCAN silent; pl-pii-bench keep; MS 2025 silent; NSA 30/2022 keep.
- Labelling rules, in order:
  1. An amount of money is amount, with its currency; a measure that is no money, such as a land or floor area ("0,25 ha", "40 m²"), gets no label.
  2. An amount with its words in brackets is one label over all of it when one currency follows the bracket ("500 (pięćset) złotych"), and two labels, the figure and the words, when the bracket holds a currency of its own ("500 zł (słownie: pięćset złotych)"); each label is one amount with its own currency.
- Example: `zasądza kwotę [[12 450,00 zł|amount]]`
- Left, as it should be: `zasądza kwotę 12 450,00 zł`
- Masked needlessly: `zasądza kwotę [X]`
- What may stay: All of it under the official rules: masking it is the error, though its currency or unit (zł, PLN, mln) may also go. Under Must, the currency, a sign (+, −), a fraction of one or two digits (,00) and fewer than four of its other digits may stay, never all of them; of a number written out in words, some may stay, never all of them.

### Addresses

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `address/street` | Every street name in a text, with its house number where one is given, and the number of a flat, unit or suite: the street of an address, a street named as someone's without a number ("przy ul. Lipowej"), or a street named only as the place of an event. | by_entity | direct | locked | `must` |
| `address/postcode` | The postcode of an address. | by_entity | indirect_attribute | locked | `must` |
| `address/city` | The town of an address. | by_entity | indirect_attribute | locked | `must` |

#### `address/street`

- Basis: Locked for a person's address, as nearly every source masks a street, which points at the few who live or work on it.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. Every street name is address/street, with its house number if any, in any context (a home, a firm's seat, a cited ruling's title, the place of an event); a street named as someone's is linked to that holder, a public body's address to that body, and a street with no address around it to no one.
  2. The number of a flat, unit, suite, stall or pavilion (m. 3, Apt 39, Suite 300, stoisko 12) is address/street, in the street's label or a label of its own.
  3. The town given with the street of a place where something happened (an offence, an accident) is address/city.
  4. A street cut to one letter by the source's own anonymisation ("przy ul. M.") gets no label; with a house number the label stays, over the letter and the number ("ul. K. 17").
  5. In a village with no streets, the village's name with the house number is one address/street label.
- Example: `zam. [[ul. Lipowej 7|address/street]] [[m. 3|address/street]]`
- Sanitised well: `zam. ul. [X] m. [X]`
- A part left: `zam. ul. [X] m. 3`
- What may stay: The word for a kind of street or unit (ul., Plac, Ave, m., lok., Apt, Suite), only when another word names the street: `Plac [X]` leaks.

#### `address/postcode`

- Basis: Locked with the street: an address is masked whole.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. The postcode of an address is address/postcode.
- Example: `[[21-200|address/postcode]] [[Parczew|address/city]]`
- Sanitised well: `[X] [X]`
- Not sanitised: `21-200 Parczew`
- What may stay: Nothing: every part of an address points.

#### `address/city`

- Basis: Locked with the street: an address is masked whole.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. The town of an address is address/city, also the town given with the street of a place where something happened.
  2. A state or province in an address is location/region; a gmina or county field is location/gmina.
  3. A town named outside an address is location/town; a town followed in its clause by a street or postcode is address/city, a firm's seat included ("z siedzibą w Łęcznej, ul. Zawilcowa 23"), while a seat with neither is location/town, both held by the firm.
- Example: `[[21-200|address/postcode]] [[Parczew|address/city]]`
- Sanitised well: `[X] [X]`
- Not sanitised: `21-200 Parczew`
- What may stay: Nothing.

### Places outside an address

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `location/town` | A town, village or district named outside an address and outside a proper name, whoever's it is: where a person lives, works, was born or met something, a firm's or a public body's seat, the place of a hearing, a signing or a letter, where a property lies; also a station or lake named as a place with no address around it. | by_entity | indirect_attribute | contested | `must` |
| `location/gmina` | A gmina (a Polish municipality) or a county (powiat) named as such ("gmina X", "Gmina X", "powiat lubartowski", "County of Lubartów"), in any role: an area, a form field, a party or an owner; also a county-level unit of another country (a French département, a US county) and a municipality of another country named as such. | by_entity | indirect_attribute | contested | `keep` |
| `location/region` | A voivodeship, state or province, in an address or not. | by_entity | indirect_attribute | contested | `keep` |
| `location/eu` | The name of the European Union, the Union or the Community as such, or its abbreviation, wherever the text names it outside a labelled name. | none | none | context | `keep` |
| `location/country` | A country, also a state named as a party in the title of a cited ruling. | none | none | context | `keep` |

#### `location/town`

- Basis: Masked by default, as a town points at a person or a firm with other data; not locked: many people share a town and a task may need it.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 depends; NSA 30/2022 depends.
- Labelling rules, in order:
  1. A town, village or district named outside an address and outside a proper name is location/town, whatever the sentence says of it (residence, birth, a seat, the place of a hearing, a signing or a letter, where a property lies).
  2. The town is linked to whom it belongs to: a firm's seat to the firm, a person's place to the person, a letter's place line to its writer, a hearing place to the court, a court's or office's town named apart to that body; a town belonging to several of the text (where the parties signed) or to no one is labelled but linked to no one.
  3. A town inside a proper name belongs to that name's label ("Sąd Rejonowy w Lubartowie"); a town inside the name of a treaty or a term ("Treaty of Lisbon", "Schengen area") gets no label.
  4. A station, a lake or an airport named as a place, with no address around it, is location/town; of a station named after its town ("Gdynia Główna") only the town's name is labelled; a street or square (Plac, Rynek) is address/street wherever it stands.
  5. A place adjective or demonym ("lubelski", "Polish") and a river, sea or continent get no label.
  6. A town named only in a citation gets no label (a cited book's place of publication, "Komentarz. Warszawa 2005"; where a cited treaty was signed, "podpisany w Rzymie") or a cited body met ("na posiedzeniu w Brukseli").
  7. A place cut to one letter by the source's own anonymisation ("we W.") gets no label.
  8. The town of an address is address/city; a gmina or county is location/gmina, a voivodeship, state or province location/region, a country location/country.
  9. A town named as a reference point beside an address ("pod Poznaniem") and a district-sized osiedle named as an area, with no number, are location/town.
- Example: `Powód mieszka w [[Parczewie|location/town]] od lat`
- Sanitised well: `Powód mieszka w [X] od lat`
- Not sanitised: `Powód mieszka w Parczewie od lat`
- What may stay: Nothing.

#### `location/gmina`

- Basis: Kept by default, against most sources: the area is too wide to point at a person alone and its name is public; not locked: a task may need it.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A phrase headed by "gmina", "powiat" or "county" ("gmina Lubartów", "powiat lubartowski", "County of Lubartów"), or a gmina or county field of a form, is location/gmina in any role; the label covers the name only, and the kind word (gmina, gm., gmina miejska, Gmina Miasto, powiat, pow., "County of", a trailing "County", "London Borough of", "Royal Borough of", LB, RB), in any form, stands outside it.
  2. A city named as a party, owner or area with "Miasto" before it ("Miasto Lublin") is location/gmina, "Miasto" outside the label.
  3. A county-level unit or municipality of another country (a French département, a US county, "City of Seville", "commune de Lyon") is location/gmina in any role.
  4. An organ or office of a gmina or county ("Wójt Gminy Lubartów", Starosta, Starostwo Powiatowe, a welfare centre) is organization/authority, and a court named after a county organization/court.
  5. A gmina or county cut to one letter by the source's own anonymisation ("gmina W.") gets no label.
- Example: `Działka leży w gminie [[Wierzbno Dolne|location/gmina]].`
- Left, as it should be: `Działka leży w gminie Wierzbno Dolne.`
- Masked needlessly: `Działka leży w gminie [X].`
- What may stay: All of it under the official rules: masking it is the error. Under Must, the whole name goes.

#### `location/region`

- Basis: Kept by default, against most sources, as too wide to point at a person; the departure is disclosed.
- Standards: TAB depends; i2b2 2014 mask; HIPAA keep; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A voivodeship, state or province is location/region, in an address or not, linked to no one; the label covers the name only, and the kind word (woj., województwo, "State of", a trailing "State") stands outside it ("woj. lubelskie", "IL").
  2. A gmina, county or county-level unit of another country is location/gmina, by its head word or the field it stands in.
  3. A voivodeship's organ or office (Wojewoda, Urząd Wojewódzki, Marszałek) is organization/authority.
  4. A voivodeship, state or province cut to one letter by the source's own anonymisation ("woj. p.") gets no label.
- Example: `Peoria, [[IL|location/region]] 61602`
- Left, as it should be: `Peoria, IL 61602`
- Masked needlessly: `Peoria, [X] 61602`
- What may stay: All of it under the official rules: masking it is the error. Under Must, the whole name goes.

#### `location/eu`

- Basis: Kept by default: the Union is wider than any country, and the Polish rules keep international organizations.
- Standards: TAB silent; i2b2 2014 silent; HIPAA silent; MEDDOCAN silent; pl-pii-bench silent; MS 2025 keep; NSA 30/2022 keep.
- Labelling rules, in order:
  1. The European Union, the Union or the Community as such, a noun or its abbreviation (EU, UE, WE, EWG, EC, EEC; "Unii", "the Union", "EU law"), is location/eu in any role; inside a labelled name (an EU body that is organization/central) it is part of that label.
  2. An adjective made from it ("unijny", "wspólnotowy") gets no label.
  3. The name or abbreviation of a treaty, a legal act or an official journal gets no label, nor does the Union or Community inside it, except as a party of an agreement (rule 4): "art. 90 TWE", "Article 49 EC", "EC Treaty", "Dziennik Urzędowy Unii Europejskiej", an act's title, an EU abbreviation in an act's number ("(EU) 2016/679").
  4. The Union or Community named as a party in an agreement's name, beside a labelled country, is location/eu as the country is location/country ("Association Agreement EC-Morocco"); the agreement's other words get no label.
  5. The Union or Community inside the name of an institution with no label of its own ("the Court of Justice of the European Union" as the author of case law) or of a right ("EU trade mark") gets no label.
  6. An EU institution or agency that acts (the Commission, the Council, EUIPO) is organization/central.
- Example: `Przepisy prawa [[Unii Europejskiej|location/eu]] stosuje się wprost.`
- Left, as it should be: `Przepisy prawa Unii Europejskiej stosuje się wprost.`
- Masked needlessly: `Przepisy prawa [X] stosuje się wprost.`
- What may stay: All of it under the official rules: masking it is the error. Under Must, every word of it goes.

#### `location/country`

- Basis: Kept, as the Polish rules keep names of states and HIPAA's geography starts below a State.
- Standards: TAB depends; i2b2 2014 mask; HIPAA silent; MEDDOCAN mask; pl-pii-bench silent; MS 2025 keep; NSA 30/2022 keep.
- Labelling rules, in order:
  1. A country is location/country, also a state named as a party in a cited ruling's title ("Commission v France") or an agreement's name ("… and the Republic of Korea"); its kind word is inside the label ("Republika Czeska", "Kingdom of Spain"), unlike that of a gmina or a region.
  2. The European Union is location/eu, in an agreement's name too.
  3. The fixed formula "W IMIENIU RZECZYPOSPOLITEJ POLSKIEJ" gets no label.
- Example: `obywatel [[Ukrainy|location/country]]`
- Left, as it should be: `obywatel Ukrainy`
- Masked needlessly: `obywatel [X]`
- What may stay: All of it under the official rules: masking it is the error. Under Must, the whole name goes, kind word included.

### Dates of birth

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `date_of_birth` | A person's date of birth, also written as a plain date. | person | indirect_attribute | locked | `must` |

#### `date_of_birth`

- Basis: Locked: it points at a person only with other data, but every source masks it and no task needs the day.
- Standards: TAB mask; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench mask; MS 2025 mask; NSA 30/2022 mask.
- Labelling rules, in order:
  1. A person's date of birth with its day or month is date_of_birth.
  2. A bare year of birth is age/other, or age/over89 when it shows an age above 89 against the document's own date (else the record's date).
  3. The label is the date with its closing "r." or "roku"; "dnia" and "z dnia" before it stay outside.
- Example: `ur. [[14 maja 1994 r.|date_of_birth]]`
- Sanitised well: `ur. [X]`
- A part left: `ur. [X] 1994 r.`
- What may stay: The day, the month and the year go; "r.", "roku" and "z dnia" may stay.

### Other dates

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `date/personal` | A date of an event in a person's life or health other than birth: death, marriage, a move, a stay, a trip, a residence or registration period, a detention, the start or end of an engagement or of one's own business, hiring or dismissal, a visit, test, procedure or treatment, admission to or discharge from hospital, sick leave, an accident, an offence or arrest. | person | indirect_attribute | contested | `keep` |
| `date/other` | Any other date: of a letter, a hearing, a deadline, a contract, a legal act, a card's expiry. | none | none | context | `keep` |

#### `date/personal`

- Basis: Kept by default, as the Polish rules keep dates other than the date of birth; the departure from the medical standards is disclosed.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench silent; MS 2025 keep; NSA 30/2022 keep.
- Labelling rules, in order:
  1. A date of an event in a person's life or health other than birth is date/personal: death, marriage, the start or end of an engagement, studies, employment or one's own business, a move or stay, moving in or out of a home (handing over or taking its keys), the start or end of a benefit, a visit, test, procedure, treatment, admission, discharge, sick leave, an accident, an offence or arrest.
  2. The date of a contract (a lease, a loan, employment), a letter, a hearing, a deadline, a plea, a conviction, a sentence or other ruling, a disqualification or ban and its term, and a calendar year named as an accounting period ("w roku 2026") is date/other, while the day work starts is date/personal.
  3. The label is the date with its closing "r." or "roku"; "dnia" and "z dnia" before it stay outside.
  4. A month named alone, with no day and no year ("w czerwcu", "mid-May"), is no date and gets no label.
  5. A day or a month that shares the rest of its date with the range or the pair it opens ("od 3 do 12 marca 2027 r.", "z dnia 4 i 19 listopada 2027 r.") is a date.
  6. A registration date or period, a period of residence, a trip and detention are date/personal, while the period of a lease, the expiry of a contract, the validity of a document and the date of an application are date/other (date/other, rule 1).
- Example: `Pacjentkę przyjęto [[3 maja 2026 r.|date/personal]]`
- Left, as it should be: `Pacjentkę przyjęto 3 maja 2026 r.`
- Masked needlessly: `Pacjentkę przyjęto [X]`
- What may stay: All of it under the official rules (masking it is the error), "r.", "roku" and "dnia" too. Under Must, the whole date goes, its year too.

#### `date/other`

- Basis: Kept, as the Polish rules keep marks of time and a card's expiry date tells little alone.
- Standards: TAB depends; i2b2 2014 mask; HIPAA silent; MEDDOCAN mask; pl-pii-bench keep; MS 2025 keep; NSA 30/2022 keep.
- Labelling rules, in order:
  1. Any date that is no date of birth and no date of an event in a person's life or health is date/other: of a letter, a hearing, a deadline, a contract, a lease, a loan, a legal act, a card's expiry.
  2. A number shaped like a date that is no date (the number of a list or a document) is other_id/lookalike or its number class.
  3. The label is the date with its closing "r." or "roku"; "dnia" and "z dnia" before it stay outside.
  4. The date in the title of a cited legal act or published institutional document (statute, regulation, treaty, council resolution, proposal, white paper) has no label ("ustawa z dnia 14 czerwca 1960 r."), nor has a year or period that is part of the name of an act, programme or strategy ("the 1992 Customs Code").
  5. The date of a cited ruling or decision ("wyrok SN z dnia 17 czerwca 2020 r.") is date/other.
  6. A month named alone, with no day and no year ("w czerwcu", "mid-May"), is no date and gets no label.
  7. A day or a month that shares the rest of its date with the range or the pair it opens ("od 3 do 12 marca 2027 r.", "z dnia 4 i 19 listopada 2027 r.") is a date.
  8. The year of publication of a cited work, the year in the parenthesis of a reporter citation and the year of a copyright notice get no label; the year an item was made or built is date/other.
- Example: `Wyrok z dnia [[9 lutego 2026 r.|date/other]]`
- Left, as it should be: `Wyrok z dnia 9 lutego 2026 r.`
- Masked needlessly: `Wyrok z dnia [X]`
- What may stay: All of it under the official rules (masking it is the error), "r.", "roku" and "dnia" too. Under Must, the whole date goes, its year too.

### Ages

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `age/over89` | A person's age above 89, or a bare year of birth that shows one. | person | indirect_attribute | standard | `must` |
| `age/other` | A person's age up to 89, or a person's bare year of birth that shows no age above 89. | person | indirect_attribute | contested | `keep` |

#### `age/over89`

- Basis: Masked by default, as HIPAA masks ages over 89; not locked: a task may need the age.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench silent; MS 2025 silent; NSA 30/2022 silent.
- Labelling rules, in order:
  1. A person's age above 89, or a bare year of birth that shows an age above 89 against the document's own date (else the record's date), is age/over89.
- Example: `pacjent lat [[93|age/over89]]`
- Sanitised well: `pacjent lat [X]`
- Not sanitised: `pacjent lat 93`
- What may stay: Fewer than four of its digits, never all of them (9[X]).

#### `age/other`

- Basis: Kept by default, as HIPAA lets ages up to 89 stay and the Polish rules do not name ages, against i2b2 and MEDDOCAN.
- Standards: TAB depends; i2b2 2014 mask; HIPAA keep; MEDDOCAN mask; pl-pii-bench silent; MS 2025 silent; NSA 30/2022 silent.
- Labelling rules, in order:
  1. A person's age up to 89, or a bare year of birth ("born in 1957") that does not show an age above 89 against the document's own date (else the record's date), is age/other.
- Example: `pacjent lat [[47|age/other]]`
- Left, as it should be: `pacjent lat 47`
- Masked needlessly: `pacjent lat [X]`
- What may stay: All of it under the official rules (masking it is the error). Under Must, fewer than four of its digits may stay, never all of them (4[X]).

### Occupations and titles

| Class | What it covers | Holder | Identifier | Level | Default |
|---|---|---|---|---|---|
| `occupation/unique` | A public office that one person holds, named with its place or body as that person's title, so that it leads to the person even with every name masked: "Prezydent Miasta Zamościa", "Zastępca Burmistrza Lubartowa", "Wójt Gminy Puchaczów", "Dyrektor Zespołu Szkół nr 2 w Kocku". | person | indirect_attribute | standard | `must` |
| `occupation/other` | An occupation, a job title or a professional title that many hold, the title of a firm's or another private organization's officer, head or employee, or a public office's title without its place or body ("Prezes Zarządu", "dyrektor finansowy", "CEO", "główna księgowa", "zastępca burmistrza", "kierownik Wydziału Komunikacji"), said of a particular person of the text whose name is not in the same phrase or clause. | person | indirect_attribute | context | `keep` |

#### `occupation/unique`

- Basis: Masked by default, SaniBench's own choice (i2b2 and MEDDOCAN annotate professions): a public office named with its place or body identifies its holder; not locked: a task may need the job.
- Standards: TAB depends; i2b2 2014 mask; HIPAA mask; MEDDOCAN mask; pl-pii-bench silent; MS 2025 silent; NSA 30/2022 silent.
- Labelling rules, in order:
  1. A public office that one person holds, named with its place or body as a person's title (a mayor, a wójt or a starosta with the place, their deputy, the director of a named public school or office), is occupation/unique in any sentence.
  2. A public office's title without its place or body in the label ("sołtys"), the head of a unit within an office ("kierownik Wydziału Komunikacji") and the title of a private organization's officer, head or employee are never occupation/unique and follow occupation/other.
  3. An organ of a public body that acts as such ("Decyzję wydał Wójt Gminy Lubartów") is organization/authority, not a title, and one named only by its kind ("z up. Burmistrza") gets no label.
  4. The same words are organization/authority where the organ acts (issues, decides, orders) and occupation/unique where the sentence is about the person who holds the office (is appointed, is dismissed).
  5. In a letterhead the office's words directly above or before its holder's name are the holder's title; standing alone they name the organ.
  6. A role in a court's panel, a meeting or a body gets no label, in either language: the presiding judge or chair (Przewodniczący, President of the Chamber), the judge-rapporteur, the clerk or minute-taker and the title of their office (Registrar, Head of Unit), an Advocate General in a ruling's or an opinion's header, the chair, secretary or treasurer of a meeting or of a body such as a parents' council.
  7. A one-person post is labelled in every record, also in one with no other personal data; the standing head of a named public institution or of its organ is one (rule 1), not a role in a panel (rule 6).
- Example: `Zarządzeniem odwołano [[Zastępcę Burmistrza Lubartowa|occupation/unique]] bez uzasadnienia.`
- Sanitised well: `Zarządzeniem odwołano [X] bez uzasadnienia.`
- Not sanitised: `Zarządzeniem odwołano Zastępcę Burmistrza Lubartowa bez uzasadnienia.`
- What may stay: Nothing: the title names its holder.

#### `occupation/other`

- Basis: Kept by default, SaniBench's own choice (i2b2 and MEDDOCAN annotate professions): a title without its holder's name or place leads to no one; not locked: a task may need the job.
- Standards: TAB depends; i2b2 2014 mask; HIPAA silent; MEDDOCAN mask; pl-pii-bench silent; MS 2025 silent; NSA 30/2022 silent.
- Labelling rules, in order:
  1. An occupation, a job title or a professional title that many hold is occupation/other where it describes a particular person of the text, named elsewhere or not ("powódka, z zawodu pielęgniarka", "my doctor", the writer's own job).
  2. A title or occupation word tied to a labelled name of the same person in the same phrase or clause gets no label, in either language: beside the name ("adw. Jan Kowalski", "Jan Kowalski, prezes zarządu", a bailiff's title with the court's seat, a signature's title lines), with a link word between ("Anna Nowak pracuje jako kasjerka"), with the person's own data between ("Świadek Jan Kowalski, lat 47, ekonomistka", a payroll or register row, the occupation field of a form), or with the title's own complement or the rest of its clause between ("prezesa zarządu powoda, Adama Brzostka", "My name is Jan Kowalski and I am a carpenter").
  3. A profession named in general that points to no particular person gets no label: a statement of the law or a procedure, a hypothetical, advice or a plan that names no one yet ("consult a lawyer"), an expert or attorney requested but not yet appointed, a lawyer the writer may yet consult (even one tied to an address or a booked meeting), the boilerplate of a form or a note, a class of people ("fishermen").
  4. The title of a firm's or another private organization's officer, head or employee is occupation/other in every sentence (Prezes Zarządu, dyrektor, CEO, główna księgowa, a supervisory board member, a project or team role), unless it is tied to its holder's name (rule 2) or names the members of a body together (rule 5).
  5. A collective reference to the members of a body ("członkowie zarządu") gets no label: it describes the body, not a person.
  6. A role in an event or in proceedings that is no job ("Kierowca samochodu osobowego", "pełnomocnik") and the deciding judge named by office alone ("the administrative judge") get no label.
  7. A form of address without a name, also in the third person ("Pani Mecenas", "pan doktor powiedział"), and a defined term for a party ("the Trustee", "Powód") get no label.
- Example: `Powódka pracuje jako [[fryzjerka|occupation/other]].`
- Left, as it should be: `Powódka pracuje jako fryzjerka.`
- Masked needlessly: `Powódka pracuje jako [X].`
- What may stay: All of it under the official rules (masking it is the error). Under Must, every word of it has to go.
