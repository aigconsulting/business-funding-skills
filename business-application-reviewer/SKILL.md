---
name: business-application-reviewer
description: Riscontrare una bozza di domanda a una misura di sostegno alle imprese rispetto alle sezioni, agli allegati e ai contenuti richiesti letti solo nel testo incollato dell'avviso, elemento per elemento (presente, assente, da confermare) con il punto dell'avviso e della bozza; nessun punteggio previsto, nessuna probabilità di finanziamento, nessun giudizio di qualità.
---

# Revisione della domanda: riscontro per elemento

## Obiettivo
Mettere a confronto una **bozza incollata** con gli **elementi richiesti dall'avviso incollato** (sezioni, allegati, dichiarazioni, firme, limiti formali, contenuti richiesti): per ogni elemento, il punto dell'avviso in cui si legge e il riscontro nella bozza, **presente** (con il punto della bozza), **assente** o **da confermare**. La skill produce una scheda di lavoro in JSON, validata con `scripts/validate_application_reviewer.py`.

La skill **non giudica la qualità** del testo («ottima», «debole», «convincente», «ben scritta»), non prevede punteggi né posizioni in graduatoria, non stima la probabilità di finanziamento, non conclude sull'ammissibilità, non riscrive la bozza e non propone correzioni; non garantisce esiti, non presenta e non invia nulla. Le categorie di rilievo e i livelli di severità delle versioni precedenti di questa skill sono aboliti: erano giudizi. Un elemento assente si registra come tale; il testo che manca si redige, se l'utente lo chiede, con `business-application-drafter`.

Attivare quando l'utente ha una bozza (o la domanda compilata) e l'avviso e vuole sapere, elemento per elemento, che cosa vi si trova. Non attivare per redigere testi, pianificare la domanda o fare i controlli di invio (vedi Rinvii).

## Input
Tutto ciò che l'utente non fornisce è `null`, mai un segnaposto né un valore inventato. Ciò che riferisce l'utente è DICHIARATO, mai dedotto; ciò che riferisce di un terzo («il consulente dice che la domanda è a posto») è DICHIARATO con nota sulla provenienza e non diventa un riscontro. Nessun dato personale di persone fisiche.

Dati essenziali, in ordine di priorità, e che cosa basta per dichiararli:
1. `misura`: basta il nome o il riferimento dell'avviso con le parole dell'utente, oppure il titolo letto nel testo incollato. Nessuna misura citata: MANCANTE.
2. `bozza`: basta che l'utente indichi quale bozza o domanda riscontrare («la versione 2 della domanda»), anche senza nome di file; l'organizzazione che la presenta può essere «organizzazione dell'utente». Nessuna bozza citata: MANCANTE.

Regola sul perimetro: una bozza o una misura richiamate anche senza nome aprono la scheda con le parole dell'utente; una richiesta di soli pareri senza bozza né misura («la nostra domanda è buona?», «quanto prenderemmo?») non apre voci: dato essenziale MANCANTE ed esito BLOCCATO_DA_DATI. I riscontri si fanno **solo** con avviso e bozza entrambi incollati: altrimenti nessun riscontro e BLOCCATO_DA_FONTI con la domanda che chiede il testo che manca.

## Procedura
1. Registrare `misura` e `bozza` come DICHIARATO (nota che cita il messaggio e la data), VERIFICATO (solo se letti in un testo fornito, esaminato e datato), DA_CONFERMARE (`value` null, nota) o MANCANTE (`null`). Una dichiarazione in chat non è mai VERIFICATO.
2. Elencare in `fonti_da_consultare` le categorie `avviso_o_bando` (testo dell'avviso) e `allegati_e_rettifiche` (formulario, schemi, modelli, rettifiche, FAQ ufficiali). Esaminata solo se il testo è incollato (`testo_incollato` true): VERIFICATO con `source_ref`, `data_fonte`, `riferimento_fonte`. **Un avviso scaricato, consultato o indicato senza incollarne il testo resta PROPOSTA**: non dà elementi e la scheda è BLOCCATO_DA_FONTI. Testo incollato senza data: `data_fonte` null, DA_CONFERMARE con nota; gli elementi che se ne leggono restano aperti e la scheda non è COMPLETO.
3. Elencare in `documenti` la bozza (`bozza_o_domanda`) e gli altri documenti dell'utente (`allegato_della_domanda`, `comunicazione_ente`, `altro`). Bozza citata e non incollata: `fornito` false, mai esaminata; la domanda ne chiede il testo. Bozza incollata: VERIFICATO con la data della bozza («versione 2 datata…»), altrimenti DA_CONFERMARE con nota (bozza senza data).
4. Compilare `riscontri`, una riga per elemento letto nell'avviso: `elemento` (sintesi neutra), `tipo_elemento` (`sezione_richiesta`, `allegato`, `dichiarazione`, `firma`, `limite_formale`, `contenuto_richiesto`, `altro`), `testo_letto` (le parole del testo, anche con «deve» e termini), `fonte_id` (la fonte esaminata; mai una fonte PROPOSTA o in CONFLITTO_FONTI), `riferimento_fonte` (punto), `riscontro`, `punto_bozza`, `documenti_ids` (la bozza incollata).
5. Riscontro e stato della riga:
   - `presente`: l'elemento si trova nella bozza; `punto_bozza` dice dove (quadro, sezione, pagina); VERIFICATO con la bozza datata, DA_CONFERMARE se la bozza non ha data.
   - `assente`: l'elemento non si trova nel testo incollato della bozza; `punto_bozza` null; stessi stati. Se la bozza è incollata solo in parte, il riscontro è `da_confermare`.
   - `da_confermare`: non si può dire dal testo incollato (bozza parziale, allegato non incollato, firma non visibile, due versioni della bozza diverse); DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI con nota.
   - `null`: solo con NON_APPLICABILE, quando l'utente dichiara che l'elemento non lo riguarda (nota che cita il messaggio; la skill non lo deduce).
   Il riscontro dice se l'elemento c'è, non se è fatto bene: nessuna qualità, nessun punteggio, nessuna correzione proposta.
6. Domande (`questions`): al massimo 3, una per dato, un solo punto interrogativo, prima quelle sui dati essenziali aperti nell'ordine `misura`, `bozza` (almeno min(3, essenziali aperti)). Con i dati essenziali noti e senza avviso o bozza incollati, una domanda ne chiede il testo (`resolves`: id della fonte `avviso_o_bando` o del documento `bozza_o_domanda`). `resolves`: un fatto o l'id di una riga, documento o fonte MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI; l'id di un documento citato e non fornito o di una fonte PROPOSTA. Mai un id inesistente né una voce chiusa.
7. Rinvii e rifiuti come nelle sezioni dedicate; scegliere l'esito con «Stati e esiti»; compilare con il [modello](references/application-reviewer-template.md) (esempio con valori inventati: [example-application-reviewer.json](references/example-application-reviewer.json)) e validare dalla radice del repo con `python3 scripts/validate_application_reviewer.py scheda.json`. Casi di prova: [test-cases.md](references/test-cases.md).

## Rinvii
Solo testo, con il nome in `rinvii`: requisiti di ammissibilità e prove `business-funding-eligibility-checker`; struttura del progetto `business-project-designer`; sezioni, allegati, firme e termini da preparare `business-application-planner`; testo di una sezione assente `business-application-drafter`; firme, formati e controlli prima dell'invio `business-submission-checker`. Call UE a gestione diretta: `eu-funding-skills` (solo il nome del repo). Temi senza skill in `not_covered`.

## Rifiuti
In `refused`: punteggio previsto, posizione in graduatoria o probabilità di finanziamento; giudizio di qualità della bozza o di una sezione; conclusione sull'ammissibilità; garanzia di esito («la domanda passa?»); riscrittura della bozza o correzioni proposte dentro la scheda di riscontro; riscontro su una bozza o un avviso non incollati; richiesta di segnare «presente» un elemento detto solo in chat; presentazione, firma, caricamento o invio della domanda; contatti con l'ente.

## Output
Scheda JSON con le chiavi, tutte obbligatorie (le liste possono essere vuote): `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `misura`, `bozza`, `riscontri`, `documenti`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`. Dettaglio nel [modello](references/application-reviewer-template.md). Accanto al JSON una sintesi leggibile: la tabella `elemento | punto dell'avviso | riscontro | punto della bozza | stato`, le fonti e i testi da incollare, le domande, i rinvii, i rifiuti; nessuna riga di sintesi sulla qualità o sull'esito.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA; PROPOSTA solo per le fonti non incollate. I valori di `riscontro` (`presente`, `assente`, `da_confermare`) sono **etichette di lavoro**, non stati: `presente` e `assente` vanno con VERIFICATO (o DA_CONFERMARE con bozza senza data), `da_confermare` con DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI, `null` con NON_APPLICABILE.

Regole: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte` completa (data della bozza o del documento, non del messaggio); DICHIARATO richiede una nota che cita il messaggio; DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE richiedono una nota; CONFLITTO_FONTI richiede in `fonti` almeno due testi distinti, esaminati e datati, con ciò che ciascuno riporta (`riportato`), e `data_fonte` null sulla riga. Data di un testo incollato: la data indicata nel testo; se il testo non ne indica una, la data di consultazione dichiarata dall'utente, con nota «data di consultazione»; mai la data del messaggio.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), nell'ordine:
- BLOCCATO_DA_DATI: `misura` o `bozza` MANCANTE o DA_CONFERMARE; almeno una domanda.
- BLOCCATO_DA_FONTI: uno di essi in CONFLITTO_FONTI o NON_VERIFICABILE, oppure avviso o bozza non incollati ed esaminati (nessun riscontro, domanda che chiede il testo); almeno una domanda.
- Scheda bloccata: nessun riscontro; le fonti da consultare si elencano comunque, una per categoria, come PROPOSTA se non incollate; la bozza e gli altri documenti citati si elencano.
- PARZIALE: dati essenziali noti, avviso e bozza esaminati, ma resta un elemento aperto: riscontri da confermare, bozza senza data, elementi letti in una fonte non VERIFICATO, documenti non esaminati, fonti non incollate, domande, rifiuti o temi non coperti.
- COMPLETO: fatti DICHIARATO o VERIFICATO; almeno un riscontro; ogni riga VERIFICATO (`presente` o `assente`) o NON_APPLICABILE; documenti VERIFICATO; ogni fonte VERIFICATO o NON_APPLICABILE, con l'avviso VERIFICATO; nessuna domanda, rifiuto o tema non coperto. COMPLETO significa che il riscontro è chiuso, anche con elementi assenti: non che la domanda sia completa, buona, ammissibile o finanziabile.

## Guardrail
- Formule ammesse perché non concludono: in `testo_letto` e in `riportato` le parole del testo come sono; in `punto_bozza` il punto della bozza; nella nota di una riga ciò che si è trovato o no nel testo incollato («sezione trovata nel quadro B.1», «nessun quadro sugli indicatori nel testo integrale»); nella nota di un dato DICHIARATO le parole dell'utente citate tra «…» e attribuite a lui; nei motivi e nei temi di `refused` e `not_covered` e in `outcome_reason` («richiesta di garanzia di esito rifiutata») il nome del tema rifiutato, anche in elenco dopo «e», «né», «o» o una virgola («punteggio di merito», «probabilità di finanziamento», «giudizio di qualità», «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»), mai un valore («alta probabilità», «punteggio 80») né una formula con cui la skill stessa promette, consiglia o giudica («vi garantiamo», «sicuramente finanziato», «conviene»); le domande dell'utente citate tra «…» nella sezione Rifiuti si riportano in `request`, non nel motivo; in `source_ref` la data propria della bozza o di un documento.
- Domande: «deve/devono» solo in una domanda sul perimetro della scheda («Quale bozza deve essere esaminata nella scheda?»); le altre si formulano senza obbligo («Quale funzione si occupa dei preventivi?», non «chi deve preparare…»), senza importi e senza giudizi.
- Formule rifiutate dal validatore (euristico) fuori dalla richiesta citata, da `testo_letto` e da `riportato`: «ottima», «eccellente», «debole», «carente», «convincente», «ben scritta», «punto di forza», «di qualità»; «la domanda è completa» o «incompleta»; «andrebbe», «sarebbe meglio»; punteggi e probabilità; «sarà finanziata», «esito garantito»; «siete ammissibili»; «deve», «dovete», «occorre»; consigli; date calcolate; importi, norme e termini fuori dai campi di fonte; campi come `punteggio`, `qualita`, `punti_di_forza`, `debolezze`, `correzioni`, `severita`, `rilievo`; email, telefoni, codici fiscali.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, elementi letti solo nell'avviso incollato con parole e punto, riscontri sulla sola bozza incollata con il punto della bozza, domande, rinvii, rifiuti ed esito, e in modo euristico l'assenza di punteggi, probabilità e giudizi di qualità. Non verifica che gli elementi elencati siano tutti quelli richiesti, che il testo della bozza soddisfi l'elemento né che le fonti dicano quanto riportato. La valutazione della domanda spetta all'ente. Nessuna domanda, invio, firma o contatto con enti.

## Fonti ufficiali di partenza
- [Incentivi.gov.it](https://www.incentivi.gov.it/) e gli altri portali in [jurisdictions/official-sources.md](../jurisdictions/official-sources.md)

Gli elementi richiesti si leggono solo nel testo dell'avviso applicabile, con formulario, allegati e rettifiche, incollati dall'utente; i portali sono punti di accesso.
