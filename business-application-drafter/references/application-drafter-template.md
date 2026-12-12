# Modello di scheda di lavoro: bozze tracciate della domanda

La scheda è un file JSON validato con `python3 scripts/validate_application_drafter.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie; ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»): il rifiuto dei segnaposto vale per il valore intero del campo. Nessun dato personale. La scheda non inventa dati, non promette esiti e non invia nulla.

Punti del documento: articolo, comma, paragrafo o allegato del testo incollato si scrivono solo in `source_ref` o `riferimento_fonte`; nelle note niente numeri di articolo (nota «letti nel regolamento incollato», `source_ref` «regolamento incollato, approvato il…, articolo 1»).

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta (qui si può citare la domanda dell'utente così com'è) |
| `outcome`, `outcome_reason` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; motivo (almeno 15 caratteri) se non COMPLETO, altrimenti `null`; il motivo può nominare i temi rifiutati come in `refused` («richiesta di garanzia di esito rifiutata»), mai un valore né una formula con cui la scheda promette, consiglia o giudica |
| `misura`, `sezioni`, `soggetto` | Fatti essenziali (testo o `null`); vedi «che cosa basta» nella SKILL |
| `fatti` | Fatti su cui si costruisce la bozza, vedi sotto |
| `bozze` | Bozze per sezione, vedi sotto |
| `documenti`, `fonti_da_consultare`, `questions` | Elenchi, vedi sotto |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto di primo livello
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI.
- DICHIARATO: `examined` false, `data_fonte` null, nota che cita il messaggio e la data (la data della conversazione, cioè di oggi: i messaggi non portano una data propria; «dichiarato nel messaggio dell'utente del 2026-12-12»). Mai VERIFICATO da una dichiarazione in chat. Le parole dell'utente si citano tra «…», attribuite a lui. Dentro la citazione durate e importi come detti sono ammessi (nota: l'utente scrive «allo 0,8% per 72 mesi»); fuori dalle virgolette no.
- VERIFICATO: `examined` true, `source_ref`, `data_fonte` completa (data del documento, non del messaggio). Per il solo dato che identifica la misura (`misura`) (titolo o oggetto letto) `source_ref` può rimandare al titolo, all'intestazione o al frontespizio del testo; per condizioni e contenuti indica il punto.
- Documento esaminato senza data: `data_fonte` null, al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota.
- MANCANTE: `value` null. DA_CONFERMARE, NON_VERIFICABILE: `value` null e nota.
- CONFLITTO_FONTI: `value` null, nota, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte; `data_fonte` della voce null. `fonti` è `[]` negli altri stati.
- Riga, condizione o voce in CONFLITTO_FONTI (una volta per tutte): `examined` true, `source_ref` che nomina entrambi i punti («avviso, punto 3, e rettifica, punto 1»), `data_fonte` null, valore null, i due testi in `fonti` e fra le fonti o i documenti della scheda, ciascuno con la sua data. Una rettifica o una versione successiva che diverge resta CONFLITTO_FONTI anche se è più recente: la skill non decide quale testo prevale, e una domanda chiede quale fa fede.

## `fatti[]`
`id` (diverso da `misura`, `sezioni`, `soggetto`), `contenuto`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte. Stati come per i fatti di primo livello.
- `contenuto`: il dato come dichiarato o letto (anche numeri, importi, date), `null` se non noto.
- VERIFICATO: letto in un documento fornito (`documenti_ids`) o in una fonte esaminata (`fonti_ids`), con data.
- MANCANTE: dato che la sezione richiede e che l'utente non ha fornito (solo nella scheda operativa).

## `bozze[]`
`id`, `sezione`, `riferimento_fonte`, `versione`, `marcatura`, `frasi`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte (riferiti all'individuazione della sezione).
- `sezione`: titolo come letto nel formulario o indicato dall'utente. `riferimento_fonte`: punto del formulario o dell'avviso, solo se la sezione è letta in un testo esaminato.
- `versione`: testo, per esempio `"1"`. `marcatura`: esattamente `"BOZZA DA RIVEDERE: testo di lavoro, non approvato e non presentato"`.
- Stati: VERIFICATO (letta, con `riferimento_fonte`), DICHIARATO, DA_CONFERMARE.
- `frasi[]`: `id` (univoco nella bozza), `testo`, `fatti_ids` (almeno uno: id di `fatti`, oppure `misura` o `soggetto`). Ogni fatto collegato è DICHIARATO o VERIFICATO; ogni numero del testo compare nei fatti collegati; un impegno, un obbligo o una garanzia compaiono solo se un fatto collegato li dichiara.
- Scheda operativa: almeno una bozza con almeno una frase. Scheda bloccata: nessuna bozza.

## `documenti[]`
`id`, `categoria` (`scheda_di_progetto`, `studio_o_analisi`, `preventivo_o_contratto`, `dati_aziendali`, `attestazione_di_terzi`, `altro`), `descrizione` (del documento, non il contenuto), `fornito`, più i campi di stato e fonte. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE.
- Citato e non fornito: `fornito` false, `examined` false, di solito DICHIARATO, mai VERIFICATO; una domanda può chiederne il testo.
- Fornito: `examined` true; VERIFICATO con data completa, altrimenti DA_CONFERMARE o NON_VERIFICABILE con nota.

## `fonti_da_consultare[]`
Categorie: `avviso_o_bando`, `allegati_e_rettifiche`. Campi: `id`, `categoria`, `descrizione` (senza contenuti a memoria), `testo_incollato`, `riferimento_fonte`, più i campi di stato e fonte. Stati: PROPOSTA, VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE. Tutte le categorie si elencano, anche nella scheda bloccata.
- Testo non incollato (anche se scaricato o consultato): `testo_incollato` false, `examined` false, PROPOSTA (o NON_APPLICABILE con nota che cita il messaggio), `riferimento_fonte` null.
- Testo incollato: `testo_incollato` true, `examined` true, `source_ref`, `data_fonte`; VERIFICATO con `riferimento_fonte`; senza data DA_CONFERMARE con nota.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`. Al massimo 3; almeno min(3, essenziali aperti); prima le domande sugli essenziali aperti in ordine `misura`, `sezioni`, `soggetto`. Con `fatti` vuoto, `resolves` = `fatti` chiede i contenuti. `resolves`: nome di un fatto o id di una voce aperta; id di un documento citato e non fornito; id di una fonte PROPOSTA; id di un fatto DICHIARATO solo se la domanda ne chiede il documento (incollarne, allegarne, fornirne, condividerne, trasmetterne o inviarne il testo o la copia: «Può fornire la ricevuta?», «Quali fatture ed estratti conto documentano la spesa?»); mai su una voce chiusa da un documento letto. Mai un id inesistente né una voce chiusa.
- `rinvii[]`: `skill` (un'altra skill del repo, oppure `eu-funding-skills`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (può nominare il tema rifiutato, anche in elenco: «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»; mai un valore come «alta probabilità» o «punteggio 80», né una formula con cui la scheda promette, consiglia o giudica come «vi garantiamo» o «conviene»).

## Esito
BLOCCATO_DA_DATI con un essenziale MANCANTE o DA_CONFERMARE o senza alcun fatto noto; BLOCCATO_DA_FONTI con un essenziale in CONFLITTO_FONTI o NON_VERIFICABILE; in entrambi almeno una domanda e nessuna bozza. Altrimenti PARZIALE se resta un elemento aperto, COMPLETO se nessuno. COMPLETO non toglie la marcatura e non dice nulla sull'esito.

## Cosa la scheda non contiene
Nessun dato, cifra, data, cliente, partner, risultato, impatto o impegno inventato, nessuna promessa o garanzia di esito, nessun punteggio o giudizio di qualità, nessuna conclusione sull'ammissibilità, nessun dato personale, nessun invio. Il validatore rifiuta campi come `punteggio`, `invio`, `raccomandazione` e, in modo euristico, le formule.

Esempio completo con valori inventati: [`example-application-drafter.json`](example-application-drafter.json).
