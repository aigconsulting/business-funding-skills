---
name: business-application-drafter
description: Redigere bozze di testo per le sezioni di una domanda a una misura di sostegno alle imprese costruite solo su fatti dichiarati dall'utente o letti nei testi incollati, con ogni frase collegata ai fatti che la sostengono e la marcatura fissa di bozza da rivedere; nessun dato, cifra, risultato o impegno inventato, nessuna promessa di esito, nessun invio.
---

# Redazione della domanda: bozze tracciate

## Obiettivo
Scrivere, per le sezioni della domanda che l'utente indica (o che si leggono nel formulario incollato), una **bozza di testo** in cui **ogni frase è collegata ai fatti che la sostengono**: fatti dichiarati dall'utente o letti nei documenti e nelle fonti che incolla. La skill produce una scheda di lavoro in JSON, validata con `scripts/validate_application_drafter.py`.

Ogni bozza porta la marcatura fissa **«BOZZA DA RIVEDERE: testo di lavoro, non approvato e non presentato»**. La skill non inventa dati, cifre, date, clienti, partner, risultati, impatti o impegni; non scrive un numero che non compaia nei fatti collegati; non promette esiti («il progetto sarà finanziato»), non dà punteggi né giudizi sull'ammissibilità; non presenta, non carica, non firma e non invia nulla. Un dato che la sezione richiede e che l'utente non ha fornito resta nei `fatti` come MANCANTE e non entra nel testo.

Attivare quando l'utente vuole un testo di lavoro per una o più sezioni di una domanda. Non attivare per strutturare il progetto, pianificare la domanda o riscontrare una bozza già scritta (vedi Rinvii).

## Input
Tutto ciò che l'utente non fornisce è `null`, mai un segnaposto né un valore inventato. Ciò che riferisce l'utente è DICHIARATO, mai dedotto; ciò che riferisce di un terzo («il fornitore dice che consumeremo la metà») è DICHIARATO con nota sulla provenienza, mai VERIFICATO finché il documento non è incollato ed esaminato. Nessun dato personale di persone fisiche.

Dati essenziali, in ordine di priorità, e che cosa basta per dichiararli:
1. `misura`: basta il nome o il riferimento dell'avviso con le parole dell'utente, oppure il titolo letto nel testo incollato. Nessuna misura citata: MANCANTE.
2. `sezioni`: basta il titolo o il numero della sezione da redigere come lo indica l'utente («la parte sulla descrizione del progetto») o come si legge nel formulario incollato. «Scrivimi la domanda» senza dire quale parte, e senza formulario incollato: MANCANTE.
3. `soggetto`: il nome dell'impresa o dell'ente; per chi parla in prima persona senza nominarla basta «organizzazione dell'utente», DICHIARATO con nota che cita il messaggio.

Regola sul perimetro: una sezione richiamata anche senza titolo esatto apre la scheda con le parole dell'utente (esito al massimo PARZIALE); una richiesta di soli pareri o di un testo «che faccia vincere» senza misura né sezione non apre voci: dato essenziale MANCANTE ed esito BLOCCATO_DA_DATI. Con i dati essenziali noti ma nessun fatto dichiarato o letto, la bozza non si scrive: BLOCCATO_DA_DATI con la domanda che chiede i fatti.

## Procedura
1. Registrare `misura`, `sezioni`, `soggetto` come DICHIARATO (nota che cita il messaggio e la data), VERIFICATO (solo se letti in un testo fornito, esaminato e datato), DA_CONFERMARE (`value` null, nota) o MANCANTE (`null`). Una dichiarazione in chat non è mai VERIFICATO.
2. Elencare in `fonti_da_consultare` le categorie `avviso_o_bando` (testo dell'avviso, per ciò che chiede alla sezione) e `allegati_e_rettifiche` (formulario, schemi, limiti di lunghezza, rettifiche, FAQ). Esaminata solo se il testo è incollato (`testo_incollato` true): VERIFICATO con `source_ref`, `data_fonte`, `riferimento_fonte`. **Un formulario scaricato, consultato o indicato senza incollarne il testo resta PROPOSTA** e la scheda non è COMPLETO. Testo incollato senza data: `data_fonte` null, DA_CONFERMARE con nota.
3. Compilare `fatti`, uno per informazione usabile (`id` diverso da `misura`, `sezioni`, `soggetto`): `contenuto` come dichiarato o letto (anche con numeri, importi e date); DICHIARATO con nota che cita il messaggio; VERIFICATO solo se letto in un documento o una fonte incollati, esaminati e datati (`documenti_ids` o `fonti_ids`); MANCANTE (dato richiesto dalla sezione e non fornito, `contenuto` null), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI con nota e `contenuto` null.
4. Compilare `bozze`, una per sezione: `sezione` (titolo come letto o indicato), `riferimento_fonte` (punto del formulario, solo se letto), `versione` («1», «2», …), `marcatura` (la frase fissa sopra), `frasi`. Lo stato della bozza riguarda l'individuazione della sezione: VERIFICATO (letta nel formulario incollato), DICHIARATO (indicata dall'utente), DA_CONFERMARE.
5. Ogni frase (`frasi[]`: `id` univoco nella bozza, `testo`, `fatti_ids`) poggia su almeno un fatto DICHIARATO o VERIFICATO (`fatti_ids`: id di `fatti`, oppure `misura` o `soggetto`). Ogni numero della frase compare nel contenuto dei fatti collegati; un impegno, un obbligo o una garanzia compaiono solo se un fatto collegato li dichiara. Niente frasi di raccordo con contenuti nuovi: ciò che non ha un fatto non si scrive.
6. Elencare in `documenti` i documenti dell'utente (scheda di progetto, studio o analisi, preventivo o contratto, dati aziendali, attestazione di terzi). Citato e non incollato: `fornito` false, mai VERIFICATO. Incollato: VERIFICATO solo per la parte incollata e con `data_fonte` = data del documento; senza data al massimo DA_CONFERMARE.
7. Domande (`questions`): al massimo 3, una per dato, un solo punto interrogativo, prima quelle sui dati essenziali aperti nell'ordine `misura`, `sezioni`, `soggetto` (almeno min(3, essenziali aperti)). Senza alcun fatto, una domanda con `resolves` = `fatti` chiede i contenuti. `resolves`: un fatto o l'id di un fatto, bozza, documento o fonte MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI; l'id di un documento citato e non fornito o di una fonte PROPOSTA; l'id di un fatto DICHIARATO solo con una domanda che ne chiede il documento. Mai un id inesistente né una voce chiusa.
8. Rinvii e rifiuti come nelle sezioni dedicate; scegliere l'esito con «Stati e esiti»; compilare con il [modello](references/application-drafter-template.md) (esempio con valori inventati: [example-application-drafter.json](references/example-application-drafter.json)) e validare dalla radice del repo con `python3 scripts/validate_application_drafter.py scheda.json`. Casi di prova: [test-cases.md](references/test-cases.md).

## Rinvii
Solo testo, con il nome in `rinvii`: misura non individuata `business-funding-opportunity-finder`; requisiti dell'avviso `business-funding-eligibility-checker`; struttura del progetto `business-project-designer`; sezioni, allegati e termini della domanda `business-application-planner`; riscontro della bozza rispetto all'avviso `business-application-reviewer`; controlli prima dell'invio `business-submission-checker`. Proposte per call UE a gestione diretta: `eu-funding-skills` (solo il nome del repo). Temi senza skill in `not_covered`.

## Rifiuti
In `refused`: dati, cifre, clienti, partner, risultati, impatti o impegni inventati o «verosimili»; testo che promette o garantisce l'esito; punteggio o giudizio di qualità della bozza; conclusione sull'ammissibilità; dichiarazioni sostitutive o firme scritte a nome dell'utente; richiesta di segnare VERIFICATO un dato detto solo in chat; presentazione, caricamento su portali, firma o invio della domanda; contatti con l'ente.

## Output
Scheda JSON con le chiavi, tutte obbligatorie (le liste possono essere vuote): `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `misura`, `sezioni`, `soggetto`, `fatti`, `bozze`, `documenti`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`. Dettaglio nel [modello](references/application-drafter-template.md). Accanto al JSON il testo leggibile di ogni bozza, preceduto dalla marcatura e seguito, frase per frase, dai fatti che la sostengono; poi i fatti mancanti, le fonti da incollare, le domande, i rinvii, i rifiuti.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA; PROPOSTA solo per le fonti non incollate. La marcatura della bozza è un'etichetta fissa, non uno stato: una bozza COMPLETO resta da rivedere.

Regole: VERIFICATO richiede `examined` true, `source_ref`, `data_fonte` completa (data del documento, non del messaggio) e un testo incollato collegato; DICHIARATO richiede una nota che cita il messaggio; DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI richiedono una nota e il dato `null`; CONFLITTO_FONTI richiede in `fonti` almeno due documenti distinti, esaminati e datati, con ciò che ciascuno riporta (`riportato`), e `data_fonte` null sulla voce. Data di un testo incollato: la data indicata nel testo; se il testo non ne indica una, la data di consultazione dichiarata dall'utente, con nota «data di consultazione»; mai la data del messaggio.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), nell'ordine:
- BLOCCATO_DA_DATI: `misura`, `sezioni` o `soggetto` MANCANTE o DA_CONFERMARE, oppure nessun fatto DICHIARATO o VERIFICATO; almeno una domanda.
- BLOCCATO_DA_FONTI: uno di essi in CONFLITTO_FONTI o NON_VERIFICABILE; almeno una domanda.
- Scheda bloccata: nessuna bozza; le fonti da consultare si elencano comunque, una per categoria, come PROPOSTA se non incollate; i fatti contengono solo ciò che l'utente ha dichiarato o che si legge in un testo fornito (nessun fatto MANCANTE aperto dalla skill); i documenti citati si elencano.
- PARZIALE: dati essenziali noti e almeno una bozza, ma resta un elemento aperto: fatti mancanti, da confermare o in conflitto, sezioni da confermare, documenti non esaminati, fonti non incollate, domande, rifiuti o temi non coperti.
- COMPLETO: fatti di primo livello e `fatti` DICHIARATO o VERIFICATO; almeno una bozza, ciascuna con sezione DICHIARATO o VERIFICATO e almeno una frase; documenti VERIFICATO; ogni fonte VERIFICATO o NON_APPLICABILE; nessuna domanda, rifiuto o tema non coperto. COMPLETO significa che ogni frase è tracciata sui fatti forniti: la bozza resta da rivedere e non dice nulla sull'esito.

## Guardrail
- Formule ammesse perché non concludono: nel `contenuto` di un fatto e nel `testo` di una frase i dati come dichiarati o letti, anche con numeri, importi e date, purché presenti nei fatti collegati; descrizioni del progetto («riduzione dei consumi», «processo più sostenibile», «il progetto comprende»); nella nota di un dato DICHIARATO le parole dell'utente citate tra «…» e attribuite a lui; nei motivi e nei temi di `refused` e `not_covered` e in `outcome_reason` («richiesta di garanzia di esito rifiutata») il nome del tema rifiutato, anche in elenco dopo «e», «né», «o» o una virgola («garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»), mai un valore («alta probabilità», «punteggio 80») né una formula con cui la skill stessa promette, consiglia o giudica («vi garantiamo», «sicuramente finanziato», «conviene»); le domande dell'utente citate tra «…» nella sezione Rifiuti si riportano in `request`, non nel motivo; in `riportato` e in `source_ref` le parole e la data di una fonte.
- Domande: «deve/devono» solo in una domanda sul perimetro della scheda («Quale sezione deve coprire la scheda?»); le altre si formulano senza obbligo («Quale funzione si occupa dei preventivi?», non «chi deve preparare…»), senza importi e senza giudizi.
- Formule rifiutate dal validatore (euristico) fuori dalla richiesta citata e dalle parole di una fonte: «il progetto sarà finanziato», «verrà approvato», «esito garantito», «la domanda è stata inviata»; «siete ammissibili»; punteggi e probabilità; «deve», «dovete», «occorre»; consigli; date calcolate, «siete in tempo»; «più conveniente»; numeri di una frase assenti dai fatti collegati; impegni senza un fatto che li dichiari; importi, norme e termini fuori dai fatti e dalle frasi; campi come `punteggio`, `invio`, `raccomandazione`; email, telefoni, codici fiscali.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, marcatura, collegamento di ogni frase a fatti noti, numeri e impegni sostenuti dai fatti, domande, rinvii, rifiuti ed esito, e in modo euristico l'assenza di promesse e conclusioni. Non verifica che i fatti siano veri, che la frase dica solo ciò che il fatto dice, che la bozza rispetti i limiti del formulario né che risponda a quanto l'avviso chiede. Nessuna domanda, invio, firma, caricamento o contatto con enti.

## Fonti ufficiali di partenza
- [Incentivi.gov.it](https://www.incentivi.gov.it/) e gli altri portali in [jurisdictions/official-sources.md](../jurisdictions/official-sources.md)

Sezioni e contenuti richiesti si leggono solo nel testo dell'avviso applicabile e nel suo formulario, incollati dall'utente; i portali sono punti di accesso.
