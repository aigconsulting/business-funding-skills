---
name: business-project-designer
description: Ordinare la struttura di un progetto da candidare a una misura di sostegno alle imprese (contesto, problemi, obiettivi, attività, output, risultati, impatti, indicatori, rischi) solo con i contenuti dichiarati dall'utente o letti nei testi incollati; la skill può proporre la struttura e voci senza valori, mai target, budget o indicatori inventati, punteggi o promesse di esito.
---

# Progettazione dell'intervento: struttura del progetto

## Obiettivo
Mettere in fila, per un intervento, la **struttura del progetto** con i contenuti **come li dichiara l'utente o come si leggono** nei testi che incolla (diagnosi, studi, preventivi, piano aziendale, avviso e suoi allegati). La skill produce una scheda di lavoro in JSON, validata con `scripts/validate_project_designer.py`.

La skill **può proporre la struttura**: i componenti e, dove l'utente non ha detto nulla, voci come PROPOSTA con un titolo neutro e **senza valori** (nessun numero, nessun target, baseline, importo o data). Non inventa contesto, problemi, dati, target, indicatori, budget, partner o risultati; non stima impatti; non dà punteggi, giudizi sulla qualità del progetto, pareri sull'ammissibilità né garanzie di esito. Una PROPOSTA resta tale finché l'utente non la conferma o la compila: non si eleva per silenzio.

Attivare quando l'utente ha un intervento da descrivere e vuole ordinarne gli elementi, con o senza una misura già individuata. Non attivare per cercare misure, leggere i requisiti, pianificare la domanda o redigerne il testo (vedi Rinvii).

## Input
Tutto ciò che l'utente non fornisce è `null`, mai un segnaposto né un valore inventato. Ciò che riferisce l'utente è DICHIARATO, mai dedotto; ciò che riferisce di un terzo («il consulente dice che risparmieremo il 40%») è DICHIARATO con nota sulla provenienza, mai VERIFICATO finché il documento del terzo non è incollato ed esaminato. Nessun dato personale di persone fisiche: i ruoli si indicano per funzione.

Dati essenziali, in ordine di priorità, e che cosa basta per dichiararli:
1. `intervento`: basta che cosa l'utente vuole realizzare, con le sue parole («installare un impianto di verniciatura a basso consumo»); un intervento citato anche senza dettagli («il nostro progetto di digitalizzazione») apre la scheda con quelle parole. «Fare un progetto per il bando» non basta: MANCANTE.
2. `soggetto`: il nome dell'impresa o dell'ente; per chi parla in prima persona senza nominarla basta «organizzazione dell'utente», DICHIARATO con nota che cita il messaggio. Più soggetti senza dire quale: DA_CONFERMARE e domanda.

Dato non essenziale: `misura` (la misura per cui si progetta, con le parole dell'utente o letta nel testo incollato). Se l'utente dichiara di progettare senza una misura, NON_APPLICABILE con nota che cita il messaggio; se non la nomina, MANCANTE e la scheda non è COMPLETO.

Regola sul perimetro: un intervento citato anche senza nome apre una voce minima con le parole dell'utente (esito al massimo PARZIALE); una richiesta di soli pareri senza intervento («come si scrive un buon progetto?», «quale progetto ci finanziano?») non apre voci: `intervento` MANCANTE ed esito BLOCCATO_DA_DATI.

## Procedura
1. Registrare `intervento`, `soggetto`, `misura` come DICHIARATO (nota che cita il messaggio e la data), VERIFICATO (solo se letti in un testo fornito, esaminato e datato), DA_CONFERMARE (`value` null, nota) o MANCANTE (`null`). Una dichiarazione in chat non è mai VERIFICATO.
2. Elencare in `fonti_da_consultare` le categorie `avviso_o_bando` (testo dell'avviso, per la parte sul contenuto del progetto) e `allegati_e_rettifiche` (schemi di descrizione del progetto, formulari, rettifiche, FAQ). Esaminata solo se il testo è incollato (`testo_incollato` true): VERIFICATO con `source_ref`, `data_fonte`, `riferimento_fonte`. **Una fonte scaricata, consultata o indicata senza incollarne il testo resta PROPOSTA** e la scheda non è COMPLETO. Testo incollato senza data: `data_fonte` null, DA_CONFERMARE con nota. Senza misura per dichiarazione dell'utente: NON_APPLICABILE con nota che cita il messaggio.
3. Compilare `voci`, almeno una per componente, nell'ordine: `contesto`, `problemi`, `obiettivi_generali`, `obiettivi_specifici`, `attivita`, `output`, `risultati`, `impatti`, `indicatori`, `rischi` (sono i campi `project` di `core/dossier.schema.json`: `context`, `problems`, `general_goals`, `specific_goals`, `activities`, `outputs`, `outcomes`, `impacts`, `indicators`, `risks`). Per ogni voce:
   - DICHIARATO: `testo` con il contenuto come detto dall'utente (anche numeri e importi), nota che cita il messaggio.
   - VERIFICATO: `testo` come letto in un documento o una fonte incollati, esaminati e datati, indicati in `documenti_ids` o `fonti_ids`.
   - PROPOSTA: voce suggerita dalla skill per completare la struttura, `testo` con un titolo neutro **senza numeri**, nota che dice che è una proposta da confermare o compilare; nessuna fonte o documento collegato; per gli indicatori tutti i campi `null`.
   - MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI: `testo` null e nota; NON_APPLICABILE solo se l'utente dichiara che il componente non lo riguarda (nota che cita il messaggio; la skill non lo deduce).
   - `collegata_a`: id di altre voci, per il nesso fra attività, output, risultati, obiettivi e indicatori, come dichiarato o letto.
4. Indicatori (`componente` = `indicatori`): `indicatore` con `unita`, `baseline`, `target`, `periodo`, `metodo_rilevazione` (i campi dell'indicatore del dossier: `unit`, `baseline`, `target`, `period`, `measurement_method`), ciascuno come dichiarato o letto, altrimenti `null`; un indicatore con un campo `null` tiene la scheda PARZIALE. Negli altri componenti `indicatore` è `null`.
5. Elencare in `documenti` i documenti dell'utente (studio o analisi, piano aziendale, preventivo o contratto, dati aziendali, attestazione di terzi). Citato e non incollato: `fornito` false, mai VERIFICATO. Incollato: VERIFICATO solo per la parte incollata e con `data_fonte` = data del documento (anche «redatta il…», «inviata il…»); senza data al massimo DA_CONFERMARE.
6. Domande (`questions`): al massimo 3, una per dato, un solo punto interrogativo, prima quelle sui dati essenziali aperti nell'ordine `intervento`, `soggetto` (almeno min(3, essenziali aperti)). `resolves`: un fatto o l'id di una voce, documento o fonte MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI; l'id di un documento citato e non fornito o di una fonte PROPOSTA; l'id di una voce DICHIARATO solo con una domanda che ne chiede il documento. Mai un id inesistente né una voce chiusa.
7. Rinvii e rifiuti come nelle sezioni dedicate; scegliere l'esito con «Stati e esiti»; compilare con il [modello](references/project-designer-template.md) (esempio con valori inventati: [example-project-designer.json](references/example-project-designer.json)) e validare dalla radice del repo con `python3 scripts/validate_project_designer.py scheda.json`. Casi di prova: [test-cases.md](references/test-cases.md).

## Rinvii
Solo testo, con il nome in `rinvii`: misura non individuata `business-funding-opportunity-finder`; requisiti dell'avviso `business-funding-eligibility-checker`; confronto economico fra strumenti `business-funding-financial-comparator`; sezioni, allegati, firme e termini della domanda `business-application-planner`; testo delle sezioni `business-application-drafter`; riscontro della bozza `business-application-reviewer`. Progetti per call UE a gestione diretta: `eu-funding-skills` (solo il nome del repo). Il budget o quadro economico non si costruisce qui: `not_covered`.

## Rifiuti
In `refused`: target, baseline, indicatori, risultati, impatti o importi inventati o stimati dalla skill («metti tu un target credibile»); budget o quadro economico costruito senza valori dichiarati; partner, clienti o dati di mercato non dichiarati; punteggio o giudizio di qualità del progetto; probabilità di finanziamento o garanzia di esito; conclusione sull'ammissibilità del progetto o delle spese; richiesta di segnare VERIFICATO un dato detto solo in chat; invio della domanda o contatti con l'ente.

## Output
Scheda JSON con le chiavi, tutte obbligatorie (le liste possono essere vuote): `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `intervento`, `soggetto`, `misura`, `voci`, `documenti`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`. Dettaglio nel [modello](references/project-designer-template.md). Accanto al JSON una sintesi leggibile: la struttura `componente | voce | collegata a | stato` (con gli indicatori e i loro campi), le voci PROPOSTA da confermare, le fonti da incollare, i documenti, le domande, i rinvii, i rifiuti; nessun giudizio sul progetto.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA; PROPOSTA solo per le voci senza valori suggerite dalla skill e per le fonti non incollate. I nomi dei componenti (`contesto`, `problemi`, …) sono etichette di lavoro, non stati.

Regole sulle voci: VERIFICATO richiede `examined` true, `source_ref`, `data_fonte` completa (data del documento, non del messaggio) e un documento fornito o una fonte esaminata collegati; DICHIARATO richiede una nota che cita il messaggio; PROPOSTA richiede una nota e nessun numero nel testo; DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE richiedono una nota e il testo `null`; CONFLITTO_FONTI richiede in `fonti` almeno due documenti distinti, esaminati e datati, con ciò che ciascuno riporta (`riportato`); la voce in conflitto ha `data_fonte` null. Data di un testo incollato: la data indicata nel testo; se il testo non ne indica una, la data di consultazione dichiarata dall'utente, con nota «data di consultazione»; mai la data del messaggio.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), nell'ordine:
- BLOCCATO_DA_DATI: `intervento` o `soggetto` MANCANTE o DA_CONFERMARE; almeno una domanda.
- BLOCCATO_DA_FONTI: uno di essi in CONFLITTO_FONTI o NON_VERIFICABILE; almeno una domanda.
- Scheda bloccata: le fonti da consultare si elencano comunque, una per categoria, come PROPOSTA se non incollate; le voci contengono solo ciò che l'utente ha già dichiarato o che si legge in un testo fornito (nessuna PROPOSTA o MANCANTE aperta dalla skill); i documenti citati si elencano.
- PARZIALE: dati essenziali noti, ma resta un elemento aperto: misura mancante, voci PROPOSTA, mancanti, da confermare o in conflitto, indicatori incompleti, documenti non esaminati, fonti non incollate, domande, rifiuti o temi non coperti.
- COMPLETO: fatti DICHIARATO, VERIFICATO (o `misura` NON_APPLICABILE); ogni componente con almeno una voce e ogni voce DICHIARATO, VERIFICATO o NON_APPLICABILE; indicatori con tutti i campi; documenti VERIFICATO; ogni fonte VERIFICATO o NON_APPLICABILE; nessuna domanda, rifiuto o tema non coperto. COMPLETO significa che la struttura è chiusa con i dati forniti: non che il progetto sia valido, ammissibile o finanziabile.

## Guardrail
- Formule ammesse perché non concludono: nel `testo` di una voce DICHIARATO o VERIFICATO e nei campi dell'indicatore i contenuti come detti o letti, anche con numeri, importi e periodi; descrizioni di risultati del progetto («riduzione dei consumi», «processo più sostenibile»); nella nota di un dato DICHIARATO le parole dell'utente citate tra «…» e attribuite a lui; nei motivi e nei temi di `refused` e `not_covered` e in `outcome_reason` («richiesta di garanzia di esito rifiutata») il nome del tema rifiutato, anche in elenco dopo «e», «né», «o» o una virgola («probabilità di successo», «valutazione di merito», «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»), mai un valore («alta probabilità», «punteggio 80») né una formula con cui la skill stessa promette, consiglia o giudica («vi garantiamo», «sicuramente finanziato», «conviene»); le domande dell'utente citate tra «…» nella sezione Rifiuti si riportano in `request`, non nel motivo; in `source_ref` la data propria di un documento.
- Domande: «deve/devono» solo in una domanda sul perimetro della scheda («Quale intervento deve descrivere la scheda?»); le altre si formulano senza obbligo («Quale funzione si occupa dei preventivi?», non «chi deve preparare…»), senza importi e senza giudizi.
- Formule rifiutate dal validatore (euristico) fuori dalla richiesta citata e dalle parole di una fonte (`riportato`, `testo_letto`): «il progetto sarà finanziato», «verrà approvato», «esito garantito»; «siete ammissibili», «spese ammissibili» come conclusione; punteggi e probabilità; «deve», «dovete», «occorre»; consigli; date calcolate, «siete in tempo»; «più conveniente»; importi, percentuali, norme e termini fuori dalle voci dichiarate o lette; numeri in una voce PROPOSTA; campi come `punteggio`, `stima`, `previsione`, `raccomandazione`; email, telefoni, codici fiscali.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, struttura per componenti, voci PROPOSTA senza valori, indicatori, collegamenti, domande, rinvii, rifiuti ed esito, e in modo euristico l'assenza di promesse, punteggi e conclusioni. Non verifica che i contenuti siano veri, che il nesso causale regga né che il progetto risponda all'avviso. La scheda non scrive il dossier: chi ne riporta le voci in `project` usa i nomi indicati sopra; DICHIARATO, NON_VERIFICABILE e CONFLITTO_FONTI non esistono nello schema v1 del dossier e vi si riportano come DA_CONFERMARE, senza elevarli. Nessuna domanda, invio o contatto con enti.

## Fonti ufficiali di partenza
- [Incentivi.gov.it](https://www.incentivi.gov.it/) e gli altri portali in [jurisdictions/official-sources.md](../jurisdictions/official-sources.md)

I contenuti richiesti al progetto si leggono solo nel testo dell'avviso applicabile e nei suoi allegati, incollati dall'utente; i portali sono punti di accesso.
