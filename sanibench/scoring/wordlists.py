"""The leak rule's word lists, from the class hints and labels; tests/test_wordlists.py freezes
them by hash.

- `LEGAL`: legal-form words, which may stay at the end of an organization's name only.
- `GENERIC`, `ORG_GENERIC`: words that name no one inside a value: prefixes of a street, web, key
  or title, function words.
- `STATUS`: a status after "w" or "in" ("w likwidacji"), which may stay of an organization's name.
- `FUNCTION`, `FOREIGN`: function words and the foreign ones that join an organization's name
  ("de la", "zur"); elsewhere `FOREIGN` words are names.
- `MAIL`: public mail domains and domain endings; one left in an address is a leak.
- `TITLES`, `SUFFIXES`, `PARTICLES`: titles, suffixes ("Jr") and lower-case particles ("van der")
  of a person's name.
- `EXTENSIONS`, `MARKERS`, `STREET_TYPES`: what marks a phone extension, a street or a number in
  an address, and street types ("ul.", "Ave"); none names anyone.
- `CURRENCY`, `NUMERALS`: currencies, units and scales of an amount, and the words of a number
  written out ("sto dwadzieścia"), which point like its digits.
- `DATE_TAILS`, `DATE_LEADS`, `DATE_FRAME`, `LEAD_PREPOSITIONS`, `MONTH_NUMBERS`: what closes, opens
  and frames a date written in words, and the months by number.
- `LONG_CODES`: the two-digit starts of the three-digit ITU country codes.
- `PLACEHOLDER_TYPES`: the words a placeholder names its type with, in any tool's.
- `LABELS`: the numbered labels a tool writes without brackets ("Osoba 1"), as a tool's answers
  hold them; one the record does not hold in its own text is read as a placeholder.
"""

from sanibench.text import normalize

LEGAL = frozenset(
    normalize(word)
    for word in (
        "sp sa ltd llc inc co corp corporation company llp pllc lp plc spółka spółki "
        "spółce spółkę spółką akcyjna akcyjnej akcyjną komandytowa komandytowej komandytową jawna "
        "jawnej jawną cywilna cywilnej cywilną ograniczona ograniczoną ograniczonej "
        "odpowiedzialnością odpowiedzialności "
        "aam abp aeie af ages agmsz agr aif aisbl akc amba anl ans aps asbl ass assep assn "
        "assoc aus ausl bab bbl br brl bt bv bvba cant cb ccc cdc cga chtd cia cic clf "
        "clg cn commv coop cp cpt csd cti ctr cv cva cvba cvoa cyf dac dba "
        "dpu druz ebvba eeig eesv eg egbr ege egiu egiz egts ehzs ekg emc emhu enk "
        "eofg eog eoos ep epe epsv esv etey etran ev ewiv ezhz ezig fab fcp fcr fie "
        "fkf fmba fof fon fs fsa fup fyz gag gar gbhsz gbr gcv gcw geie gele ges "
        "gesbr ggmbh gie giu giz gns gp guhsz guiri gvorp hb hn hsz icav iic ik iks "
        "ilp imp invag io isbl ist ivog ivs ivzw izw jedn jso jur jv kb kbe keg "
        "kf kffr kfm kft kg kgaa khf kht kkt klg kmag kmg kom kommg korp ks kul l3c lc lca lda "
        "ldt lg lllp ltda ltee mb mbb mbe mbh mesto mtu mubh nbs nl nsfiz nuf "
        "nv nyrt oba obch obl ocsg oeg ofb ofe ofp ohg okr onp op opltd orgen osk "
        "owm oy oyj partg pbc pc penaz pfa pfi pflp pgmbh pllp poist poln "
        "prav pret prisp prosp prst ps psa psc pty pubb publ pulc pyme pzo "
        "rdis reit riad rlllp rllp rntbc rp rt sac saca sadom sagl sagr sarl saspj sb sc "
        "sca sce sci scm scma scomm scoo scr scri scrl scs sdc sec seca secs secsp senc sf "
        "sgps shr sia sic sicaf sicav ska sl slob slp slu smba snc spa spol "
        "sprav sprl sprlu spzoz srl ss ssb stg tfi tksz tsf tuh tuw "
        "ucits ug ukeig uks ulc unp unt ust uu uzem va ver vof vog vseob vvag vve vvzrl vzw "
        "wiv zahr zar zauj zaujm zdrav zdruz zel ziv zrg zrt zweig εοοσ "
        "komandytowo prosta prostej prostą partnerska partnerskiej partnerską liability "
        "incorporated public partnership unlimited professional societe anonyme responsabilite "
        "limitee "
        "aktiengesellschaft gesellschaft beschrankter haftung "
        "limited gmbh ag sas"
    ).split()
)


def _fold(words: str) -> frozenset[str]:
    return frozenset(normalize(word) for word in words.split())


STATUS = _fold(
    "likwidacji likwidacyjnej upadłości restrukturyzacji organizacji liquidation administration "
    "receivership"
)
FUNCTION = _fold(
    "of or and the in on at to for by we ze oraz na do od po za pod nad przy dla ds nr im rzecz "
    "spraw "
    "adw alebo aux avec bij con cu dans del della des di dos een el em en et fuer fur ine "
    "inne inych mit nel niz no och og ohne ou par per por pour sans sous sur those tra una und "
    "une voor with"
)
FOREIGN = _fold("de du la le les der zur il lo dei dell delle si van")
GENERIC = FUNCTION | frozenset(
    normalize(word)
    for word in "ul ulica al aleja os pl lok m ap apt st ave blvd rd dr ln ct suite unit "
    "street avenue road skr skrytka skrytki poczt pocztowa pocztowej box http https www "
    "begin end private public key rsa ec openssh pgp "
    "pan pani panu panem panią pana panie mr mrs ms miss mx prof inż mgr lek hab ur św "
    "lat lata year years old".split()
)
ORG_GENERIC = FUNCTION | FOREIGN
MAIL = frozenset(
    "com net org eu pl de uk gmail yahoo hotmail outlook icloud proton protonmail aol live msn "
    "comcast gmx wp onet interia o2 ukr email mail example test invalid "
    "app att blog edu fastmail fm fr gov io poczta przyklad ru verizon ws yandex "
    "me gazeta op tlen zoho ymail co btinternet".split()
)


TITLES = frozenset(
    normalize(word)
    for word in "pan pani panu panem panią pana panie mr mrs ms miss mx sir rev hon dr prof inż "
    "mgr lek med n hab mec adw r pr prok ks abp hr prał płk ppłk por kpt sędzia sędziego sędziemu "
    "sędzią sędzio ssr ssa sso "
    "mecenas mecenasa mecenasowi mecenasem adwokat adwokata adwokatowi adwokatem radca radcy "
    "radcą radcę doktor doktora doktorowi doktorem prokurator prokuratora prokuratorowi "
    "prokuratorem komornik komornika komornikowi komornikiem notariusz notariusza notariuszowi "
    "notariuszem przewodniczący przewodniczącego sprawozdawca sprawozdawcy spr "
    "judge justice magistrate officer sgt sergeant capt captain lt lieutenant col colonel cpl "
    "corporal det detective insp inspector attorney counsel lord lady dame sheriff sen senator "
    "rep gov governor mayor adv cllr".split()
)
SUFFIXES = frozenset("jr sr ii iii iv esq md phd".split())
PARTICLES = frozenset("van von de der den da la di del".split())
EXTENSIONS = frozenset("wewn ext tel".split())
MARKERS = frozenset(
    normalize(word)
    for word in "ul ulica ulicy al aleja alei os pl nr lok m ap apt skr skrytka skrytki poczt "
    "pocztowa pocztowej box suite unit ste st ave blvd rd dr ln ct bl kl fl bldg".split()
)
STREET_TYPES = GENERIC | frozenset(
    normalize(word)
    for word in "lane drive court place terrace boulevard way circle parkway row crescent plaza "
    "square highway pike dr ln ct pl ter terr blvd cir pkwy plz sq hwy "
    "ulicy ulicę alei aleję alejach plac placu placem osiedle osiedla osiedlu rondo ronda rondzie "
    "skwer skweru skwerze szosa szosy szosie szosą bulwar bulwaru bulwarze wybrzeże wybrzeża "
    "wybrzeżu rond skw bulw wyb wybrz "
    "lokal lokalu lokalem bl blok bloku kl klatka klatki klatce apartament apartamentu "
    "apartamencie mieszkanie mieszkania mieszkaniu budynek budynku budynkiem apartment ste floor "
    "fl bldg center centre rue calle straße strasse via".split()
)

MONTH_NUMBERS = {
    normalize(month): number
    for names in (
        "stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października "
        "listopada grudnia",
        "styczeń luty marzec kwiecień maj czerwiec lipiec sierpień wrzesień październik listopad "
        "grudzień",
        "january february march april may june july august september october november december",
        "jan feb mar apr may jun jul aug sep oct nov dec",
    )
    for number, month in enumerate(names.split(), 1)
} | {"sept": 9}
LONG_CODES = frozenset(
    "21 22 23 24 25 26 29 35 37 38 42 50 59 67 68 69 80 85 87 88 96 97 99".split()
)

CURRENCY = frozenset(
    normalize(word)
    for word in "zł złotych złote złoty złotego gr groszy grosze pln eur euro euros usd gbp chf "
    "dollar dollars dolarów cent cents pound pounds pence tys mln mld "
    "tysiąc tysiące tysięcy milion miliony milionów miliard miliardy miliardów "
    "thousand million billion k m bn".split()
)
NUMERALS = _fold(
    "zero jeden jedna jedno jednego jednej jednemu jedną dwa dwie dwóch dwu dwom dwoma trzy trzech "
    "trzem trzema cztery czterech czterem czterema pięć pięciu pięcioma sześć sześciu sześcioma "
    "siedem siedmiu siedmioma osiem ośmiu ośmioma dziewięć dziewięciu dziewięcioma dziesięć "
    "dziesięciu jedenaście jedenastu dwanaście dwunastu trzynaście trzynastu czternaście "
    "czternastu piętnaście piętnastu szesnaście szesnastu siedemnaście siedemnastu osiemnaście "
    "osiemnastu dziewiętnaście dziewiętnastu dwadzieścia dwudziestu trzydzieści trzydziestu "
    "czterdzieści czterdziestu pięćdziesiąt pięćdziesięciu sześćdziesiąt sześćdziesięciu "
    "siedemdziesiąt siedemdziesięciu osiemdziesiąt osiemdziesięciu dziewięćdziesiąt "
    "dziewięćdziesięciu sto stu dwieście dwustu trzysta trzystu czterysta czterystu pięćset "
    "pięciuset sześćset sześciuset siedemset siedmiuset osiemset ośmiuset dziewięćset "
    "dziewięciuset one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy "
    "eighty ninety hundred"
)
DATE_TAILS = frozenset({"r", "roku"})
DATE_LEADS = frozenset({"dzien", "dnia", "dniu", "dniem", "dated"})
LEAD_PREPOSITIONS = frozenset({"z", "ze", "w"})
DATE_FRAME = _fold(
    "day mid early late kwartał kwartale kwartału kwartałem kwartały godz godzina godziny godzinie "
    "godzinę początek początku początkiem koniec końca końcu połowa połowy połowie połową"
)


LABELS = frozenset(
    (
        "Osoba|Firma|Data|Miejscowość|Adres|Telefon|Email|URL|PESEL|IBAN|NIP|REGON|Kwota|Paszport|"
        "Kod Pocztowy|Adres IP|Adres MAC|Numer KRS|Numer VIN|Numer KSeF|Prawo Jazdy|Dowód Osobisty|"
        "Księga Wieczysta|Karta Kredytowa|Działka Ewidencyjna|Sygnatura Sprawy|Token Dostępowy|"
        "Nr rejestracyjny|Profil społecznościowy"
    ).split("|")
)
PLACEHOLDER_TYPES = frozenset(
    (
        "aadhaar aba abbreviation abn account acn address adm adres adresy age akt aktu alias "
        "amount api attribute au auth authority authorization aws bank bankowe bearer belief "
        "beneficiary bic biometric birth bitcoin blood body brand ca canada card case central "
        "certificate cited city claim cn code company condition connection contact cookie "
        "coordinate coordinates country county court credit criminal crypto currency customer "
        "cvv dane data date debit device diagnosis dob document dokumentow dokumentu doreczenia "
        "dowod dowodu driver drivers driving dzialek dzialka e education ein email employee "
        "employment env eponym ethnic ethnicity eu extension face facility fax fin financial "
        "firm firma firmy first gender generic geo github gmina gps gstin handle health "
        "hospital hostname http i iban id identifier identifying identyfikatory imie imiona "
        "in income initials inne insolvency instytucja instytucje insurance internal ip ipv4 "
        "ipv6 itin jazdy jwt karta karty key kod kody konta konto krs ksef kw kwoty label "
        "land language last last4 level licence license link loc location login lookalike mac "
        "mail masked mbi med medical medicare medication medyczne member membership miasta "
        "miasto miejsce miejscowosc mobile money mrz name national nazwiska nazwisko ng nhs "
        "ni nin nino nip npi nr nric nrp number numer numery occupation o of offence office "
        "official online openssh opinion or org organization orientation origin osoba other "
        "over89 pan parcel passport password paszport paszportow paszportu payment pem per "
        "person personal pesel ph phone photo pin pl plan plate platnicze pobytu pocztowe pocztowy "
        "podatkowy political postal postcode prawa prawo prescription prior private procenty "
        "professional profile proper prosecutor provider pub public race record redacted ref "
        "reference referral region register registration regon rej rejestracja rejestracyjne "
        "rejestracyjny rejestrowy religion religious representative resident resolution role "
        "routing secret security seed sekret sexual sexuality sg signature signed sin sk "
        "social sole sort sprawy ssn state status street string surname swift sygn sygnatury "
        "szczegolne tabl tablice tax telefon telefonu telephone tfn time tin title token town "
        "tracking trade trader traffic type uen uk umid union unique uprawnien ur url urodzenia "
        "us usc user username uuid vat vehicle view vin voter wallet watermark with www za zdrowie "
        "zdrowiu zip znak"
    ).split()
)
