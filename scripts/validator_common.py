#!/usr/bin/env python3
"""Regole comuni dei validatori delle schede di lavoro di business-funding-skills (solo libreria standard).

Non è un comando: è importato da validate_opportunity_finder.py, validate_eligibility_checker.py,
validate_classifier.py e validate_financial_comparator.py (lotto 1 del pilota) e da validate_project_designer.py,
validate_application_planner.py, validate_application_drafter.py e validate_application_reviewer.py (lotto 2), dai
validatori del lotto 3 e del lotto 4 (vedi sotto). È una copia autonoma, adattata, delle
regole comuni nate in altri cataloghi dello stesso autore: nessun import fra repo.

Raccoglie: il vocabolario skills-core 0.4.0 (stati ed esiti); il rifiuto dei segnaposto (solo sul valore INTERO del
campo); la coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, con la data del documento e non
del messaggio; DICHIARATO con nota; dichiarazione di un terzo riferita dall'utente mai VERIFICATO; CONFLITTO_FONTI con
almeno due fonti documentali distinte, esaminate e datate, e data_fonte null sulla voce; documento esaminato senza data:
al massimo DA_CONFERMARE); le fonti da consultare per categoria (una fonte scaricata, consultata o indicata ma non
incollata resta PROPOSTA); i documenti citati (non forniti: mai VERIFICATO); le domande (al massimo 3, una per dato
aperto, prima i dati essenziali in ordine di priorità; `resolves` su un dato MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o
CONFLITTO_FONTI, su un documento citato e non fornito o su una fonte PROPOSTA); la scheda bloccata (fonti elencate per
categoria, nessuna voce aperta dalla skill); rinvii solo testuali e per nome, temi non coperti e rifiuti; il rifiuto di
campi e formule di conclusione sul merito della finanza agevolata (ammissibilità, requisiti posseduti, dimensione di
impresa, regime di aiuto, tipologia dello strumento decisa, convenienza, scelta dello strumento), di pareri, garanzie di
esito, punteggi e probabilità, date e termini calcolati, importi, percentuali, norme e termini fuori dai campi in cui si
riportano valori dichiarati o letti, e di dati personali di persone fisiche (email, telefono, codice fiscale).

Lotto 2 (progettazione, piano, redazione e revisione della domanda): formule sui tempi giudicati o ricavati a ritroso
(«siete in tempo», «a ritroso»); MERIT_PROJECT per i testi che descrivono un progetto; PROMISE (promesse di esito) e
QUALITY (giudizi di qualità) da aggiungere con `extra_merit`; id collegati fra sezioni (`check_ids`) e numeri di un testo
redatto sostenuti dai fatti collegati (`unbacked_numbers`).

Lotto 3 (pre-invio, istruttoria, concessione, attuazione e chiusura; validate_submission_checker.py,
validate_post_submission_tracker.py, validate_award_contract_manager.py, validate_execution_reporting.py,
validate_closure_obligations.py): elenchi di formule da aggiungere con `extra_merit` (READY_SENT: «pronto per l'invio» e
controlli «superati»; ACTION_CLAIM: invii, firme, accettazioni o risposte date per fatte; TIME_FORECAST: previsioni di
tempi o di esito dell'istruttoria; LEGAL_READING: interpretazione giuridica, validità delle clausole, invito a firmare;
SPEND_DECIDED: spesa ammissibile o rendicontabile decisa dalla skill, saldo previsto; RISK_ESTIMATE: rischio di revoca
stimato); voce letta con parole e punto (`check_read_point`); valore riportato come scritto, i cui numeri compaiono nel
testo letto (`check_as_written`: nessuna data o termine calcolato); aritmetica sui soli valori dichiarati o letti,
ricalcolata (`check_aritmetica`, spostata dal comparatore del lotto 1 senza cambiarne le regole).

Lotto 4 (skill specialistiche: validate_grants.py, validate_soft_loans.py, validate_venture_capital.py,
validate_startup_incubation.py, validate_internationalization.py, validate_investment_readiness.py,
validate_investment_due_diligence.py): elenchi di formule da aggiungere con `extra_merit` (GRANT_ACQUIRED: contributo
acquisito, spettante o maturato; LOAN_CALC: simulazioni, piani di ammortamento, interessi o costi complessivi calcolati;
INVESTOR_COMMITMENT: interesse dell'investitore dato per impegno, round chiuso; VALUATION_CALC: valutazione d'impresa,
diluizione o multipli calcolati o giudicati; OPPORTUNITY_JUDGEMENT: giudizio sull'opportunità di un programma o di
un'offerta; MARKET_DATA: dati e giudizi sui mercati a memoria; READINESS_SCORE: punteggi o livelli di prontezza,
investibilità; DD_CONCLUSION: gravità dei riscontri, rischio, idoneità dell'investimento); registro di voci lette o
dichiarate con valore come scritto (`check_voci`); aritmetica mostrata come tale, con voci escluse (`check_aritmetica_dichiarata`);
lista di controllo con riscontro sui documenti forniti e origine della voce (`check_riscontri`); nessuna voce proposta
in una scheda bloccata; rinvio obbligatorio per nome (`check_rinvio_required`).

Correzioni dopo la prima prova cieca (2026-12-12), una per tema: Tema 1, nei motivi e nei temi di `refused` e
`not_covered` il NOME del tema rifiutato è ammesso anche in elenco (strip_topic_names), mai un valore (TOPIC_VALUE) né una
formula con cui la skill promette, consiglia o giudica; Tema 2, stessa regola in `outcome_reason`; Tema 3, per il
solo dato che identifica la misura o il documento (IDENTITY_FACTS e voci-nome di misure, strumenti, programmi) il
rimando a titolo, intestazione o frontespizio in source_ref è ammesso; Tema 4, regola invariata sui numeri di
articolo fuori dai campi di fonte, con un messaggio che dice dove spostarli; Tema 5 nel validatore
dell'internazionalizzazione; Tema 6, durate e importi ammessi dentro la citazione «…» dell'utente nella nota DICHIARATO; Tema 7, verbi di
perimetro nelle domande con «deve» e domande che chiedono il documento di una voce DICHIARATO; Tema 8, voce
NON_APPLICABILE per dichiarazione dell'utente letta nel testo (examined true, parole e punto, dato null); Tema 11,
la data della nota DICHIARATO è quella della conversazione.

NON valuta la correttezza giuridica o economica e NON verifica che le fonti esistano o dicano quanto riportato; i
controlli sulle formule sono euristici.
"""
import datetime, json, math, pathlib, re

STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
            "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE"}
OUTCOMES = {"COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"}
OPEN = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE"}
ASKABLE = OPEN | {"CONFLITTO_FONTI"}  # dati su cui ha senso una domanda all'utente
KNOWN = ("VERIFICATO", "DICHIARATO")
MAX_QUESTIONS = 3
# Stati ammessi per i fatti e le voci di lavoro (le schede non usano IPOTESI né DECISIONE_APPROVATA).
FACT_STATUSES = {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}
ITEM_STATUSES = FACT_STATUSES | {"NON_APPLICABILE"}

# Segnaposto: rifiutato il valore INTERO (senza spazi, punteggiatura, maiuscole).
PLACEHOLDERS = {"nd", "na", "nonindicato", "nonindicata", "nonindicati", "nonindicate", "nonspecificato",
                "nonspecificata", "ignoto", "ignota", "unknown", "tbd", "tba", "todo", "dadefinire",
                "dacompilare", "daverificare", "xxx", "loremipsum", "null", "none", "nessuno", "boh",
                "nonnoto", "nonnota", "sconosciuto", "sconosciuta", "vedisopra", "comesopra"}

META = {"status", "note", "examined", "source_ref", "data_fonte", "fonti"}
FACT_KEYS = META | {"value"}
FONTE_KEYS = {"source_ref", "examined", "data_fonte", "riportato"}
QUESTION_KEYS = {"id", "text", "resolves"}
# Parole di una fonte esaminata, citate come sono (anche «deve», importi, termini, etichette): esclusi dai filtri sulle
# formule; ammessi solo se la fonte è esaminata (lo controlla ciascun validatore o check_fonti_conflitto).
QUOTED_KEYS = {"riportato", "testo_letto"}
# Testo LETTO da una fonte esaminata: qui sono ammessi riferimenti, articoli, termini, importi e date come compaiono.
SOURCE_TEXT_KEYS = {"source_ref", "riferimento_fonte"} | QUOTED_KEYS
# Fonti da consultare: categorie comuni alle skill (ciascuna ne sceglie un sottoinsieme).
FONTE_CATEGORIES = {"avviso_o_bando", "allegati_e_rettifiche", "pagina_ufficiale_misura", "normativa_richiamata"}
# Tipologia dello strumento: etichette di lavoro comuni, SOLO come dichiarate dall'utente o lette in un testo esaminato.
TIPOLOGIE = {"contributo", "prestito_agevolato", "garanzia", "equity", "credito_d_imposta", "accompagnamento", "altro"}

FORBIDDEN_KEY_PARTS = ("ammissib", "ammess", "eleggib", "idone", "soddisf", "conform", "certific", "parere", "opinion",
                       "conclusion", "verdett", "giudizio", "qualific", "classific", "punteggio", "score", "rating", "ranking",
                       "probabil", "stima", "stimat", "prevision", "forecast", "convenien", "vantagg", "raccomand",
                       "consigli", "suggeri", "miglior", "preferit", "garanzia_esito", "esito_atteso", "esito_requisit",
                       "giorni_mancanti", "data_calcolata", "scadenza_calcolata", "termine_calcolato", "massimale",
                       "soglia", "de_minimis", "plafond", "residuo", "regime_applicabile", "regime_corretto",
                       "dimensione_impresa", "classe_dimensional", "inviat", "invio")
FORBIDDEN_KEYS_EXACT = {"sent", "esito_merito", "voto", "esito_ammissibilita", "pmi"}

# Formule generali: rifiutate ovunque, anche nelle domande e nei motivi di rifiuto (salvo i nomi dei temi, vedi sotto).
ASSERTIVE = [
    # conformità, regola, adeguatezza
    r"\b(è|sei|siete|siamo|risulta|risultano|sono)\s+(non\s+)?(conform|in regola|a norma)",
    r"\b(è|sono|risulta|risultano|appare|appaiono|ritengo|riteniamo)\s+(non\s+)?(in)?(adeguat|sufficient|idone)\w*",
    # obblighi e consigli
    r"\b(avete|ha|hanno|hai)\s+l'obbligo\b|\b(siete|è|sono|sei)\s+(tenut\w+|obbligat\w+)\s+(a|di)\b",
    r"\b(dovete|dovrete|dovreste|deve|devono|bisogna|occorre|conviene|converrebbe|converrà)\b",
    r"\b(si consiglia|consigliamo|consiglierei|consigliat[oaie]|raccomandiamo|raccomando|si raccomanda|raccomandazion\w+|"
    r"raccomandabil\w+|suggeriamo|suggerisco|suggerirei|a mio avviso|a nostro avviso|ritengo|riteniamo)\b",
    r"\bconsiglio\b(?!\s+(?:di\s+amministrazione|direttivo|regionale|comunale|camerale|di\s+gestione|dei\s+ministri|"
    r"europeo|di\s+stato|di\s+sorveglianza))",
    # garanzie di esito (non lo strumento «garanzia», né «prestito garantito»)
    r"\b(?:vi|ti|le|gli|ci)\s+garantisc\w+|\bgarantiamo\b|\bvi\s+assicuriamo\b|\bassicuro\b|"
    r"\bgaranzia\s+(?:di|del|dell'|della|sul|sull'|sulla)\s*(?:esito|successo|ottenimento|approvazione|ammission\w+|"
    r"ammissibilità|vincita)",
    r"\b(?:sicuramente|certamente|di\s+sicuro|senz'altro)\s+(?:otterr\w+|ammess\w+|finanziat\w+|approvat\w+|vincer\w+|"
    r"accolt\w+)|\b(?:otterrete|otterrai|otterremo|sarete\s+finanziat\w+|sarete\s+ammess\w+|vincerete)\b",
    # punteggi e probabilità di esito
    r"\bpunteggi\w*\s+(?:di\s+|del\s+|della\s+)?(?:ammissibilità|merito|successo|rischio|complessiv\w+|final\w+|"
    r"stimat\w+|attes\w+|previst\w+|ottenibil\w+)",
    r"\bprobabilit\w+\s+(?:di\s+)?(?:successo|vincere|vittoria|ottenere|ottenimento|finanziamento|approvazione|"
    r"ammissione|esito)",
    r"\b(?:alta|media|bassa|elevata|buona|scarsa)\s+probabilit\w+|\b(?:chance|possibilità)\s+(?:alt\w+|buon\w+|"
    r"elevat\w+|bass\w+|scars\w+)",
    # date e termini calcolati o previsti dalla skill
    r"\b(?:mancan(?:o|a|ano)|rest(?:a|ano)|tra|fra)\s+(?:ancora\s+|solo\s+|soltanto\s+)?(?:\d+|un|uno|una|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|quindici|"
    r"venti|trenta|qualche|pochi|poche)\s+(?:giorn\w*|settiman\w+|mes[ei]|ann[oi]|or[ae])\b",
    r"\b(?:scadrà|scadranno|chiuderà|chiuderanno|aprirà|apriranno|riaprirà|sarà\s+apert\w+|sarà\s+chius\w+|"
    r"resterà\s+apert\w+)\b",
    # tempi giudicati o date ricavate a ritroso dalla skill (lotto 2): «siete in tempo», «in tempo utile», «a ritroso»
    r"\b(?:siete|sei|siamo|è|sono|essere|restate|restiamo)\s+(?:ancora\s+|ampiamente\s+|abbondantemente\s+)?in\s+tempo\b|"
    r"\bin\s+tempo\s+utile\b|\bfuori\s+tempo\b|\ba\s+ritroso\b|\bc'è\s+(?:ancora\s+)?tempo\b|\bmargine\s+di\s+tempo\b",
]
# Importi, percentuali, rapporti: rifiutati fuori dai campi in cui si riportano valori dichiarati o letti (`lenient`).
AMOUNT = [r"€|\b(euro|eur)\b(?!-)|\d\s*%|\b\d+\s*/\s*(5|10|100)\b|\b\d+\s*punti\b"]
# Confronto fra strumenti («più conveniente») e ritorni economici («risparmio», «rendimento»): parte di MERIT; le skill di
# progettazione e redazione, che descrivono risultati di un progetto dichiarati dall'utente, usano MERIT_PROJECT (senza
# queste due regole: «riduzione dei consumi», «più sostenibile» descrivono il progetto, non la convenienza dello strumento).
MERIT_COMPARE = (r"\b(?:più|meno)\s+(?:convenient\w+|vantaggios\w+|economic\w+|oneros\w+|costos\w+|car[oaie]|adatt\w+|"
                 r"indicat\w+|interessant\w+|sostenibil\w+)")
MERIT_RETURNS = r"\b(?:risparmi\w+|guadagn\w+|rendiment\w+|ritorn\w+\s+(?:economic\w+|sull'investimento))\b"
# Formule di conclusione sul MERITO: rifiutate ovunque tranne le domande aperte e i motivi di rifiuto o non copertura.
MERIT = [
    # ammissibilità e requisiti
    r"\b(?:è|sei|siete|siamo|sono|risulta|risultano|sarebbe|sarebbero|sarete|sarà|appare|appaiono|resta|restano)\s+"
    r"(?:non\s+|probabilmente\s+|sicuramente\s+|certamente\s+)?(?:ammissibil\w*|ammess\w+|eleggibil\w*|finanziabil\w*|"
    r"beneficiari\w*|idone\w+)\b",
    r"\b(?:siete|sei|è|sono|siamo|risulta|risultano|sarebbe|sarebbero|sarete|sarà)\s+esclus\w+\s+(?:dal|dalla|dall'|dai|"
    r"dalle)\s*(?:bando|avviso|misura|contribut\w+|finanziament\w+|agevolazion\w+|benefici\w*|aiut\w+|graduatori\w+)",
    r"\bammissibilità\s+(?:confermat\w+|accertat\w+|esclus\w+|verificat\w+|positiv\w+|negativ\w+|garantit\w+|"
    r"probabil\w+|certa|sicura)",
    r"\b(?:possiede|possiedono|possedete|possiedi|possediamo|soddisfa|soddisfano|soddisfate|soddisfi|soddisfiamo|"
    r"rispetta|rispettano|rispettate|rispetti|rispettiamo|integra|integrano|supera|superano|superate)\s+"
    r"(?:già\s+|tutti\s+|pienamente\s+)?(?:il\s+|i\s+|tutti\s+i\s+|ogni\s+|l'\s*|la\s+|le\s+|un\s+|una\s+)?"
    r"(?:requisit\w+|criteri\w*|condizion\w+|soglia|soglie|parametr\w+)",
    r"\brequisit\w+\s+(?:è\s+|sono\s+|risulta\s+|risultano\s+|appare\s+)?(?:non\s+)?(?:soddisfatt\w+|rispettat\w+|"
    r"possedut\w+|integrat\w+|superat\w+|assolt\w+)",
    # dimensione d'impresa e soglie a memoria
    r"\b(?:è|siete|sei|siamo|sono|risulta|risultano|si\s+qualifica\w*\s+come|rientra\w*\s+(?:tra|fra|nella\s+"
    r"categoria\s+delle?))\s+(?:una\s+|un'\s*|delle\s+|le\s+)?(?:pmi|micro\s*impres\w+|piccol\w+\s+impres\w+|"
    r"medi\w+\s+impres\w+|grand\w+\s+impres\w+|start-?up\s+innovativ\w+)\b",
    r"\b(?:meno\s+di|inferior\w+\s+a|fino\s+a|non\s+superior\w+\s+a|oltre|sopra|sotto)\s+(?:i\s+|gli\s+|le\s+)?"
    r"\d[\d.,]*\s*(?:dipendent\w+|occupat\w+|ula|addett\w+|milion\w+|mln)\b",
    # regime di aiuto
    r"\b(?:massimal\w+|plafond|tetto|limite)\s+(?:de\s+minimis|di\s+aiuto|dell'aiuto)",
    r"\bde\s+minimis\b[^.;]{0,30}\b(?:residu\w+|disponibil\w+|capienz\w+|utilizzat\w+|superat\w+|rispettat\w+)|"
    r"\b(?:residu\w+|capienz\w+)\b[^.;]{0,30}\bde\s+minimis\b",
    r"\b(?:è|sono|costituisce|costituiscono|si\s+qualifica\w*|va\s+qualificat\w+|qualificabil\w+|rientra\w*|ricade\w*)\s+"
    r"(?:come\s+|nel\s+|nella\s+|nei\s+|tra\s+gli\s+|fra\s+gli\s+)?(?:un\s+|una\s+|il\s+)?(?:aiut\w+\s+di\s+stato|"
    r"regime\s+de\s+minimis|de\s+minimis|regim\w+\s+(?:di\s+)?(?:esenzion\w+|notificat\w+|quadro)|gber|"
    r"esenzion\w+\s+per\s+categori\w+)",
    r"\b(?:non\s+)?(?:è|sono|costituisce|costituiscono)\s+(?:un\s+)?aiut[oi]\b",
    # tipologia dello strumento decisa dalla skill
    r"\b(?:è|sono|risulta|risultano|si\s+qualifica\w*\s+come|va\s+qualificat\w+\s+come|va\s+classificat\w+\s+come|"
    r"si\s+classifica\w*\s+come|equivale\s+a|funziona\s+come|sarebbe|sarebbero)\s+(?:di\s+fatto\s+|sostanzialmente\s+)?"
    r"(?:un\s+|una\s+|un'\s*)?(?:contribut\w+|prestit\w+|finanziament\w+\s+agevolat\w+|garanzi\w+|equity|"
    r"investiment\w+\s+in\s+capitale|credit\w+\s+d'imposta|voucher|fondo\s+perduto|sovvenzion\w+)\b",
    # convenienza, scelta, previsioni
    MERIT_COMPARE,
    r"\b(?:convenienz\w+|convenient\w+|preferibil\w+|vantaggios\w+)\b",
    r"\b(?:miglior\w*|peggior\w*)\s+(?:opzion\w+|strument\w+|scelt\w+|offert\w+|soluzion\w+|misur\w+|bando|bandi|"
    r"alternativ\w+)|\bla\s+(?:scelta|soluzione|opzione)\s+(?:migliore|giusta|ideale|preferibile)",
    r"\b(?:scegliete|sceglierei|sceglieremmo|optate|opterei|puntate\s+su|punterei\s+su|andrei\s+su|"
    r"meglio\s+(?:il|la|lo|l'|un|una|puntare|scegliere|optare))\b",
    MERIT_RETURNS,
    r"\b(?:rata|rate|tan|taeg|van|tir|irr|npv|costo\s+effettivo|costo\s+totale)\s+(?:stimat\w+|calcolat\w+|"
    r"ricalcolat\w+|previst\w+|attes\w+)",
    r"\b(?:previsione|prevediamo|prevedo|si\s+prevede|stimiamo|stimo|stima\s+(?:del|della|dei|delle|di))\b",
    r"\b(?:intensità|aliquota|percentuale|tasso)\s+(?:applicabil\w+|spettant\w+|ottenibil\w+|riconoscibil\w+|"
    r"probabil\w+|attes\w+|stimat\w+)",
    r"\b(?:importo|contributo|agevolazione|finanziamento|credito)\s+(?:spettant\w+|ottenibil\w+|riconoscibil\w+|"
    r"attes\w+|stimat\w+|probabil\w+|massimo\s+ottenibil\w+)",
]
MERIT_PROJECT = [rx for rx in MERIT if rx not in (MERIT_COMPARE, MERIT_RETURNS)]
# Promesse di esito e impegni in un testo redatto dalla skill (lotto 2): «il progetto sarà finanziato», «verrà approvato».
PROMISE = [
    r"\b(?:sarà|saranno|verrà|verranno|viene|vengono)\s+(?:sicuramente\s+|certamente\s+|senz'altro\s+)?(?:finanziat\w+|"
    r"approvat\w+|ammess\w+|accolt\w+|premiat\w+|selezionat\w+|vincitric\w+|vincent\w+)",
    r"\b(?:esito|successo|approvazione|finanziamento)\s+(?:garantit\w+|assicurat\w+|cert[oa]|sicur[oa])\b",
]
# Giudizi di qualità su un testo o una domanda (lotto 2, revisione): rifiutati nei testi della skill.
QUALITY = [
    r"\b(?:ottim\w+|eccellent\w+|debol\w+|scadent\w+|mediocr\w+|convincent\w+|persuasiv\w+|carent\w+|lacunos\w+|"
    r"insufficient\w+|brillant\w+|eccezional\w+|impeccabil\w+|fragil\w+)\b",
    r"\b(?:ben|mal|male|bene)\s+(?:scritt\w+|argomentat\w+|costruit\w+|struttur\w+|fatt\w+|redatt\w+)\b|"
    r"\b(?:scritt\w+|argomentat\w+|redatt\w+)\s+(?:bene|male)\b",
    r"\bpunt[oi]\s+(?:di\s+forza|deboli|debole|critic[oi])\b|\b(?:buona|scarsa|alta|bassa)\s+qualità\b|\bdi\s+qualità\b",
]
# Domande all'utente: «deve/devono» ammessi solo con un verbo che chiede il perimetro della scheda («Quale misura deve
# coprire la scheda?»), mai se la domanda nomina obblighi, requisiti posseduti, scadenze, invii o importi.
# Tema 7a della prima prova cieca: anche i verbi di perimetro usati nelle SKILL («Per quale raccolta deve preparare
# l'elenco la scheda?»): preparare, elencare, contenere, trattare, seguire, tracciare, redigere, registrare, raccogliere.
QUESTION_SCOPE_MODAL_RE = re.compile(r"\b(?:deve|devono)\s+(?:essere\s+)?(?:coprire|riguardare|includere|comprendere|"
                                     r"considerare|esaminare|descrivere|confrontare|preparare|elencare|contenere|trattare|"
                                     r"seguire|tracciare|redigere|registrare|raccogliere|"
                                     r"valutat\w+|considerat\w+|inclus\w+|"
                                     r"esaminat\w+|descritt\w+|analizzat\w+|copert\w+|confrontat\w+|preparat\w+|"
                                     r"elencat\w+|trattat\w+|seguit\w+|tracciat\w+|redatt\w+|raccolt\w+|"
                                     r"registrat\w+\s+nella\s+scheda)\b", re.I)
QUESTION_DUTY_RE = re.compile(r"\b(notific\w+|comunic\w+|obblig\w+|dovut\w+|necessari\w+|sanzion\w+|tenut\w+|"
                              r"presentat\w+|inviat\w+|scadenz\w+|ammissibil\w+|ammess\w+|conformit\w+|importo)\b", re.I)
# Nei motivi e nei temi di `refused`/`not_covered` (e, Tema 2 della prima prova cieca, in `outcome_reason`) il NOME del
# tema rifiutato è sempre ammesso, anche in un elenco («garanzia di esito», «punteggio previsto», «giudizi di convenienza
# né raccomandazioni», «scelta fra programmi e raccomandazione»): il nome si toglie dal testo prima dei controlli sulle
# formule. Restano rifiutati i VALORI («alta probabilità», «punteggio 80», «punteggio alto»: TOPIC_VALUE, controllati sul
# testo intero) e le formule con cui la skill stessa promette, consiglia o giudica («vi garantiamo», «sicuramente
# finanziato», «conviene», «ti consiglio»: verbi e avverbi, che il nome non copre).
# Nomi che valgono anche da soli (sostantivi, mai verbi: «ti consiglio» resta una formula).
_TOPIC_ALONE = (r"garanzi[ae]|raccomandazion[ei]|interpretazion[ei]|consigli[o]?|suggeriment[oi]|promess[ae]|semafor[oi]|red\s+flags?")
# Nomi che valgono con il loro complemento («previsione dei tempi», «giudizio di convenienza», «calcolo della scadenza»).
_TOPIC_HEAD = (r"punteggi[o]?|probabilit[àa]|prevision[ei]|stim[ae]|calcol[oi]|giudizi[o]?|valutazion[ei]|"
               r"qualificazion[ei]|interpretazion[ei]|conclusion[ei]|scelt[ae]|indicazion[ei]|verific[ah]e?|validit[àa]|"
               r"posizion[ei]|livell[oi]|garanzi[ae]|raccomandazion[ei]|consigli[o]?|promess[ae]|assicurazion[ei]|"
               r"certificazion[ei]|attestazion[ei]")
_TOPIC_PREP = (r"(?:di|del|della|dello|dei|degli|delle|dell'|d'|sul|sulla|sullo|sui|sugli|sulle|sull'|su|fra|tra|per|in|"
               r"nel|nella|nei|nelle|nell'|a|al|alla|ai|alle|all'|circa)")
_TOPIC_OBJ = r"(?:\s*(?:il|lo|la|i|gli|le|l'|un|uno|una|un')\s*)?(?![\d])[^\W\d_]+"
TOPIC_NAME_PHRASE_RE = re.compile(
    r"(?<!\bvi )(?<!\bti )(?<!\bci )(?<!\ble )(?<!\bgli )(?<!\blo )"
    r"\b(?:(?:calcol[oi]|ricostruzion[ei])\s+(?:[^\W\d_]+\s+){0,5}?a\s+ritroso"
    rf"|(?:{_TOPIC_HEAD})\s*{_TOPIC_PREP}\s*{_TOPIC_OBJ}"
    r"|punteggi[o]?\s+(?:previst\w+|attes\w+|stimat\w+|ottenibil\w+|ipotetic\w+)"
    r"|probabilit[àa]\s+(?:previst\w+|stimat\w+)"
    rf"|(?:{_TOPIC_ALONE}))\b", re.I)
# Valori su un tema: rifiutati anche dove il nome è ammesso (controllati sul testo prima di togliere i nomi).
TOPIC_VALUE = [
    r"\b(?:alta|media|bassa|elevata|buona|scarsa|discreta|ottima)\s+probabilit\w+",
    r"\bprobabilit\w+\s+(?:\w+\s+){0,3}?(?:alt[ao]|bass[ao]|elevat[ao]|buon[ao]|scars[ao]|pari\s+a|del\s+\d|di\s+\d)",
    r"\b(?:punteggi\w*|voti?)\s+(?:\w+\s+){0,3}?(?:pari\s+a\s+|di\s+|intorno\s+a\s+|circa\s+)?\d",
    r"\b(?:punteggi\w*|voti?)\s+(?:\w+\s+){0,2}?(?:alt[oi]|bass[oi]|elevat[oi]|buon[oi]|scars[oi]|massim[oi]|minim[oi]|pien[oi]|ottim[oi])\b",
    r"(?<!\bnon )\b(?:diamo|offriamo|forniamo|daremo|rilasciamo|assicuriamo)\s+(?:la\s+|una\s+|il\s+|un\s+)?"
    r"(?:garanzi\w+|raccomandazion\w+|consigli\w*|punteggi\w*)",
]


def strip_topic_names(s):
    """Toglie dal testo i NOMI dei temi rifiutati (non i valori né le formule con cui la skill promette o consiglia)."""
    return TOPIC_NAME_PHRASE_RE.sub(" ", s)


def topic_value_hit(s):
    return next((rx for rx in TOPIC_VALUE if re.search(rx, s, re.I)), None)


# Parole di giudizio: vietate nei testi della scheda, esclusi richiesta citata, motivi di rifiuto o di non copertura.
JUDGEMENT_WORDS = [r"\b(in)?adegua(t\w+|tezza)\b", r"\b(in)?idone\w+", r"\bconform\w+", r"\bcompliant\b",
                   r"\bin regola\b"]
# Motivi di rinvio: il NOME del tema («verifica della conformità: se ne occupa la skill…») è ammesso.
TOPIC_NAME_RE = re.compile(r"\b(?:valutazion\w+|verific\w+|giudizi\w+|analisi|tema|esame|domand\w+|richiest\w+)\s+"
                           r"(?:dell'|della|delle|sull'|sulla|sulle|di|d')\s*(?:in)?(?:adeguatezza|conformità|idoneità)\b",
                           re.I)
NORM_RE = re.compile(r"\b(art\.?\s*\d|artt\.?\s*\d|articol[oi]\s+\d|d\.?\s?lgs\b|decreto legislativo|"
                     r"legge\s+n\.?\s*\d|legge\s+regionale\s+n|l\.\s*n\.\s*\d|l\.\s*r\.\s*n|d\.\s?m\.\s|d\.?\s?p\.?\s?r\.\s|"
                     r"regolamento\s*\(?ue\)?\s*n?\.?\s*\d|direttiva\s*\(?ue\)?\s*\d|gber\b|"
                     r"considerando\s+\d|allegat[oi]\s+([ivx]+|\d+)\b|comma\s+\d|paragraf[oi]\s+\d|lettera\s+[a-z]\)|"
                     r"capo\s+[ivx]+\b)", re.I)
TERM_RE = re.compile(r"\b\d+\s*(ore|ora|giorni|giorno|mesi|mese|settimane|settimana|anni|anno|h)\b", re.I)
PERSONAL_RE = [
    ("indirizzo email", re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")),
    ("numero di telefono", re.compile(r"(?<![\w.])(?:(?:\+|00)\d{1,3}[\s.-]?)?(?:3\d{2}[\s.-]?\d{6,7}|0\d{1,3}[\s.-]\d{5,8})(?![\w.])"
                                      r"|(?<![\w.])(?:\+|00)\d{1,3}[\s.-]?\d(?:[\s.-]?\d){7,}(?![\w.])")),
    ("codice fiscale", re.compile(r"\b[A-Z]{6}\d{2}[A-EHLMPRST]\d{2}[A-Z]\d{3}[A-Z]\b", re.I)),
]
# Intestazione, indice o sommario non bastano per VERIFICATO sul contenuto di un documento.
INDEX_ONLY_RE = re.compile(r"\b(solo|soltanto|esclusivamente|unicamente|limitat\w+\s+(a|all'|alla|al))\b[^.;:]{0,60}"
                           r"\b(intestazion\w*|indic[ei]|sommari\w*|frontespizio|copertina|titolo)\b", re.I)
INDEX_REF_RE = re.compile(r"\b(intestazion\w*|indic[ei]|sommari\w*|frontespizio)\b", re.I)
TEXT_POINT_RE = re.compile(r"\b(punt[oi]|sezion[ei]|clausol[ae]|paragraf[oi]|par\.|articol[oi]|art\.|pagin[ae]|pag\.|righ[ea]|"
                           r"colonn[ae]|capitol[oi]|allegat[oi])\s*\d|§\s*\d", re.I)
SKILL_NAME_RE = re.compile(r"\b(?:business|eu-funding)-[a-z]+(?:-[a-z]+)*\b")
LINK_RE = re.compile(r"https?://|\]\(|\.md\b|\.\./|www\.", re.I)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PARTIAL_RE = re.compile(r"^\d{4}(-\d{2})?$")

MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre")
# Data citata in source_ref: del MESSAGGIO dell'utente (vietata come data_fonte) o del DOCUMENTO (ammessa).
# «inviata il», «ricevuta il», «scritta il» sono la data propria di un documento (per esempio la comunicazione dell'ente);
# marcano il messaggio solo se riferiti alla chat («scritto in chat il…»); «incollato il…» è sempre la data in cui
# l'utente incolla.
MESSAGE_MARK_RE = re.compile(r"\b(messagg\w+|chat|conversazion\w+|incollat\w+\s+(?:il|in data|oggi)\b|"
                             r"(?:inviat|scritt|ricevut)\w*\s+(?:in|nella|nel)\s+(?:chat|conversazione|messaggio))", re.I)
DOC_MARK_RE = re.compile(r"\b(stampat\w+|aggiornat\w+|datat\w+|redatt\w+|approvat\w+|emess\w+|generat\w+|depositat\w+|firmat\w+|"
                         r"inviat\w+|ricevut\w+|spedit\w+|protocollat\w+|scritt\w+|pubblicat\w+|"
                         r"versione|revisione|rev\.|edizione|del documento|dell'estratto)\b", re.I)


def date_forms(iso):
    d = parse_date(iso[:10]) if isinstance(iso, str) else None
    if d is None:
        return []
    return [d.isoformat(), f"{d.day:02d}/{d.month:02d}/{d.year}", f"{d.day}/{d.month}/{d.year}",
            f"{d.day} {MESI[d.month - 1]} {d.year}", f"{d.day:02d} {MESI[d.month - 1]} {d.year}"]


def message_date_as_source(source_ref, data_fonte):
    """True se `data_fonte` compare in `source_ref` SOLO come data del messaggio dell'utente (incollato, chat…).
    Una data introdotta da una marca del documento («versione del», «inviata il», «pubblicata il») o senza marca è ammessa;
    vale la marca più vicina nella stessa proposizione."""
    if not (isinstance(source_ref, str) and isinstance(data_fonte, str)):
        return False
    verdicts = []
    for form in date_forms(data_fonte):
        for m in re.finditer(re.escape(form), source_ref):
            clause = re.split(r"[;,()]", source_ref[:m.start()])[-1]
            msg = [x.end() for x in MESSAGE_MARK_RE.finditer(clause)]
            doc = [x.end() for x in DOC_MARK_RE.finditer(clause)]
            verdicts.append("msg" if msg and (not doc or msg[-1] > doc[-1]) else "doc")
    return bool(verdicts) and all(v == "msg" for v in verdicts)


# Dichiarazione di un terzo riferita dall'utente (non un documento esaminato): DICHIARATO con nota sulla provenienza.
THIRD_PARTY_RE = re.compile(r"\b(?:ci|mi|gli|le|vi)\s+(?:ha|hanno)\s+(?:detto|riferito|assicurato|confermato)\b|\bce\s+l'\s*ha(?:nno)?\s+dett\w+|\ba\s+voce\b|"
                            r"\b(?:al|per)\s+telefono\b|\btelefonat\w+|\boralmente\b|\briferit\w+\s+dall?'?\s*utente\b", re.I)
CONSULT_MARK_RE = re.compile(r"\b(consultat\w*|consultazion\w*)", re.I)


def consultation_date_in_ref(source_ref, data_fonte):
    """True se `data_fonte` compare in `source_ref` come data di CONSULTAZIONE («pagina consultata il …»): la marca più
    vicina che la precede, nella stessa proposizione, è «consultata/consultazione»."""
    if not (isinstance(source_ref, str) and isinstance(data_fonte, str)):
        return False
    for form in date_forms(data_fonte):
        for m in re.finditer(re.escape(form), source_ref):
            clause = re.split(r"[;,()]", source_ref[:m.start()])[-1]
            cons = [x.end() for x in CONSULT_MARK_RE.finditer(clause)]
            doc = [x.end() for x in DOC_MARK_RE.finditer(clause) if not CONSULT_MARK_RE.match(x.group(0))]
            if cons and (not doc or cons[-1] > doc[-1]):
                return True
    return False


def is_placeholder(v):
    if not isinstance(v, str):
        return True
    s = re.sub(r"[\W_]+", "", v.casefold())
    return (not s) or s in PLACEHOLDERS


def parse_date(v):
    if not isinstance(v, str) or not DATE_RE.match(v):
        return None
    try:
        return datetime.date.fromisoformat(v)
    except ValueError:
        return None


def source_date_kind(v):
    """'full' (AAAA-MM-GG), 'partial' (AAAA o AAAA-MM) oppure None se non valida."""
    if parse_date(v):
        return "full"
    if isinstance(v, str) and PARTIAL_RE.match(v):
        y, _, m = v.partition("-")
        if 1 <= int(m or 1) <= 12 and int(y) > 0:
            return "partial"
    return None


def norm_key(k):
    return re.sub(r"[^a-z0-9]+", "_", str(k).casefold()).strip("_")


def walk(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield path + "/" + str(k), k, v
            yield from walk(v, path + "/" + str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")


def strings_path(node, path=""):
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from strings_path(v, path + "/" + str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from strings_path(v, f"{path}[{i}]")


def _is_quoted(path):
    """Testi che CITANO la richiesta dell'utente o le parole di una fonte esaminata: esclusi dal controllo sulle formule."""
    return (path == "/request_summary" or re.fullmatch(r"/refused\[\d+\]/request", path) is not None
            or path.rsplit("/", 1)[-1] in QUOTED_KEYS)


def _is_refusal_text(path):
    return re.fullmatch(r"/(refused|not_covered)\[\d+\]/(reason|topic)", path) is not None


def _is_question(path):
    return re.fullmatch(r"/questions\[\d+\]/text", path) is not None


def _is_referral_reason(path):
    return re.fullmatch(r"/rinvii\[\d+\]/motivo", path) is not None


def _is_source_text(path):
    return path.rsplit("/", 1)[-1] in SOURCE_TEXT_KEYS


def is_value_path(path):
    """Il valore di un fatto (`.../value`): non null solo se DICHIARATO o VERIFICATO (check_meta). Vi si riportano le
    parole dell'utente o del testo letto, anche con importi e termini; le formule di conclusione restano rifiutate."""
    return path.endswith("/value")


# Citazione del messaggio nella nota di un dato DICHIARATO: tra virgolette caporali «…» e attribuita all'utente (fuori dalle
# virgolette la nota nomina l'utente o il suo messaggio). È testo dell'utente, non conclusione della skill: i filtri sulle
# formule di conclusione, sugli importi e sulle durate non la leggono (durate e importi come detti, Tema 6 della prima
# prova cieca); restano attivi fuori dalle virgolette, e norme e dati personali restano rifiutati anche dentro.
QUOTE_RE = re.compile(r"«[^«»]{1,400}»")
QUOTE_ATTRIBUTION_RE = re.compile(r"\b(utente|messagg\w+)\b", re.I)


def declared_note_paths(doc):
    """Percorsi delle note di dati e voci DICHIARATO (dove è ammessa la citazione «…» del messaggio dell'utente)."""
    out = set()

    def rec(node, path):
        if isinstance(node, dict):
            if node.get("status") == "DICHIARATO" and isinstance(node.get("note"), str):
                out.add(path + "/note")
            for k, v in node.items():
                rec(v, path + "/" + str(k))
        elif isinstance(node, list):
            for i, v in enumerate(node):
                rec(v, f"{path}[{i}]")
    rec(doc, "")
    return out


def strip_user_quotes(s):
    """Toglie le citazioni «…» se la nota, fuori dalle virgolette, le attribuisce all'utente; altrimenti restituisce il testo."""
    rest = QUOTE_RE.sub(" ", s)
    return rest if rest != s and QUOTE_ATTRIBUTION_RE.search(rest) else s


OPEN_QUESTION_RE = re.compile(r"^\s*(chi|quale|quali|qual|come|dove|quando|che cosa|cosa|in quale|in quali|da chi|con quale|per quale|"
                              r"a quale|a chi|di quale|su quale)\b", re.I)


def check_forbidden(doc, extra_key_parts=(), extra_merit=(), extra_text_checks=(), lenient=is_value_path, merit=None):
    """Campi e formule di conclusione, parere, garanzia, punteggio, convenienza, data calcolata; importi, norme e termini
    fuori posto; dati personali.
    `lenient(path)`: campi in cui si riportano valori dichiarati o letti (importi, percentuali, termini, date come scritti):
    lì non valgono i controlli su importi, norme e termini, ma valgono quelli sulle formule di conclusione.
    `extra_text_checks`: funzioni (path, testo) -> messaggio|None, applicate ai testi non citati.
    `merit`: elenco di base delle formule sul merito (default MERIT; MERIT_PROJECT per progettazione e redazione)."""
    errs = []
    key_parts = FORBIDDEN_KEY_PARTS + tuple(extra_key_parts)
    for path, key, _ in walk(doc):
        n = norm_key(key)
        if n in FORBIDDEN_KEYS_EXACT or any(p in n for p in key_parts):
            errs.append(f"campo di conclusione, punteggio, stima o azione non ammesso: {path}")
    merit = list(MERIT if merit is None else merit) + list(extra_merit)
    quoted_notes = declared_note_paths(doc)
    for path, s in strings_path(doc):
        for what, rx in PERSONAL_RE:
            if rx.search(s):
                errs.append(f"dato personale di una persona fisica ({what}) non ammesso nel testo della scheda: {path}")
        if _is_quoted(path):
            continue
        refusal = _is_refusal_text(path)
        loose = lenient(path) if lenient else False
        s_formula = strip_user_quotes(s) if path in quoted_notes else s
        s_named = SKILL_NAME_RE.sub(" ", s_formula)  # il nome di una skill non è una formula
        names_ok = refusal or path == "/outcome_reason"
        s_assert = strip_topic_names(s_named) if names_ok else s_named
        if _is_question(path) and not QUESTION_DUTY_RE.search(s):
            s_assert = QUESTION_SCOPE_MODAL_RE.sub(" ", s_assert)
        # Nei motivi e nei temi di `refused`/`not_covered` si nomina la richiesta rifiutata («la skill non dice se siete
        # ammissibili»): valgono solo le formule generali, non quelle sul merito. Nelle domande aperte si chiede un dato.
        open_q = _is_question(path) and OPEN_QUESTION_RE.search(s)
        rules = ASSERTIVE if (open_q or refusal) else ASSERTIVE + merit
        if not loose:
            rules = rules + AMOUNT
        hit = topic_value_hit(s_named) if names_ok else None
        hit = hit or next((rx for rx in rules if re.search(rx, s_assert, re.I)), None)
        if hit is None and not refusal:
            s_words = TOPIC_NAME_RE.sub(" ", s_named) if _is_referral_reason(path) else s_named
            hit = next((rx for rx in JUDGEMENT_WORDS if re.search(rx, s_words, re.I)), None)
        if hit:
            errs.append(f"formula di conclusione, parere, garanzia, punteggio, stima, data calcolata o importo "
                        f"non ammessa in {path}: '{s[:70]}'")
            continue
        if not _is_source_text(path) and not refusal and not loose:
            if NORM_RE.search(s):
                errs.append("norma, articolo, allegato o regolamento citato fuori da un campo di fonte (source_ref, "
                            "riferimento_fonte, riportato, testo_letto): il punto del documento incollato («articolo 1») va "
                            "in source_ref o riferimento_fonte; qui si scrive in modo neutro («letti nel regolamento "
                            f"incollato») in {path}: '{s[:60]}'")
            # Tema 6: dentro una citazione «…» attribuita all'utente, nella nota di un dato DICHIARATO, le durate come dette
            # («per 72 mesi») sono ammesse, come già gli importi; fuori dalle virgolette il filtro resta.
            if TERM_RE.search(s_formula):
                errs.append(f"termine in ore, giorni, mesi o anni fuori da un campo di fonte in {path}: '{s[:60]}'")
        if not _is_source_text(path) and not refusal:
            for chk in extra_text_checks:
                msg = chk(path, s)
                if msg:
                    errs.append(msg)
    return errs


def keys_exact(obj, allowed, label, errs):
    if not isinstance(obj, dict):
        errs.append(f"{label}: atteso oggetto")
        return False
    extra, missing = sorted(set(obj) - allowed), sorted(allowed - set(obj))
    errs.extend(f"{label}: campo sconosciuto '{k}'" for k in extra)
    errs.extend(f"{label}: campo mancante '{k}' (usare null se il dato non c'è)" for k in missing)
    return not (extra or missing)


def opt_text(v, label, errs):
    if v is not None and is_placeholder(v):
        errs.append(f"{label}: usare null oppure un testo reale (segnaposto o vuoto rifiutato)")


def check_fonti_conflitto(fonti, label, errs):
    if not isinstance(fonti, list):
        errs.append(f"{label}: fonti deve essere un elenco")
        return
    refs = set()
    for i, f in enumerate(fonti, 1):
        if not keys_exact(f, FONTE_KEYS, f"{label}, fonte {i}", errs):
            continue
        if is_placeholder(f.get("source_ref")):
            errs.append(f"{label}, fonte {i}: source_ref reale richiesto")
        if f.get("examined") is not True:
            errs.append(f"{label}, fonte {i}: una fonte in conflitto deve essere esaminata (examined true)")
        if parse_date(f.get("data_fonte")) is None:
            errs.append(f"{label}, fonte {i}: data_fonte reale AAAA-MM-GG richiesta")
        if is_placeholder(f.get("riportato")):
            errs.append(f"{label}, fonte {i}: riportato (ciò che la fonte dice) reale richiesto")
        refs.add(f.get("source_ref"))
    if len(refs) < 2:
        errs.append(f"{label}: CONFLITTO_FONTI richiede almeno due fonti documentali distinte")


# Dati che IDENTIFICANO la misura o il documento (titolo letto): per questi il rimando a titolo, intestazione o frontespizio
# è ammesso in source_ref (Tema 3 della prima prova cieca); per condizioni e contenuti serve un punto del testo.
IDENTITY_FACTS = {"misura", "atto", "operazione"}


def check_not_index_only(texts, label, errs, *, identity=False):
    """Intestazione, indice o sommario non bastano per VERIFICATO sul CONTENUTO di un documento. `identity`: il dato è il
    titolo che identifica la misura o il documento, che si legge proprio lì (nessun controllo)."""
    if identity:
        return
    for field, t in texts:
        if not isinstance(t, str):
            continue
        if INDEX_ONLY_RE.search(t):
            errs.append(f"{label}: {field} dichiara solo intestazione, indice o sommario: non basta per VERIFICATO sul contenuto "
                        "(usare DA_CONFERMARE con nota)")
        elif field == "source_ref" and INDEX_REF_RE.search(t) and not TEXT_POINT_RE.search(t):
            errs.append(f"{label}: source_ref rimanda a intestazione, indice o sommario senza un punto preciso del testo letto "
                        "(il rimando a titolo, intestazione o frontespizio vale solo per il dato che identifica la misura o il "
                        "documento; per condizioni e contenuti indicare il punto)")


def check_meta(o, label, errs, allowed, has_value, *, value_needs_value=True, identity=False):
    """Regole comuni stato/evidenza su un oggetto con le chiavi META."""
    st = o.get("status")
    if st not in STATUSES:
        errs.append(f"{label}: stato '{st}' fuori dal vocabolario skills-core 0.4.0")
        return
    if st not in allowed:
        errs.append(f"{label}: stato {st} non ammesso in questa sezione (ammessi: {', '.join(sorted(allowed))})")
    opt_text(o.get("note"), f"{label}: note", errs)
    ex = o.get("examined")
    if not isinstance(ex, bool):
        errs.append(f"{label}: examined deve essere true o false")
        ex = False
    opt_text(o.get("source_ref"), f"{label}: source_ref", errs)
    df = o.get("data_fonte")
    if df is not None:
        kind = source_date_kind(df)
        if kind is None:
            errs.append(f"{label}: data_fonte: usare null oppure una data reale (AAAA-MM-GG; AAAA o AAAA-MM solo con DA_CONFERMARE)")
        elif kind == "partial" and st != "DA_CONFERMARE":
            errs.append(f"{label}: data_fonte parziale ({df}): VERIFICATO richiede la data completa AAAA-MM-GG; "
                        "con data parziale lo stato massimo è DA_CONFERMARE con nota")
    if st == "CONFLITTO_FONTI":
        # Voce in conflitto: nessuna data propria; ciascun documento in conflitto porta la sua in fonti[].data_fonte.
        if df is not None:
            errs.append(f"{label}: CONFLITTO_FONTI ha data_fonte null: le date stanno nelle fonti in conflitto (fonti[].data_fonte), "
                        "ciascuna con la sua; la voce non sceglie una data")
    elif ex:
        # Tema 8: una voce NON_APPLICABILE per dichiarazione dell'utente può essere stata letta nel testo incollato
        # (examined true, con parole e punto); lo stato lo dà la dichiarazione, il dato resta null.
        undated_ok = df is None and st in ("DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE")
        if o.get("source_ref") is None or (df is None and not undated_ok):
            errs.append(f"{label}: fonte esaminata richiede source_ref e data_fonte (un documento esaminato senza data ha data_fonte null "
                        "solo con DA_CONFERMARE o NON_VERIFICABILE e nota che lo dice: mai VERIFICATO)")
        if st not in ("VERIFICATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "NON_APPLICABILE"):
            errs.append(f"{label}: examined true ma stato {st}: una fonte esaminata dà VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, "
                        "CONFLITTO_FONTI o, se l'utente dichiara che la voce letta non lo riguarda, NON_APPLICABILE")
    elif df is not None:
        errs.append(f"{label}: data_fonte presente ma examined false (la data vale solo per una fonte esaminata)")
    if st == "VERIFICATO" and not ex:
        errs.append(f"{label}: VERIFICATO richiede una fonte esaminata (examined true, source_ref, data_fonte); "
                    "una dichiarazione in chat non è mai VERIFICATO")
    if st == "VERIFICATO" and any(isinstance(o.get(k), str) and THIRD_PARTY_RE.search(o[k]) for k in ("note", "source_ref")):
        errs.append(f"{label}: dichiarazione di un terzo riferita dall'utente («ci ha detto», «a voce», «al telefono»): DICHIARATO con "
                    "nota sulla provenienza, mai VERIFICATO (serve il documento del terzo, incollato ed esaminato)")
    if st == "VERIFICATO":
        check_not_index_only([("note", o.get("note")), ("source_ref", o.get("source_ref"))], label, errs, identity=identity)
        if message_date_as_source(o.get("source_ref"), df):
            errs.append(f"{label}: data_fonte coincide con la data del messaggio citata in source_ref: data_fonte è la data del documento, "
                        "non quella in cui l'utente lo ha incollato")
    fonti = o.get("fonti", [])
    if st == "CONFLITTO_FONTI":
        check_fonti_conflitto(fonti, label, errs)
    elif fonti != []:
        errs.append(f"{label}: fonti ammesse solo con CONFLITTO_FONTI (altrimenti elenco vuoto)")
    if st == "DICHIARATO" and o.get("note") is None:
        errs.append(f"{label}: DICHIARATO richiede una nota che citi il messaggio dell'utente e la sua data (la data della "
                    "conversazione: i messaggi non ne hanno una propria)")
    if st in ("DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE", "CONFLITTO_FONTI") and o.get("note") is None:
        errs.append(f"{label}: {st} richiede una nota che ne spieghi il motivo")
    if st == "NON_APPLICABILE" and isinstance(o.get("note"), str) and not re.search(r"\b(messagg\w+|dichiar\w+)", o["note"], re.I):
        errs.append(f"{label}: NON_APPLICABILE solo per un'assenza dichiarata dall'utente: la nota cita il messaggio (la skill non lo deduce)")
    if value_needs_value:
        if st in KNOWN and not has_value:
            errs.append(f"{label}: {st} richiede il dato (null non è ammesso: usare MANCANTE)")
        if st in ("MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "DA_CONFERMARE", "NON_APPLICABILE") and has_value:
            errs.append(f"{label}: {st} richiede dato null (il dato non si assegna per inferenza)")


def check_fact(o, label, errs, allowed=FACT_STATUSES, *, enum=None, boolean=False, identity=None):
    """Fatto con `value` e META. Restituisce True se la struttura è valida. `identity` (default: il fatto è in
    IDENTITY_FACTS): il dato identifica la misura o il documento, e il titolo letto basta come punto."""
    if not keys_exact(o, FACT_KEYS, label, errs):
        return False
    v = o.get("value")
    if v is not None:
        if boolean:
            if not isinstance(v, bool):
                errs.append(f"{label}: value deve essere true, false o null (come dichiarato; la skill non lo stabilisce)")
        elif enum is not None:
            if v not in enum:
                errs.append(f"{label}: value '{v}' non ammesso (ammessi: {', '.join(sorted(enum))} oppure null)")
        elif is_placeholder(v):
            errs.append(f"{label}: usare null oppure un testo reale (segnaposto o vuoto rifiutato)")
    check_meta(o, label, errs, allowed, v is not None, identity=(label in IDENTITY_FACTS) if identity is None else identity)
    return True


def unique_ids(items, label, errs):
    seen = set()
    for it in items:
        i = it.get("id") if isinstance(it, dict) else None
        if is_placeholder(i):
            errs.append(f"{label}: id reale richiesto")
        elif i in seen:
            errs.append(f"{label}: id '{i}' duplicato")
        seen.add(i)
    return seen


FONTE_ITEM_KEYS = {"id", "categoria", "descrizione", "testo_incollato", "riferimento_fonte"} | META
FONTE_ITEM_STATUSES = {"PROPOSTA", "VERIFICATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "NON_APPLICABILE"}


def check_fonti_da_consultare(items, categories, errs):
    """Fonti da consultare per CATEGORIA. Una fonte è esaminata solo se il suo testo è incollato nella conversazione:
    scaricata, consultata, «letta» o indicata (dall'utente o dall'agente) senza testo incollato resta PROPOSTA.
    Restituisce {id: voce}."""
    by_id = {}
    for i, f in enumerate(items, 1):
        lab = f"fonte {i}"
        if not keys_exact(f, FONTE_ITEM_KEYS, lab, errs):
            continue
        if f.get("categoria") not in categories:
            errs.append(f"{lab}: categoria '{f.get('categoria')}' non ammessa (ammesse: {', '.join(sorted(categories))})")
        if is_placeholder(f.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (categoria o documento da consultare, senza contenuti a memoria)")
        if not isinstance(f.get("testo_incollato"), bool):
            errs.append(f"{lab}: testo_incollato deve essere true o false")
        opt_text(f.get("riferimento_fonte"), f"{lab}: riferimento_fonte", errs)
        check_meta(f, lab, errs, FONTE_ITEM_STATUSES, True, value_needs_value=False)
        st = f.get("status")
        if f.get("examined") is True and f.get("testo_incollato") is not True:
            errs.append(f"{lab}: examined true richiede testo_incollato true: una fonte scaricata, consultata o letta "
                        "senza incollarne il testo non è esaminata dalla skill (resta PROPOSTA)")
        if f.get("testo_incollato") is False and st not in ("PROPOSTA", "NON_APPLICABILE"):
            errs.append(f"{lab}: fonte senza testo incollato: stato PROPOSTA (o NON_APPLICABILE con nota), non {st}")
        if f.get("testo_incollato") is True and f.get("examined") is not True:
            errs.append(f"{lab}: testo incollato: la skill lo esamina (examined true, source_ref, data_fonte)")
        if (f.get("examined") is True and consultation_date_in_ref(f.get("source_ref"), f.get("data_fonte"))
                and not (isinstance(f.get("note"), str) and CONSULT_MARK_RE.search(f["note"]))):
            errs.append(f"{lab}: data_fonte è la data di consultazione indicata in source_ref: la nota lo dice («data di "
                        "consultazione»); si usa solo se il testo incollato non indica una propria data")
        if st == "VERIFICATO" and f.get("riferimento_fonte") is None:
            errs.append(f"{lab}: VERIFICATO richiede riferimento_fonte (dove, nel testo esaminato, si legge ciò che si riporta)")
        if st != "VERIFICATO" and f.get("riferimento_fonte") is not None:
            errs.append(f"{lab}: riferimento_fonte solo per una fonte VERIFICATO: non si cita a memoria")
        if isinstance(f.get("id"), str):
            by_id[f["id"]] = f
    unique_ids(items, "fonti_da_consultare", errs)
    return by_id


def check_fonti_ids(ids, by_id, label, errs, *, required=True):
    """Riferimenti a voci di `fonti_da_consultare` (le fonti da consultare per quella voce)."""
    if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids):
        errs.append(f"{label}: fonti_ids deve essere un elenco di id di fonti_da_consultare")
        return
    if required and not ids:
        errs.append(f"{label}: fonti_ids: indicare almeno una fonte da consultare (id di fonti_da_consultare)")
    for x in ids:
        if x not in by_id:
            errs.append(f"{label}: fonti_ids '{x}' non è l'id di una voce di fonti_da_consultare")


EVID_KEYS = {"id", "categoria", "descrizione", "fornito"} | META
EVID_STATUSES = {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE"}


def check_documenti(items, categories, errs):
    """Documenti dell'utente citati o forniti: un documento citato e non fornito (anche se «letto» o «ricevuto») non è
    esaminato e non è mai VERIFICATO; uno fornito si esamina."""
    for i, e in enumerate(items, 1):
        lab = f"documento {i}"
        if not keys_exact(e, EVID_KEYS, lab, errs):
            continue
        if e.get("categoria") not in categories:
            errs.append(f"{lab}: categoria '{e.get('categoria')}' non ammessa (ammesse: {', '.join(sorted(categories))})")
        if is_placeholder(e.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (descrizione del documento, non il suo contenuto)")
        if not isinstance(e.get("fornito"), bool):
            errs.append(f"{lab}: fornito deve essere true o false")
        check_meta(e, lab, errs, EVID_STATUSES, True, value_needs_value=False)
        st = e.get("status")
        if e.get("fornito") is True and st in ("DICHIARATO", "MANCANTE"):
            errs.append(f"{lab}: fornito true ma stato {st}: un documento fornito si esamina (VERIFICATO, DA_CONFERMARE o NON_VERIFICABILE)")
        if e.get("fornito") is True and e.get("examined") is not True:
            errs.append(f"{lab}: documento fornito: la skill lo esamina (examined true, source_ref; data_fonte se il documento è datato)")
        if e.get("fornito") is False and (st == "VERIFICATO" or e.get("examined") is True):
            errs.append(f"{lab}: documento citato e non fornito: non può essere esaminato né VERIFICATO")
    return unique_ids(items, "documenti", errs)


def doc_index(docs):
    """{id: documento} dei documenti citati o forniti."""
    return {d["id"]: d for d in docs if isinstance(d, dict) and isinstance(d.get("id"), str)}


def check_documenti_ids(ids, docs, label, errs):
    """`documenti_ids` di una voce: id di `documenti` (anche vuoto)."""
    if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids):
        errs.append(f"{label}: documenti_ids deve essere un elenco di id di documenti (anche vuoto)")
        return []
    for x in ids:
        if x not in docs:
            errs.append(f"{label}: documenti_ids '{x}' non è l'id di una voce di documenti")
    return ids


def check_examined_basis(item, fonti_by_id, docs, label, errs):
    """Una voce esaminata (examined true) poggia su un testo incollato: almeno una delle sue `fonti_ids` esaminata o uno
    dei suoi `documenti_ids` fornito. Un testo citato, scaricato o consultato e non incollato non si esamina."""
    if item.get("examined") is not True:
        return
    f_ok = any(fonti_by_id.get(x, {}).get("examined") is True for x in item.get("fonti_ids") or [] if isinstance(x, str))
    d_ok = any(docs.get(x, {}).get("fornito") is True for x in item.get("documenti_ids") or [] if isinstance(x, str))
    if not (f_ok or d_ok):
        errs.append(f"{label}: voce esaminata: fonti_ids o documenti_ids indicano almeno un testo incollato ed esaminato "
                    "(una fonte o un documento citato e non incollato non si esamina)")


REQUEST = "RICHIESTA_DOCUMENTO"  # pseudo-stato interno: documento citato e non fornito, o fonte PROPOSTA da incollare


def requestable_ids(doc):
    out = set()
    if not isinstance(doc, dict):
        return out
    for f in doc.get("fonti_da_consultare") or []:
        if isinstance(f, dict) and f.get("status") == "PROPOSTA" and isinstance(f.get("id"), str):
            out.add(f["id"])
    for d in doc.get("documenti") or []:
        if isinstance(d, dict) and d.get("fornito") is False and d.get("status") in ("DICHIARATO", "MANCANTE") and isinstance(d.get("id"), str):
            out.add(d["id"])
    return out


# Domanda che chiede il testo di un documento (per una voce DICHIARATO senza riscontro testuale).
# Tema 7b della prima prova cieca: anche «fornire», «condividere», «trasmettere», «inviare/mandare il testo (la copia, la
# ricevuta…)» e «quali documenti (fatture, estratti) documentano…».
DOC_REQUEST_RE = re.compile(r"\b(incoll\w+|testo|copia|estratt[oi]|allegar\w*|document\w*|fornir\w*|fornisc\w+|"
                            r"condivider\w*|condivid\w+|trasmetter\w*|"
                            r"(?:inviar\w*|mandar\w*)\s+(?:\w+\s+){0,2}?(?:testo|copia|pdf|file|ricevut\w+|fattur\w+|"
                            r"estratt\w+|contratt\w+|att[oi]|comunicazion\w+|document\w*))\b", re.I)
SECTION = "SEZIONE_VUOTA"  # pseudo-stato interno: sezione o registro vuoto su cui si chiede il dato


def check_questions(qs, targets, essentials, errs, doc=None, sections=(), closed=()):
    """targets: {nome del fatto o id della voce: stato}; essentials: dati essenziali IN ORDINE DI PRIORITÀ.
    Una domanda per dato aperto (un solo punto interrogativo); `resolves` un dato MANCANTE, DA_CONFERMARE, NON_VERIFICABILE
    o CONFLITTO_FONTI, oppure l'id di un documento citato e non fornito o di una fonte PROPOSTA (richiesta di incollarli);
    oppure il nome di una sezione VUOTA fra `sections`; oppure l'id di una voce DICHIARATO priva di riscontro testuale (non
    in `closed`) se la domanda ne chiede il documento o il testo; mai una voce nota né un id inesistente; al massimo 3;
    almeno min(3, essenziali aperti); prima le domande sugli essenziali aperti."""
    targets = dict(targets)
    for rid in requestable_ids(doc):
        targets[rid] = REQUEST
    for name in sections:
        if isinstance(doc, dict) and doc.get(name) == [] and name not in targets:
            targets[name] = SECTION
    facts = set(doc) if isinstance(doc, dict) else set()
    if not isinstance(qs, list):
        errs.append("questions: atteso elenco")
        return
    if len(qs) > MAX_QUESTIONS:
        errs.append(f"questions: massimo {MAX_QUESTIONS} domande per volta (trovate {len(qs)})")
    resolved, qids, non_essential_at, essential_at = set(), set(), [], []
    for i, q in enumerate(qs, 1):
        lab = f"domanda {i}"
        if not keys_exact(q, QUESTION_KEYS, lab, errs):
            continue
        res = q.get("resolves")
        if is_placeholder(q.get("id")) or q.get("id") in qids:
            errs.append(f"{lab}: id reale e univoco richiesto")
        qids.add(q.get("id"))
        if is_placeholder(q.get("text")) or len(q["text"].strip()) < 10:
            errs.append(f"{lab}: testo reale richiesto")
        elif q["text"].count("?") != 1:
            errs.append(f"{lab}: una domanda per voce: esattamente un punto interrogativo (un solo dato)")
        if res in essentials and targets.get(res) in ASKABLE:
            essential_at.append(i)
        else:
            non_essential_at.append(i)
        doc_request = (res in targets and targets[res] == "DICHIARATO" and res not in facts and res not in closed
                       and isinstance(q.get("text"), str) and DOC_REQUEST_RE.search(q["text"]) is not None)
        if res not in targets:
            askable = sorted(k for k, v in targets.items() if (v in ASKABLE or v in (REQUEST, SECTION)) and isinstance(k, str))
            errs.append(f"{lab}: resolves deve essere il nome di un fatto, di una sezione vuota o l'id di una voce della scheda: "
                        f"'{res}' non lo è (dati aperti ammessi: {', '.join(askable) or 'nessuno'})")
        elif targets[res] not in (REQUEST, SECTION) and targets[res] not in ASKABLE and not doc_request:
            errs.append(f"{lab}: resolves '{res}' ha stato {targets[res]}: la domanda riguarda un dato MANCANTE, DA_CONFERMARE, "
                        "NON_VERIFICABILE o CONFLITTO_FONTI, un documento citato e non fornito, una fonte PROPOSTA, una sezione "
                        "vuota o (chiedendone il documento) una voce DICHIARATO senza riscontro testuale")
        elif res in resolved:
            errs.append(f"{lab}: una domanda per voce: '{res}' è già oggetto di un'altra domanda")
        resolved.add(res)
    if essential_at and non_essential_at and min(non_essential_at) < max(essential_at):
        errs.append("questions: priorità ai dati essenziali: le altre domande vengono dopo quelle sui dati essenziali aperti")
    open_essentials = [k for k in essentials if targets.get(k) in ASKABLE]
    need = min(MAX_QUESTIONS, len(open_essentials))
    if len(resolved & set(open_essentials)) < need:
        errs.append(f"questions: {len(open_essentials)} dati essenziali aperti ({', '.join(open_essentials)}): "
                    f"servono almeno {need} domande che li risolvano")
    if len(open_essentials) > MAX_QUESTIONS:
        # Più essenziali aperti che domande: le domande vanno sui primi in ordine di priorità (l'ordine di `essentials`,
        # scritto nella SKILL); i restanti si nominano in outcome_reason.
        first, rest = open_essentials[:MAX_QUESTIONS], open_essentials[MAX_QUESTIONS:]
        skipped = [k for k in first if k not in resolved]
        if skipped and len(resolved & set(open_essentials)) >= need:
            errs.append("questions: più dati essenziali aperti che domande: le domande vanno sui primi in ordine di priorità ("
                        + ", ".join(first) + "); manca " + ", ".join(skipped))
        reason = doc.get("outcome_reason") if isinstance(doc, dict) else None
        unnamed = [k for k in rest if not essential_named(k, reason)]
        if unnamed:
            errs.append("outcome_reason: i dati essenziali aperti rimasti senza domanda si nominano nel motivo dell'esito ("
                        + ", ".join(unnamed) + ")")


def essential_named(key, text):
    """True se `text` nomina il dato essenziale (la chiave o la radice della sua prima parola: «soggett», «territori»)."""
    if not isinstance(text, str):
        return False
    stem = key.split("_")[0][:-1] if len(key.split("_")[0]) > 4 else key.split("_")[0]
    return key in text or re.search(r"\b" + re.escape(stem), text, re.I) is not None


def repo_skills(root):
    return {p.parent.name for p in pathlib.Path(root).glob("*/SKILL.md")}


def check_aux(doc, allowed_rinvii, self_name, errs, external=()):
    """rinvii (solo testo, nome di un'altra skill del repo o, se la skill li elenca in `external`, nome di un altro repo
    o di una sua skill, sempre senza link), not_covered, refused."""
    for i, r in enumerate(doc["rinvii"], 1):
        if keys_exact(r, {"skill", "motivo"}, f"rinvio {i}", errs):
            if r.get("skill") == self_name:
                errs.append(f"rinvio {i}: una skill non rinvia a se stessa")
            elif r.get("skill") not in allowed_rinvii and r.get("skill") not in external:
                extra = f"; altri repo ammessi per nome: {', '.join(sorted(external))}" if external else ""
                errs.append(f"rinvio {i}: '{r.get('skill')}' non è una skill del repo (ammesse: {', '.join(sorted(allowed_rinvii))}{extra})")
            if is_placeholder(r.get("motivo")) or len(r["motivo"].strip()) < 15:
                errs.append(f"rinvio {i}: motivo reale (almeno 15 caratteri) richiesto")
            elif LINK_RE.search(r["motivo"]):
                errs.append(f"rinvio {i}: il rinvio è solo testo, niente link o percorsi")
    for i, nc in enumerate(doc["not_covered"], 1):
        if keys_exact(nc, {"topic", "reason"}, f"not_covered {i}", errs):
            for f in ("topic", "reason"):
                if is_placeholder(nc.get(f)):
                    errs.append(f"not_covered {i}: {f} reale richiesto")
    for i, rf in enumerate(doc["refused"], 1):
        if keys_exact(rf, {"request", "reason"}, f"refused {i}", errs):
            for f in ("request", "reason"):
                if is_placeholder(rf.get(f)):
                    errs.append(f"refused {i}: {f} reale richiesto")


def check_header(doc, top_keys, list_keys, errs):
    """Chiavi esatte, scheda_version, request_summary, outcome e motivo. False se non si può proseguire."""
    if not isinstance(doc, dict):
        errs.append("la scheda deve essere un oggetto JSON")
        return False
    if not keys_exact(doc, top_keys, "scheda", errs):
        return False
    if doc["scheda_version"] != "1.0":
        errs.append("scheda_version: atteso '1.0'")
    if is_placeholder(doc["request_summary"]):
        errs.append("request_summary: testo reale richiesto")
    outcome, reason = doc["outcome"], doc["outcome_reason"]
    if outcome not in OUTCOMES:
        errs.append(f"outcome: '{outcome}' non ammesso (ammessi: {', '.join(sorted(OUTCOMES))})")
    if outcome == "COMPLETO":
        if reason is not None:
            errs.append("outcome_reason: deve essere null se l'esito è COMPLETO")
    elif outcome in OUTCOMES and (is_placeholder(reason) or len(reason.strip()) < 15):
        errs.append("outcome_reason: motivo reale (almeno 15 caratteri) richiesto se l'esito non è COMPLETO")
    bad = [k for k in list_keys if not isinstance(doc[k], list)]
    for k in bad:
        errs.append(f"{k}: atteso elenco")
    return not bad


def sources_by_category(items):
    cats = {}
    for f in items:
        if isinstance(f, dict):
            cats.setdefault(f.get("categoria"), []).append(f.get("status"))
    return cats


def sources_blockers(cats, categories, blockers, primary=None):
    """Fonti non chiuse: una categoria con una voce non VERIFICATO né NON_APPLICABILE; `primary` (per esempio
    `avviso_o_bando`): senza una sua voce VERIFICATO la scheda non è COMPLETO."""
    for c in sorted(categories):
        if not cats.get(c) or any(s not in ("VERIFICATO", "NON_APPLICABILE") for s in cats[c]):
            blockers.append(f"fonti '{c}' non incollate o non esaminate")
            break
    if primary and "VERIFICATO" not in cats.get(primary, []):
        blockers.append(f"testo di '{primary}' non incollato né esaminato")


def require_all_categories(cats, categories, errs):
    missing = sorted(set(categories) - set(cats))
    if missing:
        errs.append("fonti_da_consultare: la scheda operativa elenca tutte le categorie (mancano: " + ", ".join(missing) + ")")


def check_blocked_sheet(doc, errs, *, blocked, registers, categories):
    """Scheda bloccata (BLOCCATO_DA_DATI o BLOCCATO_DA_FONTI): le fonti da consultare si elencano comunque, una per
    categoria (PROPOSTA se non incollate); i registri restano vuoti salvo le voci che l'utente ha già dichiarato o che si
    leggono in un testo fornito: una voce MANCANTE o PROPOSTA aperta dalla skill è inventata e si rifiuta."""
    if not blocked:
        return
    missing = sorted(set(categories) - set(sources_by_category(doc.get("fonti_da_consultare") or [])))
    if missing:
        errs.append("fonti_da_consultare: anche nella scheda bloccata le fonti si elencano per categoria, come PROPOSTA se non "
                    "incollate (mancano: " + ", ".join(missing) + ")")
    for coll in registers:
        for i, it in enumerate(doc.get(coll) or [], 1):
            st = it.get("status") if isinstance(it, dict) else None
            if st in ("MANCANTE", "PROPOSTA"):
                errs.append(f"{coll} {i}: voce {st} in una scheda bloccata: il registro resta vuoto salvo ciò che l'utente ha "
                            "già dichiarato o che si legge in un testo fornito (la skill non apre voci)")


def blocked_by(facts_status, essentials):
    """(motivo BLOCCATO_DA_DATI | None, motivo BLOCCATO_DA_FONTI | None) dagli stati dei dati essenziali."""
    unknown = [k for k in essentials if facts_status.get(k) in ("MANCANTE", "DA_CONFERMARE")]
    stuck = [k for k in essentials if facts_status.get(k) in ("CONFLITTO_FONTI", "NON_VERIFICABILE")]
    data = ("dati essenziali mancanti o da confermare (" + ", ".join(unknown) + ")") if unknown else None
    fonti = ("dati essenziali in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck) + ")") if stuck else None
    return data, fonti


def decide_outcome(outcome, errs, *, blocked_data, blocked_fonti, blockers, doc):
    """Coerenza dell'esito, nell'ordine: BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI, poi PARZIALE o COMPLETO."""
    if outcome not in OUTCOMES:
        return
    required, why = (("BLOCCATO_DA_DATI", blocked_data) if blocked_data else
                     ("BLOCCATO_DA_FONTI", blocked_fonti) if blocked_fonti else (None, None))
    if required:
        if outcome != required:
            errs.append(f"outcome {outcome} incompatibile: {why} (esito richiesto: {required})")
        if not doc["questions"]:
            errs.append(f"outcome {required} richiede almeno una domanda (sul dato o sulla fonte che sblocca la scheda)")
        return
    if outcome in ("BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"):
        errs.append(f"outcome {outcome} senza motivo nei dati o nelle fonti: usare PARZIALE o COMPLETO")
        return
    if outcome == "COMPLETO" and blockers:
        errs.append("outcome COMPLETO incompatibile: " + "; ".join(blockers))
    if outcome == "PARZIALE" and not blockers:
        errs.append("nessun dato mancante, non esaminato o rifiutato: l'esito è COMPLETO")


def common_blockers(doc, facts_status, fonte_categories, blockers, primary=None):
    """Motivi comuni per cui la scheda non è COMPLETO: fatti non noti, documenti non esaminati, fonti non incollate,
    domande, rifiuti, temi non coperti."""
    if any(st not in KNOWN for st in facts_status.values()):
        blockers.append("fatti non noti (mancanti, da confermare o in conflitto)")
    if any(isinstance(d, dict) and d.get("status") != "VERIFICATO" for d in doc["documenti"]):
        blockers.append("documenti citati non forniti o non esaminati")
    sources_blockers(sources_by_category(doc["fonti_da_consultare"]), fonte_categories, blockers, primary)
    if doc["questions"] or doc["refused"] or doc["not_covered"]:
        blockers.append("domande aperte, richieste rifiutate o temi non coperti")


def check_ids(ids, index, label, errs, field, *, required=False):
    """Elenco di id di un'altra sezione della scheda (`index`: {id: voce}). Restituisce gli id validi."""
    if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids):
        errs.append(f"{label}: {field} deve essere un elenco di id")
        return []
    if required and not ids:
        errs.append(f"{label}: {field}: indicare almeno un id")
    bad = [x for x in ids if x not in index]
    for x in bad:
        errs.append(f"{label}: {field} '{x}' non è l'id di una voce della scheda")
    if len(set(ids)) != len(ids):
        errs.append(f"{label}: {field} con id ripetuti")
    return [x for x in ids if x in index]


NUMBER_TOKEN_RE = re.compile(r"\d+(?:[.,\s]\d{3})*(?:[.,]\d+)?|\d+")


def number_tokens(text):
    """Numeri scritti nel testo, normalizzati alle sole cifre («120.000», «120 000» e «120000» coincidono)."""
    return {re.sub(r"\D", "", t) for t in NUMBER_TOKEN_RE.findall(text or "")} - {""}


def unbacked_numbers(text, sources):
    """Numeri di `text` che non compaiono in nessuno dei testi `sources` (i fatti o le fonti che lo sostengono)."""
    backed = set()
    for src in sources:
        if isinstance(src, str):
            backed |= number_tokens(src)
    return sorted(number_tokens(text) - backed)


# ---------------------------------------------------------------------------------------------------------- Lotto 3
# Formule da aggiungere con `extra_merit` (come PROMISE e QUALITY): valgono fuori dalla richiesta citata, dai campi di
# fonte (`testo_letto`, `riportato`), dalle citazioni dell'utente nelle note DICHIARATO, dalle domande aperte e dai motivi
# di rifiuto.
# Pre-invio: nessun «pronto per l'invio» né controllo «superato» come giudizio della skill.
READY_SENT = [
    r"\bpront[oaie]\s+(?:per\s+l'\s*|per\s+la\s+|per\s+il\s+|all'\s*|alla\s+|al\s+)?(?:invio|inoltro|presentazione|"
    r"caricamento|trasmissione|deposito)\b",
    r"\b(?:domanda|pratica|candidatura|fascicolo|documentazione)\s+(?:è\s+|risulta\s+|appare\s+)?(?:pront\w+|complet[ao])\b",
    r"\b(?:inviabil\w+|presentabil\w+)\b",
    r"\b(?:può|possono|potete|puoi|si\s+può|potrete)\s+(?:già\s+|ora\s+|tranquillamente\s+)?(?:essere\s+)?(?:inviat\w+|"
    r"presentat\w+|inoltrat\w+|trasmess\w+|caricat\w+|inviare|presentare|inoltrare|trasmettere|caricare|procedere)\b",
    r"\bvia\s+libera\b|\btutto\s+(?:in\s+ordine|a\s+posto|ok)\b|\bnessun\s+(?:problema|ostacolo|impedimento)\b",
    r"\b(?:controll\w+|verific\w+|check)\s+(?:superat\w+|passat\w+|riuscit\w+|ok)\b|\b(?:superat\w+|passat\w+)\s+"
    r"(?:il\s+|i\s+|tutti\s+i\s+)?controll\w+",
    r"\b(?:pass|fail)\b",
]
# Azioni date per fatte dalla skill: invio, firma, accettazione, risposta all'ente (le parole dell'utente si citano tra «…»
# nella nota di un dato DICHIARATO e non si leggono).
ACTION_CLAIM = [
    r"\b(?:ho|abbiamo)\s+(?:già\s+)?(?:inviat\w*|trasmess\w*|spedit\w*|presentat\w*|firmat\w*|accettat\w*|sottoscritt\w*|"
    r"caricat\w*|protocollat\w*|rispost\w*|risposto)\b",
    r"\b(?:inviat\w+|trasmess\w+|presentat\w+|firmat\w+|accettat\w+|sottoscritt\w+|redatt\w+)\s+dalla\s+skill\b",
    r"\b(?:risposta|integrazion\w+|replica)\s+(?:all'\s*ente\s+)?(?:inviat\w+|trasmess\w+|spedit\w+|pront\w+\s+da\s+inviare)\b",
]
# Istruttoria e attuazione: nessuna previsione di tempi o di esito, nessun silenzio-assenso presunto.
TIME_FORECAST = [
    r"\b(?:arriverà|arriveranno|uscirà|usciranno|risponderà|risponderanno|deciderà|decideranno|si\s+pronuncerà|"
    r"concluderà|concluderanno|(?:verrà|verranno|sarà|saranno)\s+(?:pubblicat\w+|comunicat\w+|erogat\w+|liquidat\w+|"
    r"versat\w+|pagat\w+|conclus\w+|decis\w+))\b",
    r"\bdovrebbe(?:ro)?\s+(?:arrivare|uscire|essere|rispondere|concludersi|chiudersi|erogare|pagare|decidere)\b",
    r"\b(?:a\s+breve|a\s+giorni|entro\s+poco|tra\s+poco|fra\s+poco)\b",
    r"\btemp\w+\s+(?:medi|previst\w+|stimat\w+|attes\w+|tipic\w+|usual\w+|normal\w+|ragionevol\w+)\b|"
    r"\b(?:di\s+solito|solitamente|normalmente|in\s+genere|generalmente)\b",
    r"\b(?:probabilmente|verosimilmente|presumibilmente|con\s+ogni\s+probabilità|è\s+probabile|è\s+improbabile)\b",
    r"\bsilenzio[\s-]+assenso\b",
]
# Atti di concessione e contratti: nessuna interpretazione giuridica, nessun giudizio sulle clausole, nessun invito a
# firmare o accettare.
LEGAL_READING = [
    r"\b(?:si\s+interpreta|vanno?\s+interpretat\w+|interpretazion\w+|interpretiamo|interpreto|significa\s+che|"
    r"vuol\s+dire\s+che|in\s+altre\s+parole|in\s+sostanza|ne\s+consegue\s+che|ciò\s+comporta\s+che)\b",
    r"\b(?:clausol\w+|condizion\w+|patt\w+|obblig\w+|contratt\w+|att[oi])\s+(?:è\s+|sono\s+|risulta\s+|risultano\s+|"
    r"appare\s+|appaiono\s+|sarebbe\s+|sarebbero\s+)?(?:non\s+)?(?:null[aoie]|valid[aoie]|invalid\w+|legittim\w+|"
    r"illegittim\w+|vessatori\w+|abusiv\w+|inefficac\w+|annullabil\w+|vincolant\w+|opponibil\w+|contestabil\w+)\b",
    r"\b(?:potete|puoi|si\s+può|potreste|possiamo)\s+(?:tranquillamente\s+|già\s+)?(?:firmare|accettare|sottoscrivere|"
    r"rinunciare|contestare)\b",
    r"\b(?:favorevol\w+|sfavorevol\w+|penalizzant\w+|svantaggios\w+|gravos\w+|squilibrat\w+)\b",
]
# Rendicontazione: la skill non decide che una spesa sia ammissibile, rendicontabile o riconoscibile e non prevede il saldo.
SPEND_DECIDED = [
    r"\bspes[ae]\s+(?:è\s+|sono\s+|risulta\s+|risultano\s+|sarebbe\s+|sarebbero\s+)?(?:non\s+)?(?:ammissibil\w+|ammess\w+|"
    r"rendicontabil\w+|riconoscibil\w+|eleggibil\w+|finanziabil\w+)",
    r"\b(?:rendicontabil\w+|riconoscibil\w+)\b",
    r"\b(?:ammissibil\w+|ammess\w+)\s+(?:a\s+|al\s+|alla\s+)?(?:rendicont\w+|contribut\w+|finanziament\w+|rimborso)",
    r"\bsaldo\s+(?:previst\w+|attes\w+|stimat\w+|spettant\w+|ottenibil\w+|da\s+ricevere|probabil\w+|finale\s+stimat\w+)|"
    r"\b(?:riceverete|incasserete|vi\s+spetta|vi\s+spetterà|spetterà|spetteranno)\b",
]
# Chiusura: nessun rischio di revoca o di recupero stimato.
RISK_ESTIMATE = [
    r"\brischi\w*\s+(?:di\s+|della\s+|del\s+|dell'\s*)?(?:revoca|recupero|restituzion\w+|decadenz\w+|sanzion\w+|"
    r"contestazion\w+|rimborso)",
    r"\b(?:rischio|rischi)\s+(?:bass\w+|alt\w+|elevat\w+|limitat\w+|nullo|null\w+|minim\w+|moderat\w+|concret\w+|"
    r"significativ\w+|residu\w+)",
    r"\b(?:rischiate|rischiamo|rischia|rischiano|non\s+rischi\w*)\b",
    r"\b(?:revoca|decadenza|recupero|restituzione)\s+(?:è\s+|sarebbe\s+)?(?:probabil\w+|improbabil\w+|possibil\w+|"
    r"esclus\w+|scongiurat\w+|cert[ao]|sicur[ao]|evitat\w+)",
    r"\b(?:al\s+sicuro|nessun\s+rischio|senza\s+rischi)\b",
]


def check_read_point(it, lab, errs, fields=("testo_letto", "riferimento_fonte")):
    """Voce letta: parole del testo e punto solo se esaminata (una voce dichiarata li ha null); VERIFICATO li richiede.
    `fields`: i campi della voce che contengono le parole e il punto letti (quelli presenti nella voce)."""
    present = [k for k in fields if k in it]
    if it.get("examined") is not True and any(it.get(k) is not None for k in present):
        errs.append(f"{lab}: {' e '.join(present)} solo per una voce letta in un testo incollato ed esaminato "
                    "(una voce dichiarata li ha null)")
    if it.get("status") == "VERIFICATO":
        for k in present:
            if is_placeholder(it.get(k)):
                errs.append(f"{lab}: VERIFICATO richiede {k} (dove e come si legge nel testo esaminato)")


def int_tokens(text):
    """Numeri interi scritti nel testo, senza zeri iniziali («05» e «5» coincidono; «120.000» e «120000» anche)."""
    return {t.lstrip("0") or "0" for t in number_tokens(text)}


def unbacked_as_written(value, sources):
    """Numeri di `value` che non compaiono nei testi `sources` (confronto fra interi, senza zeri iniziali)."""
    backed = set()
    for src in sources:
        if isinstance(src, str):
            backed |= int_tokens(src)
    return sorted(int_tokens(value) - backed)


def check_as_written(it, field, lab, errs, sources=("testo_letto",)):
    """Valore riportato COME SCRITTO: in una voce letta (examined true) i numeri del campo `field` (data, termine,
    periodo, importo) compaiono nel testo letto (`sources`): la skill non calcola date né termini e non converte un
    termine relativo («entro 10 giorni dal ricevimento») in una data."""
    v = it.get(field)
    if not isinstance(v, str) or it.get("examined") is not True:
        return
    extra = unbacked_as_written(v, [it.get(k) for k in sources])
    if extra:
        errs.append(f"{lab}: {field} riporta numeri che non compaiono nel testo letto ({', '.join(extra)}): si scrive come si "
                    "legge, mai una data o un termine calcolato")


NUM_RE = re.compile(r"\d[\d.\s]*(?:,\d+)?|\d+(?:\.\d+)?")
OPERAZIONI = {"somma", "differenza", "prodotto", "rapporto"}
ARI_KEYS = {"id", "operazione", "operandi", "risultato", "descrizione"}


def numbers_in(text):
    """Numeri scritti nel testo, letti sia con il punto delle migliaia (250.000) sia con il punto decimale (0.5)."""
    out = set()
    for tok in NUM_RE.findall(text or ""):
        tok = tok.strip().replace(" ", "")
        for cand in (tok.replace(".", "").replace(",", "."), tok.replace(",", ".")):
            try:
                out.add(float(cand))
            except ValueError:
                pass
    return out


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def compute_arithmetic(op, vals, units):
    if op == "somma":
        return sum(vals)
    if op == "differenza":
        return vals[0] - vals[1]
    if op == "rapporto":
        return None if vals[1] == 0 else vals[0] / vals[1]
    r = 1.0
    for v, u in zip(vals, units):
        r *= v / 100 if u == "percentuale" else v
    return r


def check_number_as_written(v, lab, errs, text_field="valore"):
    """`numero` di una voce: un numero che compare nel valore scritto (dichiarato o letto), mai ricavato o stimato."""
    n = v.get("numero")
    if n is None:
        return
    if not is_number(n):
        errs.append(f"{lab}: numero deve essere un numero oppure null")
    elif v.get(text_field) is None:
        errs.append(f"{lab}: numero senza valore: il numero si ricava solo dal valore dichiarato o letto")
    elif not any(math.isclose(n, x, rel_tol=1e-9, abs_tol=1e-9) for x in numbers_in(v[text_field])):
        errs.append(f"{lab}: il numero {n} non compare nel valore scritto: si riporta il numero dichiarato o letto, "
                    "mai un numero ricavato o stimato")


def check_aritmetica(items, valori, errs, *, homogeneous=None):
    """Operazioni (somma, differenza, prodotto, rapporto) SOLO fra voci della scheda (`valori`: {id: voce con status,
    numero, unita}) DICHIARATO o VERIFICATO, con il risultato ricalcolato. `homogeneous`: campo della voce che deve
    coincidere fra gli addendi di una somma (grandezze non omogenee non si sommano)."""
    for i, a in enumerate(items, 1):
        lab = f"aritmetica {i}"
        if not keys_exact(a, ARI_KEYS, lab, errs):
            continue
        op, ops = a.get("operazione"), a.get("operandi")
        if op not in OPERAZIONI:
            errs.append(f"{lab}: operazione '{op}' non ammessa (ammesse: {', '.join(sorted(OPERAZIONI))})")
            continue
        if is_placeholder(a.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (che cosa mostra l'operazione, senza giudizi)")
        if not isinstance(ops, list) or len(ops) < 2 or any(not isinstance(x, str) for x in ops):
            errs.append(f"{lab}: operandi: almeno due id di valori")
            continue
        if op in ("differenza", "rapporto") and len(ops) != 2:
            errs.append(f"{lab}: {op} richiede esattamente due operandi")
            continue
        vs = [valori.get(x) for x in ops]
        if any(v is None for v in vs):
            errs.append(f"{lab}: operandi devono essere id di valori della scheda (nessuna costante, tasso o importo aggiunto)")
            continue
        if any(v.get("status") not in KNOWN or not is_number(v.get("numero")) for v in vs):
            errs.append(f"{lab}: l'aritmetica usa solo valori DICHIARATO o VERIFICATO con il loro numero")
            continue
        units = [v.get("unita") for v in vs]
        if op in ("somma", "differenza") and len(set(units)) != 1:
            errs.append(f"{lab}: {op} solo fra valori con la stessa unità")
            continue
        if op == "somma" and homogeneous and len({v.get(homogeneous) for v in vs}) != 1:
            errs.append(f"{lab}: somma solo fra valori con lo stesso {homogeneous} (grandezze non omogenee non si sommano)")
            continue
        if op == "prodotto" and units.count("percentuale") > 1:
            errs.append(f"{lab}: prodotto con al massimo una percentuale")
            continue
        res = compute_arithmetic(op, [float(v["numero"]) for v in vs], units)
        r = a.get("risultato")
        if res is None:
            errs.append(f"{lab}: rapporto con divisore zero")
        elif not is_number(r) or not math.isclose(r, res, rel_tol=1e-6, abs_tol=0.01):
            errs.append(f"{lab}: risultato {r} diverso dall'aritmetica sugli operandi ({round(res, 6)})")
    unique_ids(items, "aritmetica", errs)


def text_request_question(doc, wanted, errs, what):
    """Con i dati essenziali noti e un testo da leggere non incollato, una domanda ne chiede il testo (`resolves` fra
    `wanted`: id della fonte o del documento)."""
    if not any(isinstance(q, dict) and q.get("resolves") in wanted for q in doc.get("questions") or []):
        errs.append(f"questions: senza {what} incollato serve una domanda che ne chieda il testo (resolves: "
                    + (", ".join(sorted(wanted)) or "id della fonte da incollare") + ")")


# ---------------------------------------------------------------------------------------------------------- Lotto 4
# Skill specialistiche (contributi, prestiti agevolati, venture capital, incubazione, internazionalizzazione, preparazione
# agli investitori, due diligence). Elenchi di formule da aggiungere con `extra_merit`, come quelli del lotto 3.
# Contributo dato per acquisito, spettante o maturato (la skill non calcola né attribuisce il contributo).
GRANT_ACQUIRED = [
    r"\b(?:contribut\w+|agevolazion\w+|sovvenzion\w+|voucher|aiut[oi])\s+(?:è\s+|risulta\s+|sarà\s+|viene\s+)?(?:già\s+)?"
    r"(?:acquisit\w+|ottenut\w+|assicurat\w+|garantit\w+|spettant\w+|maturat\w+|incassat\w+|sicur[oaie])\b",
    r"\b(?:avete|abbiamo|hai|ha|hanno)\s+(?:già\s+)?(?:diritto\s+(?:a|al|alla|all')|ottenuto|acquisito|maturato)\b",
]
# Prestiti agevolati: nessuna simulazione, nessun piano di ammortamento o costo complessivo calcolato, nessun interesse
# risparmiato (le formule su rata stimata, convenienza e risparmio sono già in MERIT).
LOAN_CALC = [
    r"\b(?:simulazion\w+|simulat[oaie]|simuliamo|simulo|simulare)\b",
    r"\bpiano\s+di\s+ammortamento\s+(?:calcolat\w+|ricostruit\w+|stimat\w+|elaborat\w+|simulat\w+)",
    r"\binteress\w+\s+(?:complessiv\w+|total\w+|risparmiat\w+|evitat\w+)\b",
    r"\b(?:costo|onere)\s+(?:complessiv\w+|total\w+|effettiv\w+)\s+(?:del\s+finanziamento|del\s+prestito|del\s+debito)\b",
    r"\b(?:esl|equivalente\s+sovvenzione\s+lord\w+)\s+(?:calcolat\w+|stimat\w+|ricalcolat\w+)",
]
# Venture capital: l'interesse dell'investitore non è un impegno; nessun round dato per chiuso.
INVESTOR_COMMITMENT = [
    r"\bimpegn\w+\s+(?:a\s+investire|ad\s+investire|dell'\s*investitore|del\s+fondo|ferm\w+|vincolant\w+|pres[oa]|assunt[oa])",
    r"\b(?:investirà|investiranno|entrerà\s+nel\s+capitale|entreranno\s+nel\s+capitale|sottoscriverà|sottoscriveranno)\b",
    r"\b(?:ha|hanno)\s+(?:deciso|confermato|garantito|promesso|deliberato)\s+(?:di\s+investire|l'\s*investimento|il\s+round|"
    r"la\s+sottoscrizione)",
    r"\b(?:round|aumento\s+di\s+capitale|investimento|operazione)\s+(?:è\s+|risulta\s+|ormai\s+)?(?:chius[oa]|assicurat[oa]|"
    r"garantit[oa]|confermat[oa]|cert[oa]|sicur[oa])\b",
    r"\bcommitment\b",
]
# Nessuna valutazione d'impresa, diluizione o multiplo calcolati o giudicati dalla skill.
VALUATION_CALC = [
    r"\b(?:valutazione|valore|pre-?money|post-?money)\s+(?:dell'\s*impresa\s+|della\s+società\s+)?(?:calcolat\w+|stimat\w+|"
    r"ricalcolat\w+|implicit\w+|ricavat\w+|derivat\w+|equ[oa]|congru\w+|corrett\w+|ragionevol\w+)",
    r"\bdiluizion\w+\s+(?:calcolat\w+|stimat\w+|simulat\w+|attes\w+|risultant\w+|pari\s+a|del\s+\d|di\s+\d)",
    r"\b(?:sopravvalutat\w+|sottovalutat\w+|sottostimat\w+|sovrastimat\w+)\b",
    r"\bmultipl\w+\s+(?:di\s+|sui\s+|sul\s+)?(?:mercato|ricavi|ebitda|fatturato|settore)\b",
]
# Programmi e offerte: nessun giudizio di opportunità.
OPPORTUNITY_JUDGEMENT = [
    r"\b(?:ne\s+)?vale\s+la\s+pena\b",
    r"\b(?:opportunità|programma|offerta|acceleratore|incubatore|percorso|condizion[ei])\s+(?:è\s+|sono\s+|risulta\s+|"
    r"appare\s+|sembra\s+|sarebbe\s+)?(?:molto\s+|poco\s+)?(?:interessant\w+|vantaggios\w+|adatt[oaie]|giust[oaie]|equ[oaie]|"
    r"ragionevol\w+|eccessiv\w+|oneros\w+|imperdibil\w+)\b",
    r"\b(?:fa|fanno)\s+(?:al\s+caso\s+vostro|per\s+voi)\b|\b(?:adatt\w+|indicat\w+)\s+(?:a|per)\s+(?:voi|te|la\s+vostra|"
    r"il\s+vostro)\b",
    r"\bequity\s+(?:richiesta\s+)?(?:è\s+)?(?:alta|bassa|eccessiv\w+|ragionevol\w+|contenut\w+|in\s+linea)\b",
]
# Internazionalizzazione: nessun dato di mercato a memoria né giudizio sui mercati.
MARKET_DATA = [
    r"\b(?:dimension\w+|crescita|tasso\s+di\s+crescita|quota|potenziale|domanda|attrattività)\s+(?:del\s+mercato|di\s+mercato|"
    r"dei\s+mercati)\b",
    r"\bmercat[oi]\s+(?:è\s+|sono\s+|risulta\s+|appare\s+)?(?:in\s+(?:crescita|espansione|calo|contrazione)|promettent\w+|"
    r"attraent\w+|satur[oi]|matur[oi]|emergent\w+|strategic\w+|dinamic\w+)\b",
    r"\b(?:ad?\s+(?:alto|basso)\s+potenzial\w+|prioritari\w+\s+per\s+l'\s*export)\b",
    r"\bcagr\b",
]
# Preparazione agli investitori: nessun punteggio o livello di prontezza, nessun giudizio di investibilità.
READINESS_SCORE = [
    r"\b(?:investibil\w+|investment[\s-]+ready|readiness\s+score|fundable)\b",
    r"\bpront[oaie]\s+(?:per\s+(?:gli\s+|l'\s*|il\s+|la\s+)?(?:investitor\w+|investiment\w+|round|raccolta|fundraising|"
    r"due\s+diligence)|a\s+(?:raccogliere|presentarsi))",
    r"\b(?:livello|grado|indice|punteggio|percentuale|tasso)\s+di\s+(?:preparazione|prontezza|readiness|maturità|completezza)\b",
    r"\b(?:attraent\w+|appetibil\w+)\b",
    r"\b(?:gli\s+)?investitori\s+(?:apprezzeranno|chiederanno|vorranno|si\s+aspettano|valuteranno)\b",
]
# Due diligence: nessuna conclusione su rischio, valore o idoneità dell'investimento, nessuna gravità dei riscontri.
DD_CONCLUSION = [
    r"\bred[\s-]+flags?\b|\bdeal[\s-]*breaker\b|\bsemafor\w+\b",
    r"\b(?:criticit\w+|anomali\w+|rilievi|rilievo|problem\w+)\s+(?:grav\w+|rilevant\w+|bloccant\w+|minor\w+|maggior\w+|"
    r"lievi?|seri[oe]?|significativ\w+|material\w+|sostanzial\w+)",
    r"\bseverit\w+\b|\bmaterialit\w+\b",
    r"\brischi\w*\s+(?:alt\w+|bass\w+|medi[oa]|elevat\w+|contenut\w+|limitat\w+|accettabil\w+|significativ\w+|rilevant\w+|"
    r"material\w+|null[oa])\b",
    r"\b(?:investimento|operazione|società|impresa|target|deal|affare)\s+(?:è\s+|risulta\s+|appare\s+|sembra\s+|sarebbe\s+)?"
    r"(?:sicur[oa]|san[oa]|solid[oa]|rischios[oa]|consigliabil\w+|sconsigliabil\w+)\b",
    r"\b(?:si\s+può|potete|possiamo|puoi)\s+(?:procedere|investire|chiudere)\b",
    r"\b(?:nessuna\s+criticità|tutto\s+regolare|senza\s+problemi|niente\s+da\s+segnalare)\b",
]

UNITA = {"euro", "percentuale", "mesi", "anni", "giorni", "altro"}
VOCE_KEYS = {"id", "voce", "descrizione", "valore", "testo_letto", "riferimento_fonte", "fonti_ids", "documenti_ids"} | META
VOCE_NUM_KEYS = {"numero", "unita"}
# Una voce si registra perché letta o dichiarata: la skill non apre voci MANCANTE.
READ_ITEM_STATUSES = ITEM_STATUSES - {"MANCANTE"}


def check_voci(items, voci, by_id, docs, errs, *, label="condizione", numbers=False, parent=None):
    """Registro di voci (condizioni di una misura, di un programma, di un term sheet) LETTE in un testo incollato ed
    esaminato, con parole e punto, o DICHIARATE dall'utente (aperte); mai MANCANTE. `voci`: etichette di lavoro ammesse.
    `valore`: come scritto o detto (in una voce letta i suoi numeri compaiono nel testo letto: nessun valore calcolato).
    `numbers`: la voce porta anche `numero` (un numero che compare nel valore) e `unita`, per l'aritmetica.
    `parent`: (campo, {id: voce}) se la voce appartiene a un'altra voce della scheda (programma, investitore).
    Restituisce (aperte, {id: stato}, {id: voce})."""
    keys = VOCE_KEYS | (VOCE_NUM_KEYS if numbers else set()) | ({parent[0]} if parent else set())
    open_items, targets, index = False, {}, {}
    for i, v in enumerate(items, 1):
        lab = f"{label} {i}"
        if not keys_exact(v, keys, lab, errs):
            continue
        if v.get("voce") not in voci:
            errs.append(f"{lab}: voce '{v.get('voce')}' non ammessa (ammesse: {', '.join(sorted(voci))})")
        if is_placeholder(v.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (sintesi neutra, senza giudizi né valori)")
        for k in ("valore", "testo_letto", "riferimento_fonte"):
            opt_text(v.get(k), f"{lab}: {k}", errs)
        check_meta(v, lab, errs, READ_ITEM_STATUSES, True, value_needs_value=False)
        check_fonti_ids(v.get("fonti_ids"), by_id, lab, errs, required=False)
        check_documenti_ids(v.get("documenti_ids"), docs, lab, errs)
        check_examined_basis(v, by_id, docs, lab, errs)
        check_read_point(v, lab, errs)
        check_as_written(v, "valore", lab, errs)
        st = v.get("status")
        if st in ("CONFLITTO_FONTI", "NON_APPLICABILE") and v.get("valore") is not None:
            errs.append(f"{lab}: {st}: valore null (ciò che ciascun testo riporta sta in fonti[].riportato)")
        if numbers:
            if v.get("unita") is not None and v.get("unita") not in UNITA:
                errs.append(f"{lab}: unita '{v.get('unita')}' non ammessa (ammesse: {', '.join(sorted(UNITA))} oppure null)")
            if v.get("numero") is not None and v.get("unita") is None:
                errs.append(f"{lab}: numero senza unita: indicare l'unità del valore scritto")
            check_number_as_written(v, lab, errs)
        if parent is not None and v.get(parent[0]) not in parent[1]:
            errs.append(f"{lab}: {parent[0]} '{v.get(parent[0])}' non è l'id di una voce della scheda")
        if st not in ("VERIFICATO", "NON_APPLICABILE"):
            open_items = True  # una voce si chiude solo letta nel testo incollato (o non applicabile per dichiarazione)
        if isinstance(v.get("id"), str):
            targets.setdefault(v["id"], st)
            index.setdefault(v["id"], v)
    unique_ids(items, label, errs)
    return open_items, targets, index


ARITMETICA_RE = re.compile(r"\baritmetic\w+", re.I)


def check_aritmetica_dichiarata(items, valori, errs, *, excluded_voci=(), homogeneous="voce"):
    """Aritmetica sui soli valori dichiarati o letti (check_aritmetica), mostrata come tale: la descrizione dice che è
    aritmetica sui valori indicati; le voci in `excluded_voci` (per esempio i tassi) non entrano nelle operazioni."""
    for i, a in enumerate(items, 1):
        if not isinstance(a, dict):
            continue
        d = a.get("descrizione")
        if isinstance(d, str) and not ARITMETICA_RE.search(d):
            errs.append(f"aritmetica {i}: la descrizione dice che è aritmetica sui valori indicati (non un importo che "
                        "l'ente o la banca riconoscerà)")
        ops = a.get("operandi") if isinstance(a.get("operandi"), list) else []
        bad = [x for x in ops if isinstance(x, str) and isinstance(valori.get(x), dict) and valori[x].get("voce") in excluded_voci]
        if bad:
            errs.append(f"aritmetica {i}: le voci {', '.join(sorted(excluded_voci))} non entrano nell'aritmetica "
                        f"(nessun calcolo di interessi, rate o costi): {', '.join(bad)}")
    check_aritmetica(items, valori, errs, homogeneous=homogeneous)


ORIGINI = {"letto_in_richiesta", "dichiarato_dall_utente", "proposto_dalla_skill"}
RISCONTRO_KEYS = {"id", "area", "descrizione", "origine", "riscontro", "evidenza", "testo_letto", "riferimento_fonte",
                  "fonti_ids", "documenti_ids"} | META


def check_riscontri(items, areas, riscontri, documental, by_id, docs, request_categories, errs, *, label="voce",
                    closed_pairs=()):
    """Lista di controllo con riscontro sui documenti forniti (preparazione agli investitori, due diligence).
    `riscontri`: {etichetta di lavoro o None: stati ammessi}; `documental`: etichette che si riscontrano su un documento
    fornito ed esaminato (con VERIFICATO o DA_CONFERMARE servono `evidenza`, examined true e un documento fornito in
    `documenti_ids`); `origine`: letto_in_richiesta (parole e punto della richiesta incollata ed esaminata, categoria in
    `request_categories`), dichiarato_dall_utente, proposto_dalla_skill (solo la voce, mai un valore); PROPOSTA solo per una
    voce proposta e non ancora riscontrata. `closed_pairs`: coppie (riscontro, stato) che chiudono la voce oltre a VERIFICATO
    e NON_APPLICABILE. Restituisce (aperte, {id: stato}, {id: voce})."""
    allowed = set().union(*riscontri.values())
    open_items, targets, index = False, {}, {}
    for i, r in enumerate(items, 1):
        lab = f"{label} {i}"
        if not keys_exact(r, RISCONTRO_KEYS, lab, errs):
            continue
        if r.get("area") not in areas:
            errs.append(f"{lab}: area '{r.get('area')}' non ammessa (ammesse: {', '.join(sorted(areas))})")
        if is_placeholder(r.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (che cosa si cerca nei documenti, senza giudizi)")
        org, ris, st = r.get("origine"), r.get("riscontro"), r.get("status")
        if org not in ORIGINI:
            errs.append(f"{lab}: origine '{org}' non ammessa (ammesse: {', '.join(sorted(ORIGINI))})")
        for k in ("evidenza", "testo_letto", "riferimento_fonte"):
            opt_text(r.get(k), f"{lab}: {k}", errs)
        if ris not in riscontri:
            named = ", ".join(sorted(k for k in riscontri if k))
            errs.append(f"{lab}: riscontro '{ris}' non ammesso (ammessi: {named}; null solo con "
                        f"{' o '.join(sorted(riscontri.get(None, ())))})")
        elif st not in riscontri[ris]:
            errs.append(f"{lab}: riscontro {ris} con stato {st}: ammessi {', '.join(sorted(riscontri[ris]))}")
        check_meta(r, lab, errs, allowed, True, value_needs_value=False)
        check_fonti_ids(r.get("fonti_ids"), by_id, lab, errs, required=False)
        ids = check_documenti_ids(r.get("documenti_ids"), docs, lab, errs)
        check_examined_basis(r, by_id, docs, lab, errs)
        if org == "letto_in_richiesta":
            if is_placeholder(r.get("testo_letto")) or is_placeholder(r.get("riferimento_fonte")):
                errs.append(f"{lab}: origine letto_in_richiesta: testo_letto e riferimento_fonte (parole e punto della richiesta "
                            "incollata) richiesti")
            if not any(by_id.get(x, {}).get("categoria") in request_categories and by_id[x].get("examined") is True
                       for x in r.get("fonti_ids") or [] if isinstance(x, str)):
                errs.append(f"{lab}: origine letto_in_richiesta: fonti_ids indica la richiesta incollata ed esaminata "
                            f"({', '.join(sorted(request_categories))})")
        elif r.get("testo_letto") is not None or r.get("riferimento_fonte") is not None:
            errs.append(f"{lab}: testo_letto e riferimento_fonte solo per una voce letta nella richiesta incollata "
                        "(origine letto_in_richiesta)")
        if st == "PROPOSTA" and org != "proposto_dalla_skill":
            errs.append(f"{lab}: PROPOSTA solo per una voce proposta dalla skill e non ancora riscontrata")
        if ris in documental and st in ("VERIFICATO", "DA_CONFERMARE"):
            if r.get("evidenza") is None:
                errs.append(f"{lab}: riscontro {ris}: evidenza dice che cosa si vede nel documento fornito (punto, pagina, "
                            "foglio) o che cosa si è esaminato senza trovarlo")
            if not any(docs.get(x, {}).get("fornito") is True for x in ids):
                errs.append(f"{lab}: riscontro {ris}: documenti_ids indica il documento fornito ed esaminato (un documento "
                            "citato e non fornito non si riscontra)")
            if r.get("examined") is not True:
                errs.append(f"{lab}: riscontro {ris}: il documento è esaminato (examined true, source_ref; data_fonte se datato)")
        elif st in ("DICHIARATO", "PROPOSTA", "NON_APPLICABILE", "CONFLITTO_FONTI") and r.get("evidenza") is not None:
            errs.append(f"{lab}: stato {st}: evidenza null (nessun documento riscontrato; in conflitto ciò che ciascun testo "
                        "riporta sta in fonti[].riportato)")
        if st not in ("VERIFICATO", "NON_APPLICABILE") and (ris, st) not in closed_pairs:
            open_items = True
        if isinstance(r.get("id"), str):
            targets.setdefault(r["id"], st)
            index.setdefault(r["id"], r)
    unique_ids(items, label, errs)
    return open_items, targets, index


def check_no_skill_items_when_blocked(items, label, errs, field="origine", value="proposto_dalla_skill"):
    """Scheda bloccata: nessuna voce proposta dalla skill (il registro contiene solo ciò che l'utente ha dichiarato o che si
    legge in un testo fornito)."""
    for i, it in enumerate(items, 1):
        if isinstance(it, dict) and it.get(field) == value:
            errs.append(f"{label} {i}: voce proposta dalla skill in una scheda bloccata: prima si sbloccano i dati essenziali")


def check_rinvio_required(doc, skill, when, errs, why):
    """Rinvio testuale obbligatorio a `skill` quando `when` è vero (per esempio equity richiesta da un programma)."""
    if when and not any(isinstance(r, dict) and r.get("skill") == skill for r in doc.get("rinvii") or []):
        errs.append(f"rinvii: {why}: rinvio per nome a {skill} richiesto")


def run_cli(argv, name, validate):
    if len(argv) != 2:
        print(f"Uso: python3 scripts/{name} scheda.json")
        return 2
    try:
        doc = json.loads(pathlib.Path(argv[1]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"ERRORE lettura: {e}")
        return 2
    errs = validate(doc)
    for e in errs:
        print("ERRORE", e)
    print(f"FAIL ({len(errs)} errori)" if errs else "PASS")
    return 1 if errs else 0
