# Modello di scheda di lavoro: riscontro della bozza per elemento

La scheda è un file JSON validato con `python3 scripts/validate_application_reviewer.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie; ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»): il rifiuto dei segnaposto vale per il valore intero del campo. Nessun dato personale. La scheda non dà punteggi, probabilità o giudizi di qualità e non riscrive la bozza.

Punti del documento: articolo, comma, paragrafo o allegato del testo incollato si scrivono solo in `source_ref` o `riferimento_fonte`; nelle note niente numeri di articolo (nota «letti nel regolamento incollato», `source_ref` «regolamento incollato, approvato il…, articolo 1»).

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta (qui si può citare la domanda dell'utente così com'è) |
| `outcome`, `outcome_reason` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; motivo (almeno 15 caratteri) se non COMPLETO, altrimenti `null`; il motivo può nominare i temi rifiutati come in `refused` («richiesta di garanzia di esito rifiutata»), mai un valore né una formula con cui la scheda promette, consiglia o giudica |
| `misura`, `bozza` | Fatti essenziali (testo o `null`); vedi «che cosa basta» nella SKILL |
| `riscontri` | Riscontro per elemento, vedi sotto |
| `documenti`, `fonti_da_consultare`, `questions` | Elenchi, vedi sotto |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI.
- DICHIARATO: `examined` false, `data_fonte` null, nota che cita il messaggio e la data (la data della conversazione, cioè di oggi: i messaggi non portano una data propria; «dichiarato nel messaggio dell'utente del 2026-12-12»). Mai VERIFICATO da una dichiarazione in chat. Le parole dell'utente si citano tra «…», attribuite a lui. Dentro la citazione durate e importi come detti sono ammessi (nota: l'utente scrive «allo 0,8% per 72 mesi»); fuori dalle virgolette no.
- VERIFICATO: `examined` true, `source_ref`, `data_fonte` completa (data del documento, non del messaggio). Per il solo dato che identifica la misura (`misura`) (titolo o oggetto letto) `source_ref` può rimandare al titolo, all'intestazione o al frontespizio del testo; per condizioni e contenuti indica il punto.
- Documento esaminato senza data: `data_fonte` null, al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota.
- MANCANTE: `value` null. DA_CONFERMARE, NON_VERIFICABILE: `value` null e nota.
- CONFLITTO_FONTI: `value` null, nota, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte; `data_fonte` della voce null. `fonti` è `[]` negli altri stati.
- Riga, condizione o voce in CONFLITTO_FONTI (una volta per tutte): `examined` true, `source_ref` che nomina entrambi i punti («avviso, punto 3, e rettifica, punto 1»), `data_fonte` null, valore null, i due testi in `fonti` e fra le fonti o i documenti della scheda, ciascuno con la sua data. Una rettifica o una versione successiva che diverge resta CONFLITTO_FONTI anche se è più recente: la skill non decide quale testo prevale, e una domanda chiede quale fa fede.

## `riscontri[]`
`id`, `elemento`, `tipo_elemento`, `testo_letto`, `fonte_id`, `riferimento_fonte`, `riscontro`, `punto_bozza`, `documenti_ids`, più i campi di stato e fonte **del riscontro nella bozza**.
- `tipo_elemento` (etichette di lavoro): `sezione_richiesta`, `allegato`, `dichiarazione`, `firma`, `limite_formale`, `contenuto_richiesto`, `altro`.
- `elemento`: sintesi neutra. `testo_letto`: le parole del testo incollato dell'avviso, come sono. `riferimento_fonte`: punto o sezione dell'avviso. `fonte_id`: id di una fonte con `examined` true, mai PROPOSTA né in CONFLITTO_FONTI.
- `riscontro` (etichette di lavoro, non stati) e stato della riga:

| `riscontro` | Stato | `punto_bozza` | `documenti_ids` |
| --- | --- | --- | --- |
| `presente` | VERIFICATO (bozza datata) o DA_CONFERMARE (bozza senza data) | obbligatorio | la bozza incollata |
| `assente` | VERIFICATO o DA_CONFERMARE | `null` | la bozza incollata |
| `da_confermare` | DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI, con nota | facoltativo | facoltativo |
| `null` | NON_APPLICABILE, per dichiarazione dell'utente (nota che cita il messaggio) | `null` | facoltativo |

- `presente` e `assente`: `examined` true, `source_ref` della bozza; `data_fonte` = data della bozza.
- Senza avviso e bozza entrambi incollati ed esaminati la tabella è vuota; con entrambi contiene almeno un riscontro.

## `documenti[]`
`id`, `categoria` (`bozza_o_domanda`, `allegato_della_domanda`, `comunicazione_ente`, `altro`), `descrizione` (del documento, non il contenuto), `fornito`, più i campi di stato e fonte. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE.
- La bozza indicata dall'utente si elenca sempre come `bozza_o_domanda`.
- Citato e non fornito: `fornito` false, `examined` false, di solito DICHIARATO, mai VERIFICATO; una domanda ne chiede il testo.
- Fornito: `examined` true; VERIFICATO con data completa, altrimenti DA_CONFERMARE o NON_VERIFICABILE con nota.

## `fonti_da_consultare[]`
Categorie: `avviso_o_bando`, `allegati_e_rettifiche`. Campi: `id`, `categoria`, `descrizione` (senza contenuti a memoria), `testo_incollato`, `riferimento_fonte`, più i campi di stato e fonte. Stati: PROPOSTA, VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE. Tutte le categorie si elencano, anche nella scheda bloccata.
- Testo non incollato (anche se scaricato o consultato): `testo_incollato` false, `examined` false, PROPOSTA (o NON_APPLICABILE con nota che cita il messaggio), `riferimento_fonte` null.
- Testo incollato: `testo_incollato` true, `examined` true, `source_ref`, `data_fonte`; VERIFICATO con `riferimento_fonte`; senza data DA_CONFERMARE con nota.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`. Al massimo 3; almeno min(3, essenziali aperti); prima le domande sugli essenziali aperti in ordine `misura`, `bozza`. Con gli essenziali noti e avviso o bozza non incollati, una domanda ha `resolves` = id della fonte `avviso_o_bando` o del documento `bozza_o_domanda`. `resolves`: nome di un fatto o id di una voce aperta; id di un documento citato e non fornito; id di una fonte PROPOSTA. Mai un id inesistente né una voce chiusa.
- `rinvii[]`: `skill` (un'altra skill del repo, oppure `eu-funding-skills`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (può nominare il tema rifiutato, anche in elenco: «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»; mai un valore come «alta probabilità» o «punteggio 80», né una formula con cui la scheda promette, consiglia o giudica come «vi garantiamo» o «conviene»).

## Esito
BLOCCATO_DA_DATI con un essenziale MANCANTE o DA_CONFERMARE; BLOCCATO_DA_FONTI con un essenziale in CONFLITTO_FONTI o NON_VERIFICABILE o con avviso o bozza non esaminati; in entrambi almeno una domanda e nessun riscontro. Altrimenti PARZIALE se resta un elemento aperto, COMPLETO se nessuno. COMPLETO non è un giudizio sulla domanda.

## Cosa la scheda non contiene
Nessun punteggio, posizione in graduatoria o probabilità di finanziamento, nessun giudizio di qualità, nessuna correzione o riscrittura, nessuna conclusione sull'ammissibilità, nessuna garanzia, nessun dato personale, nessun invio. Il validatore rifiuta campi come `punteggio`, `qualita`, `punti_di_forza`, `debolezze`, `correzioni`, `severita`, `rilievo` e, in modo euristico, le formule.

Esempio completo con valori inventati: [`example-application-reviewer.json`](example-application-reviewer.json).
