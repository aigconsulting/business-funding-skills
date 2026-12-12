# Modello di scheda di lavoro: registro di avanzamento e spese

La scheda è un file JSON validato con `python3 scripts/validate_execution_reporting.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie; ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»): il rifiuto dei segnaposto vale per il valore intero del campo. Nessun dato personale: fornitori per ragione sociale, persone per funzione. La scheda non decide che una spesa sia ammissibile, non prevede il saldo e non trasmette rendiconti.

Punti del documento: articolo, comma, paragrafo o allegato del testo incollato si scrivono solo in `source_ref` o `riferimento_fonte`; nelle note niente numeri di articolo (nota «letti nel regolamento incollato», `source_ref` «regolamento incollato, approvato il…, articolo 1»).

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta (qui si può citare la domanda dell'utente così com'è) |
| `outcome`, `outcome_reason` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; motivo (almeno 15 caratteri) se non COMPLETO, altrimenti `null`; il motivo può nominare i temi rifiutati come in `refused` («richiesta di garanzia di esito rifiutata»), mai un valore né una formula con cui la scheda promette, consiglia o giudica |
| `operazione`, `soggetto` | Fatti essenziali (testo o `null`); vedi «che cosa basta» nella SKILL |
| `regole`, `avanzamento`, `spese`, `aritmetica` | Registro, vedi sotto |
| `documenti`, `fonti_da_consultare`, `questions` | Elenchi, vedi sotto |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI.
- DICHIARATO: `examined` false, `data_fonte` null, nota che cita il messaggio e la data (la data della conversazione, cioè di oggi: i messaggi non portano una data propria; «dichiarato nel messaggio dell'utente del 2026-12-12»). Mai VERIFICATO da una dichiarazione in chat. Le parole dell'utente si citano tra «…», attribuite a lui. Dentro la citazione durate e importi come detti sono ammessi (nota: l'utente scrive «allo 0,8% per 72 mesi»); fuori dalle virgolette no. Un fatto riferito come detto da un terzo è DICHIARATO con nota sulla provenienza.
- VERIFICATO: `examined` true, `source_ref`, `data_fonte` completa (data del documento, non del messaggio). Per il solo dato che identifica l'operazione (`operazione`, oggetto letto nell'atto) (titolo o oggetto letto) `source_ref` può rimandare al titolo, all'intestazione o al frontespizio del testo; per condizioni e contenuti indica il punto.
- Documento esaminato senza data: `data_fonte` null, al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota.
- MANCANTE: `value` null. DA_CONFERMARE, NON_VERIFICABILE: `value` null e nota.
- CONFLITTO_FONTI: `value` null, nota, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte; `data_fonte` della voce null. `fonti` è `[]` negli altri stati.
- Riga, condizione o voce in CONFLITTO_FONTI (una volta per tutte): `examined` true, `source_ref` che nomina entrambi i punti («avviso, punto 3, e rettifica, punto 1»), `data_fonte` null, valore null, i due testi in `fonti` e fra le fonti o i documenti della scheda, ciascuno con la sua data. Una rettifica o una versione successiva che diverge resta CONFLITTO_FONTI anche se è più recente: la skill non decide quale testo prevale, e una domanda chiede quale fa fede.

## `regole[]`
`id`, `tema`, `descrizione`, `testo_letto`, `riferimento_fonte`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte.
- `tema` (etichette di lavoro): `spese`, `giustificativi`, `pagamenti`, `periodo`, `rendicontazione`, `variazioni`, `altro`.
- `descrizione`: sintesi neutra («categorie di spesa», non «spese ammissibili»). `testo_letto`: le parole del testo come sono. `riferimento_fonte`: punto.
- Stati: VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI; sempre letta in un testo incollato ed esaminato (`examined` true, salvo CONFLITTO_FONTI con le sue `fonti`). Mai DICHIARATO.
- Con l'avviso esaminato la scheda riporta almeno una regola.

## `avanzamento[]`
`id`, `attivita`, `valore`, `testo_letto`, `riferimento_fonte`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte.
- `valore`: avanzamento come dichiarato o letto («consegnato il 15 febbraio 2028»), `null` se non noto; in una voce letta i suoi numeri compaiono in `testo_letto`.
- Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI.

## `spese[]`
`id`, `descrizione`, `fase`, `importo`, `numero`, `unita`, `testo_letto`, `riferimento_fonte`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte.
- `fase` (etichette di lavoro): `preventivata`, `ordinata`, `fatturata`, `pagata`, `rendicontata_dall_impresa`, `riconosciuta_dall_ente` (solo VERIFICATO e letta in un documento `comunicazione_ente` fornito). Una spesa in fasi diverse sta su voci distinte.
- `importo`: come scritto o dichiarato; `numero`: il numero che compare nell'importo (o `null`); `unita`: `euro`, `altro`, `null` se l'importo è `null`. Spesa o pagamento dichiarati senza importo: MANCANTE (`importo`, `numero`, `unita` null), nota che cita le parole dell'utente: il dato essenziale della spesa è l'importo. In una voce letta i numeri dell'importo compaiono in `testo_letto`.
- Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI.

## `aritmetica[]`
`id`, `operazione` (`somma`, `differenza`, `prodotto`, `rapporto`), `operandi` (id di spese DICHIARATO o VERIFICATO con `numero`), `risultato` (ricalcolato dal validatore), `descrizione` neutra. Somma solo fra spese con la stessa `unita` e la stessa `fase`; differenza solo con la stessa unità; nessuna operazione in una scheda bloccata.

## `documenti[]`
`id`, `categoria` (`fattura_o_giustificativo`, `quietanza_o_pagamento`, `relazione_o_sal`, `comunicazione_ente`, `altro`), `descrizione` (del documento, non il contenuto), `fornito`, più i campi di stato e fonte. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE.
- Citato e non fornito: `fornito` false, `examined` false, di solito DICHIARATO, mai VERIFICATO; una domanda può chiederne il testo.
- Fornito: `examined` true; VERIFICATO con data completa, altrimenti DA_CONFERMARE o NON_VERIFICABILE con nota.

## `fonti_da_consultare[]`
Categorie: `avviso_o_bando`, `atto_o_contratto`, `allegati_e_rettifiche`. Campi: `id`, `categoria`, `descrizione` (senza contenuti a memoria), `testo_incollato`, `riferimento_fonte`, più i campi di stato e fonte. Stati: PROPOSTA, VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE. Tutte le categorie si elencano, anche nella scheda bloccata.
- Testo non incollato (anche se scaricato o consultato): `testo_incollato` false, `examined` false, PROPOSTA (o NON_APPLICABILE con nota che cita il messaggio), `riferimento_fonte` null.
- Testo incollato: `testo_incollato` true, `examined` true, `source_ref`, `data_fonte`; VERIFICATO con `riferimento_fonte`; senza data DA_CONFERMARE con nota.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`. Al massimo 3; almeno min(3, essenziali aperti); prima le domande sugli essenziali aperti in ordine `operazione`, `soggetto`. `resolves`: nome di un fatto o id di una voce aperta; id di un documento citato e non fornito; id di una fonte PROPOSTA; id di una voce DICHIARATO solo se la domanda ne chiede il documento (incollarne, allegarne, fornirne, condividerne, trasmetterne o inviarne il testo o la copia: «Può fornire la ricevuta?», «Quali fatture ed estratti conto documentano la spesa?»); mai su una voce chiusa da un documento letto; `spese` o `avanzamento` se vuoti. Mai un id inesistente né una voce chiusa.
- `rinvii[]`: `skill` (un'altra skill del repo, oppure `eu-funding-skills`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (può nominare il tema rifiutato, anche in elenco: «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»; mai un valore come «alta probabilità» o «punteggio 80», né una formula con cui la scheda promette, consiglia o giudica come «vi garantiamo» o «conviene»).

## Esito
BLOCCATO_DA_DATI con un essenziale MANCANTE o DA_CONFERMARE; BLOCCATO_DA_FONTI con un essenziale in CONFLITTO_FONTI o NON_VERIFICABILE; in entrambi almeno una domanda. Altrimenti PARZIALE se resta un elemento aperto (anche nessun testo incollato o registro vuoto), COMPLETO se nessuno. COMPLETO non dice che le spese siano ammissibili né che il saldo sia dovuto.

## Cosa la scheda non contiene
Nessuna spesa dichiarata ammissibile, rendicontabile o riconoscibile dalla skill, nessuna previsione del saldo o dei tempi di pagamento, nessun rischio stimato, nessuna percentuale o massimale non letto, nessuna certificazione, nessun rendiconto trasmesso, nessun punteggio, probabilità o garanzia, nessun dato personale. Il validatore rifiuta campi come `rendicontabile`, `saldo_previsto`, `spettante`, `rischio`, `ammissibile`, `residuo` e, in modo euristico, le formule.

Esempio completo con valori inventati: [`example-execution-reporting.json`](example-execution-reporting.json).
