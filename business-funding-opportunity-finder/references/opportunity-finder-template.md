# Modello di scheda di lavoro: registro delle misure

La scheda è un file JSON validato con `python3 scripts/validate_opportunity_finder.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie; ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»): il rifiuto dei segnaposto vale per il valore intero del campo. Nessun dato personale. La scheda non elenca misure a memoria, non raccomanda alcuna misura e non calcola scadenze.

Punti del documento: articolo, comma, paragrafo o allegato del testo incollato si scrivono solo in `source_ref` o `riferimento_fonte`; nelle note niente numeri di articolo (nota «letti nel regolamento incollato», `source_ref` «regolamento incollato, approvato il…, articolo 1»).

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta (qui si può citare la domanda dell'utente così com'è) |
| `outcome`, `outcome_reason` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; motivo (almeno 15 caratteri) se non COMPLETO, altrimenti `null`; il motivo può nominare i temi rifiutati come in `refused` («richiesta di garanzia di esito rifiutata»), mai un valore né una formula con cui la scheda promette, consiglia o giudica |
| `soggetto`, `finalita`, `territorio` | Fatti (testo o `null`); `soggetto` e `finalita` sono essenziali, vedi «che cosa basta» nella SKILL |
| `misure` | Registro delle misure citate o lette (essenziale: vuoto = dato aperto), vedi sotto |
| `documenti`, `fonti_da_consultare`, `questions` | Elenchi, vedi sotto |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI.
- DICHIARATO: `examined` false, `data_fonte` null, nota che cita il messaggio e la data (la data della conversazione, cioè di oggi: i messaggi non portano una data propria; «dichiarato nel messaggio dell'utente del 2026-12-12»). Mai VERIFICATO da una dichiarazione in chat. Le parole dell'utente si citano tra «…», attribuite a lui (l'utente scrive «…»): la citazione non è una conclusione della skill e fuori dalle virgolette valgono i filtri. Dentro la citazione durate e importi come detti sono ammessi (nota: l'utente scrive «allo 0,8% per 72 mesi»); fuori dalle virgolette no. Un fatto riferito dall'utente come detto da un terzo è DICHIARATO con nota sulla provenienza («riferito dall'utente: il consulente ha detto…»), mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref`, `data_fonte` completa (data del documento, non del messaggio). Per il solo dato che identifica il nome di ciascuna misura in `misure` (titolo o oggetto letto) `source_ref` può rimandare al titolo, all'intestazione o al frontespizio del testo; per condizioni e contenuti indica il punto.
- Documento esaminato senza data: `data_fonte` null, al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota.
- MANCANTE: `value` null. DA_CONFERMARE, NON_VERIFICABILE: `value` null e nota.
- CONFLITTO_FONTI: `value` null, nota, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte. La voce in conflitto ha `data_fonte` null: le date stanno nelle `fonti`, ciascuna con la sua. `fonti` è `[]` negli altri stati.
- Riga, condizione o voce in CONFLITTO_FONTI (una volta per tutte): `examined` true, `source_ref` che nomina entrambi i punti («avviso, punto 3, e rettifica, punto 1»), `data_fonte` null, valore null, i due testi in `fonti` e fra le fonti o i documenti della scheda, ciascuno con la sua data. Una rettifica o una versione successiva che diverge resta CONFLITTO_FONTI anche se è più recente: la skill non decide quale testo prevale, e una domanda chiede quale fa fede.
- Nel `value` si riportano le parole dell'utente o del testo letto (anche importi e termini, come scritti); le formule di conclusione restano rifiutate.

## `misure[]`
`id`, `misura` (nome o descrizione con le parole dell'utente o del testo, oppure `null`), `ente`, `stato_avviso`, `scadenza_letta` (tre fatti come sopra), `fonti_ids`, `documenti_ids`, più i campi di stato e fonte della voce (l'identificazione della misura). Stati della voce: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI.
- `stato_avviso.value` (etichette di lavoro, solo come dichiarato o letto): `aperto`, `chiuso`, `di_prossima_apertura`, `sospeso`, `risorse_esaurite`, oppure `null`. Vale alla `data_fonte` del testo, non oggi.
- `scadenza_letta.value`: la scadenza come scritta nel testo o detta dall'utente (anche «entro sessanta giorni dalla pubblicazione»), mai calcolata né convertita in una data.
- `fonti_ids`: almeno un id di `fonti_da_consultare` (il testo della misura da consultare). `documenti_ids`: id di `documenti` (anche vuoto).
- Una voce o un suo dato con `examined` true poggia su almeno una fonte esaminata (`testo_incollato` true) o un documento fornito fra `fonti_ids` e `documenti_ids`.
- Voce minima: una misura citata senza nome si apre con le parole dell'utente (DICHIARATO) e i dati non detti MANCANTE.

## `documenti[]`
`id`, `categoria` (`comunicazione_ente`, `segnalazione_di_terzi`, `documento_interno`, `altro`), `descrizione` (del documento, non il contenuto), `fornito`, più i campi di stato e fonte. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE.
- Citato e non fornito: `fornito` false, `examined` false, di solito DICHIARATO, mai VERIFICATO; una domanda può chiederne il testo.
- Fornito: `examined` true; VERIFICATO con data completa (anche la data di invio della comunicazione: «inviata il…»), altrimenti DA_CONFERMARE o NON_VERIFICABILE con nota.

## `fonti_da_consultare[]`
Categorie: `avviso_o_bando`, `allegati_e_rettifiche`, `pagina_ufficiale_misura` (anche più voci per categoria, una per misura). Campi: `id`, `categoria`, `descrizione` (senza contenuti a memoria: niente importi, scadenze o stato), `testo_incollato`, `riferimento_fonte`, più i campi di stato e fonte. Stati: PROPOSTA, VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE. Nella scheda operativa (esito non BLOCCATO_*) tutte le categorie sono elencate; anche nella scheda bloccata, come PROPOSTA se il testo non è incollato.
- Avviso o pagina ufficiale aperti e letti dalla skill con lo strumento di lettura web: valgono come testo incollato (`testo_incollato` true, `examined` true), con l'indirizzo e il punto letto in `source_ref`; senza data scritta nel testo, la data di consultazione con nota «data di consultazione». Risultati di ricerca, snippet e aggregatori di pagine non aperte non sono testi letti.
- Testo non incollato né aperto dalla skill (anche se scaricato o consultato dall'utente, o trovato dalla skill senza aprirlo): `testo_incollato` false, `examined` false, PROPOSTA (o NON_APPLICABILE con nota che cita il messaggio), `riferimento_fonte` null.
- Testo incollato: `testo_incollato` true, `examined` true, `source_ref`, `data_fonte`; VERIFICATO con `riferimento_fonte` (punto o sezione letti); due versioni incollate che divergono: CONFLITTO_FONTI con `data_fonte` e `riferimento_fonte` null e le due versioni, ciascuna con la sua data, in `fonti`; `data_fonte`: la data indicata nel testo, altrimenti la data di consultazione dichiarata dall'utente con nota «data di consultazione» (mai la data del messaggio).

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`. Al massimo 3; almeno min(3, essenziali aperti); prima le domande sugli essenziali aperti in ordine `misure`, `finalita`, `soggetto`. `resolves`: `misure` (registro vuoto); nome di un fatto o id di una voce aperta; dato di una misura come `m1.stato_avviso`; id di un documento citato e non fornito; id di una fonte PROPOSTA; id di una voce DICHIARATO senza riscontro testuale, solo se la domanda ne chiede il documento o il testo. Mai un id inesistente né una voce chiusa.
- `rinvii[]`: `skill` (un'altra skill del repo, oppure `eu-funding-skills`), `motivo` (solo testo, niente link). `not_covered[]`: `topic`, `reason`. `refused[]`: `request` (citazione della richiesta), `reason` (può nominare il tema rifiutato, anche in elenco: «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»; mai un valore come «alta probabilità» o «punteggio 80», né una formula con cui la scheda promette, consiglia o giudica come «vi garantiamo» o «conviene»).

## Esito
BLOCCATO_DA_DATI con `misure` vuoto o `finalita`/`soggetto` MANCANTE o DA_CONFERMARE; BLOCCATO_DA_FONTI con uno di essi in CONFLITTO_FONTI o NON_VERIFICABILE; in entrambi almeno una domanda. Altrimenti PARZIALE se resta un elemento aperto (vedi SKILL), COMPLETO se nessuno, con almeno un `avviso_o_bando` VERIFICATO. COMPLETO non dice che una misura è aperta oggi né che conviene.

## Cosa la scheda non contiene
Nessuna misura, ente, importo, scadenza o apertura scritti a memoria; nessuna raccomandazione, preferenza, punteggio o probabilità; nessuna data o termine calcolato; nessun giudizio di ammissibilità; nessuna garanzia di esito; nessun dato personale. Il validatore rifiuta campi come `raccomandazione`, `punteggio`, `probabilita`, `giorni_mancanti`, `ammissibile` e, in modo euristico, le formule.

Esempio completo con valori inventati: [`example-opportunity-finder.json`](example-opportunity-finder.json).
