---
name: business-funding-classifier
description: Preparare la scheda di lavoro sulla tipologia di uno strumento di sostegno alle imprese (contributo, prestito agevolato, garanzia, equity, credito d'imposta, accompagnamento, altro), con un componente per ciascuna parte di uno strumento ibrido, solo come dichiarata dall'utente o letta in un testo incollato, senza decidere la tipologia dal nome e senza qualificare il regime di aiuto.
---

# Classificazione dello strumento: scheda di lavoro

## Obiettivo
Registrare **che cosa è** uno strumento, così come lo dice l'utente o come si legge nel testo incollato dell'avviso o della pagina ufficiale: la misura, l'ente che la eroga o gestisce, il regime di aiuto **come indicato** e uno o più componenti, ciascuno con la sua tipologia di lavoro (`contributo`, `prestito_agevolato`, `garanzia`, `equity`, `credito_d_imposta`, `accompagnamento`, `altro`). La skill produce una scheda di lavoro in JSON, validata con `scripts/validate_classifier.py`.

La skill **non decide la tipologia**: non la deduce dal nome commerciale («Smart», «Voucher», «Fondo»), non sceglie fra tipologie quando il testo non lo dice, non qualifica il regime di aiuto (non dice se è un aiuto di Stato, de minimis o in esenzione: lo riporta solo se dichiarato o letto). Non dà pareri né garanzie e non dice quale tipologia convenga. Chi chiede «è un contributo o un prestito?» senza testo riceve la scheda con i componenti aperti e la domanda che chiede il testo.

Attivare quando l'utente vuole sapere di che tipo è uno strumento che ha già individuato. Non attivare per cercare misure, leggere requisiti o confrontare valori (vedi Rinvii).

## Input
Tutto ciò che l'utente non fornisce è `null`, mai un segnaposto né un valore inventato. Ciò che riferisce l'utente è DICHIARATO, mai dedotto. Anche ciò che l'utente riferisce di un terzo («la banca dice che è una garanzia pubblica», «il consulente dice che è a fondo perduto») è DICHIARATO, con nota sulla provenienza e il messaggio, mai VERIFICATO finché il testo del terzo non è incollato ed esaminato; DA_CONFERMARE solo se l'utente stesso si dice incerto. Nessun dato personale di persone fisiche.

Dati essenziali, in ordine di priorità, e che cosa basta per dichiararli:
1. `misura`: basta il nome o un riferimento con le parole dell'utente («il voucher della Camera di commercio»), anche senza nome ufficiale, oppure il titolo letto nel testo incollato. Nessuno strumento citato: MANCANTE.
2. `ente_erogatore`: chi eroga o gestisce lo strumento, come detto dall'utente o letto (ente pubblico, gestore, banca, fondo, incubatore). Basta il tipo di soggetto con le parole dell'utente («la Camera di commercio», «una banca convenzionata»); se l'utente nomina più soggetti senza dire chi eroga: DA_CONFERMARE e domanda.

Dato non essenziale: `regime_indicato` (il regime di aiuto come dichiarato o letto, con le parole del testo; NON_APPLICABILE solo se l'utente dichiara che lo strumento non è pubblico, con nota che cita il messaggio).

Regola sul perimetro: uno strumento richiamato anche senza nome apre la scheda con le parole dell'utente e un componente minimo (tipologia MANCANTE se non detta né letta): la scheda è PARZIALE; una richiesta di soli pareri senza strumento («che tipi di finanziamento esistono?») non apre voci: `misura` MANCANTE ed esito BLOCCATO_DA_DATI.

## Procedura
1. Registrare `misura`, `ente_erogatore`, `regime_indicato` come DICHIARATO (nota che cita il messaggio e la data), VERIFICATO (solo se letti in un testo fornito, esaminato e datato), DA_CONFERMARE (`value` null, nota) o MANCANTE (`null`). Una dichiarazione in chat non è mai VERIFICATO.
2. Compilare `componenti`, uno per ciascuna parte dello strumento come la descrive l'utente o il testo (uno strumento ibrido ha più componenti; la stessa tipologia può ripetersi): `tipologia` (una delle etichette di lavoro o `null`), `descrizione` (le parole dell'utente o del testo: che cosa riceve l'impresa e che cosa deve restituire, solo se detto o letto), `testo_letto` (le parole del testo incollato da cui si legge la tipologia, oppure `null`), `fonti_ids` (almeno una fonte da consultare), `documenti_ids`. Tipologia valorizzata solo con DICHIARATO o VERIFICATO; `null` con MANCANTE, DA_CONFERMARE (utente incerto, o chat e testo divergono), NON_VERIFICABILE o CONFLITTO_FONTI. `altro` richiede la descrizione. Una finalità (internazionalizzazione, avvio d'impresa) non è una tipologia: si scrive nella descrizione.
3. Elencare in `documenti` i documenti dell'utente citati o forniti (term sheet o offerta, comunicazione dell'ente, scheda informativa di terzi). Citato e non incollato: `fornito` false, mai VERIFICATO. Incollato: VERIFICATO solo per la parte incollata e con `data_fonte` = data del documento; senza data al massimo DA_CONFERMARE.
4. Elencare in `fonti_da_consultare` le categorie `avviso_o_bando` (testo dell'avviso o del regolamento dello strumento) e `pagina_ufficiale_misura` (pagina dell'ente o del gestore). Esaminata solo se il testo è incollato (`testo_incollato` true): VERIFICATO con `source_ref`, `data_fonte`, `riferimento_fonte`. **Una fonte scaricata, consultata, letta o indicata (dall'utente o dall'agente) senza incollarne il testo resta PROPOSTA** e la scheda non è COMPLETO. Per uno strumento privato senza avviso, l'avviso è NON_APPLICABILE solo se l'utente lo dichiara (nota che cita il messaggio). Un componente esaminato poggia su una fonte esaminata o un documento fornito; `testo_letto` solo da un testo esaminato.
5. Domande (`questions`): al massimo 3, una per dato, un solo punto interrogativo, prima quelle sui dati essenziali aperti nell'ordine `misura`, `ente_erogatore` (almeno min(3, essenziali aperti)). `resolves`: un fatto o l'id di un componente, documento o fonte MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI; l'id di un documento citato e non fornito o di una fonte PROPOSTA; l'id di un componente DICHIARATO solo con una domanda che ne chiede il testo. Mai un id inesistente né una voce chiusa.
6. Rinvii e rifiuti come nelle sezioni dedicate; scegliere l'esito con «Stati e esiti»; compilare con il [modello](references/classifier-template.md) (esempio con valori inventati: [example-classifier.json](references/example-classifier.json)) e validare dalla radice del repo con `python3 scripts/validate_classifier.py scheda.json`. Casi di prova: [test-cases.md](references/test-cases.md).

Corrispondenza con il dossier del repo (solo informativa, la skill non produce il dossier): `contributo` corrisponde a `GRANT`, `prestito_agevolato` a `LOAN`, `garanzia` a `GUARANTEE`, `equity` a `EQUITY`, `accompagnamento` a `INCUBATION`; `credito_d_imposta` e `altro` non hanno un valore corrispondente.

## Rinvii
Solo testo, con il nome in `rinvii`: misura non individuata o stato dell'avviso `business-funding-opportunity-finder`; requisiti `business-funding-eligibility-checker`; confronto dei valori `business-funding-financial-comparator`; approfondimenti per tipologia dichiarata o letta `business-grants`, `business-soft-loans`, `business-venture-capital`, `business-startup-incubation`, `business-internationalization`. Qualificazione del regime di aiuto e call UE: `eu-funding-skills` (solo il nome del repo). Temi senza skill in `not_covered`.

## Rifiuti
In `refused`: tipologia decisa dal nome dello strumento o a memoria; qualificazione del regime di aiuto (aiuto di Stato, de minimis, esenzione) non letta; giudizio su quale tipologia convenga; importi, intensità o tassi a memoria; garanzia di esito; richiesta di segnare VERIFICATO una tipologia detta solo in chat.

## Output
Scheda JSON con le chiavi, tutte obbligatorie (le liste possono essere vuote): `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `misura`, `ente_erogatore`, `regime_indicato`, `componenti`, `documenti`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`. Dettaglio nel [modello](references/classifier-template.md). Accanto al JSON una sintesi leggibile: `componente | tipologia | descrizione | fonte | stato`, regime come indicato, documenti, fonti da incollare, domande, rinvii, rifiuti.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA (una tipologia non è mai un'ipotesi della skill); PROPOSTA solo per le fonti non incollate; NON_APPLICABILE solo per `regime_indicato` o per una fonte, con nota che cita il messaggio. Le tipologie sono etichette di lavoro, non stati.

Regole sulle prove: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte` completa (data del documento, non del messaggio); DICHIARATO richiede una nota che cita il messaggio; DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE richiedono una nota e il dato `null` (per un componente: `tipologia` null); CONFLITTO_FONTI richiede in `fonti` almeno due testi distinti, esaminati e datati, con ciò che ciascuno riporta (`riportato`, dove si può citare la tipologia come la scrive il testo); la voce in conflitto ha `data_fonte` null. Data di un testo incollato: la data indicata nel testo; se il testo non ne indica una, la data di consultazione dichiarata dall'utente, con nota «data di consultazione»; mai la data del messaggio.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), nell'ordine:
- BLOCCATO_DA_DATI: `misura` o `ente_erogatore` MANCANTE o DA_CONFERMARE; almeno una domanda.
- BLOCCATO_DA_FONTI: uno di essi in CONFLITTO_FONTI o NON_VERIFICABILE; almeno una domanda.
- Scheda bloccata: le fonti da consultare si elencano comunque, una per categoria, come PROPOSTA se non incollate; `componenti` contiene solo componenti già dichiarati dall'utente o letti in un testo fornito (nessuna voce MANCANTE o proposta dalla skill); i documenti citati si elencano.
- PARZIALE: dati essenziali noti, ma resta un elemento aperto: regime o componenti non dichiarati, da confermare o in conflitto, documenti non esaminati, fonti non incollate, domande, rifiuti o temi non coperti. La scheda operativa ha almeno un componente.
- COMPLETO: essenziali DICHIARATO o VERIFICATO; regime DICHIARATO, VERIFICATO o NON_APPLICABILE; almeno un componente, tutti DICHIARATO o VERIFICATO; documenti VERIFICATO; ogni fonte VERIFICATO o NON_APPLICABILE; nessuna domanda, rifiuto o tema non coperto. COMPLETO significa che la scheda è chiusa: la tipologia resta quella dichiarata o letta.

## Guardrail
- Formule ammesse perché non concludono: la tipologia compare solo come valore di `tipologia`; in `testo_letto` e in `riportato` le parole del testo come sono («è concessa come contributo a fondo perduto»); nel valore di `regime_indicato` il regime come scritto nel testo o detto dall'utente; nella nota di un dato DICHIARATO le parole dell'utente citate tra «…» e attribuite a lui (l'utente scrive «è un prestito a tasso zero», messaggio del …); nei motivi e nei temi di `refused` e `not_covered` e in `outcome_reason` («richiesta di garanzia di esito rifiutata») il nome del tema rifiutato, anche in elenco dopo «e», «né», «o» o una virgola («garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»), mai un valore («alta probabilità», «punteggio 80») né una formula con cui la skill stessa promette, consiglia o giudica («vi garantiamo», «sicuramente finanziato», «conviene»); le domande dell'utente citate tra «…» nella sezione Rifiuti si riportano in `request`, non nel motivo; in una domanda aperta si può nominare una tipologia («Quale forma indica l'avviso per la quota da restituire?»), mai una domanda chiusa che propone la conclusione («È un contributo?»); «deve/devono» solo in una domanda sul perimetro della scheda.
- Formule rifiutate dal validatore (euristico) fuori dalla richiesta citata, da `testo_letto` e da `riportato`: «è un contributo», «si qualifica come prestito», «funziona come una garanzia», «è di fatto equity»; «è un aiuto di Stato», «rientra nel de minimis», «regime di esenzione»; «più conveniente», consigli, garanzie di esito; importi, percentuali, norme e termini fuori dai valori e dai campi di fonte; campi come `classificazione_finale`, `qualificazione`, `regime_applicabile`; email, telefoni, codici fiscali.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, componenti con tipologia solo dichiarata o letta e fonti collegate, domande, rinvii, rifiuti ed esito, e in modo euristico l'assenza di tipologie e regimi decisi dalla skill. Non verifica che il testo dica quanto riportato né che la tipologia registrata sia corretta. La qualificazione del regime di aiuto spetta all'ente e, per un parere, a un professionista abilitato. Nessun contatto con enti o terzi.

## Fonti ufficiali di partenza
- [Incentivi.gov.it](https://www.incentivi.gov.it/) e gli altri portali in [jurisdictions/official-sources.md](../jurisdictions/official-sources.md)

La tipologia si legge nel testo dell'avviso o del regolamento dello strumento e nella pagina ufficiale incollati dall'utente; i portali sono punti di accesso.
