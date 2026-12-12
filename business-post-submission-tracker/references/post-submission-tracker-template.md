# Modello di scheda di lavoro: registro degli eventi dopo l'invio

La scheda è un file JSON validato con `python3 scripts/validate_post_submission_tracker.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie; ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»): il rifiuto dei segnaposto vale per il valore intero del campo. Nessun dato personale: funzionari e referenti si indicano per ruolo. La scheda non calcola termini, non prevede esiti né tempi e non redige risposte all'ente.

Punti del documento: articolo, comma, paragrafo o allegato del testo incollato si scrivono solo in `source_ref` o `riferimento_fonte`; nelle note niente numeri di articolo (nota «letti nel regolamento incollato», `source_ref` «regolamento incollato, approvato il…, articolo 1»).

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta (qui si può citare la domanda dell'utente così com'è) |
| `outcome`, `outcome_reason` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; motivo (almeno 15 caratteri) se non COMPLETO, altrimenti `null`; il motivo può nominare i temi rifiutati come in `refused` («richiesta di garanzia di esito rifiutata»), mai un valore né una formula con cui la scheda promette, consiglia o giudica |
| `misura`, `soggetto` | Fatti essenziali (testo o `null`); vedi «che cosa basta» nella SKILL |
| `eventi`, `termini` | Registro, vedi sotto |
| `documenti`, `fonti_da_consultare`, `questions` | Elenchi, vedi sotto |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI.
- DICHIARATO: `examined` false, `data_fonte` null, nota che cita il messaggio e la data (la data della conversazione, cioè di oggi: i messaggi non portano una data propria; «dichiarato nel messaggio dell'utente del 2026-12-12»). Mai VERIFICATO da una dichiarazione in chat. Le parole dell'utente si citano tra «…», attribuite a lui. Dentro la citazione durate e importi come detti sono ammessi (nota: l'utente scrive «allo 0,8% per 72 mesi»); fuori dalle virgolette no. Un fatto riferito come detto da un terzo è DICHIARATO con nota sulla provenienza.
- VERIFICATO: `examined` true, `source_ref`, `data_fonte` completa (data del documento, non del messaggio). Per il solo dato che identifica la misura (`misura`) (titolo o oggetto letto) `source_ref` può rimandare al titolo, all'intestazione o al frontespizio del testo; per condizioni e contenuti indica il punto.
- Documento esaminato senza data: `data_fonte` null, al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota.
- MANCANTE: `value` null. DA_CONFERMARE, NON_VERIFICABILE: `value` null e nota.
- CONFLITTO_FONTI: `value` null, nota, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte; `data_fonte` della voce null. `fonti` è `[]` negli altri stati.
- Riga, condizione o voce in CONFLITTO_FONTI (una volta per tutte): `examined` true, `source_ref` che nomina entrambi i punti («avviso, punto 3, e rettifica, punto 1»), `data_fonte` null, valore null, i due testi in `fonti` e fra le fonti o i documenti della scheda, ciascuno con la sua data. Una rettifica o una versione successiva che diverge resta CONFLITTO_FONTI anche se è più recente: la skill non decide quale testo prevale, e una domanda chiede quale fa fede.

## `eventi[]`
`id`, `tipo_evento`, `descrizione`, `data`, `testo_letto`, `riferimento_fonte`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte. In ordine di data (come scritta o dichiarata).
- `tipo_evento` (etichette di lavoro): `presentazione`, `ricevuta_o_protocollo`, `richiesta_integrazioni`, `risposta_dell_impresa`, `comunicazione_ente`, `graduatoria`, `provvedimento`, `altro`.
- `descrizione`: sintesi neutra. `data`: come si legge nel documento o come la dichiara l'utente, `null` se non nota (evento aperto); in un evento letto i suoi numeri compaiono in `testo_letto` o in `source_ref`. `testo_letto` e `riferimento_fonte`: solo se letto in un testo esaminato, altrimenti `null`.
- Stati: VERIFICATO (letto in un documento fornito o in una fonte incollata, con data, testo e punto), DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI (data `null`). Mai MANCANTE: la skill non apre eventi attesi.

## `termini[]`
`id`, `evento_id`, `descrizione`, `value`, `testo_letto`, `riferimento_fonte`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte.
- `evento_id`: l'evento del registro da cui nasce il termine. `value`: come scritto («entro 10 giorni dal ricevimento della presente»), mai convertito in una data; in un termine letto i suoi numeri compaiono in `testo_letto`.
- Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI.

## `documenti[]`
`id`, `categoria` (`ricevuta_o_protocollo`, `comunicazione_ente`, `graduatoria_o_provvedimento`, `risposta_dell_impresa`, `altro`), `descrizione` (del documento, non il contenuto), `fornito`, più i campi di stato e fonte. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE.
- Citato e non fornito: `fornito` false, `examined` false, di solito DICHIARATO, mai VERIFICATO; una domanda può chiederne il testo.
- Fornito: `examined` true; VERIFICATO con data completa (anche la data di invio), altrimenti DA_CONFERMARE o NON_VERIFICABILE con nota.

## `fonti_da_consultare[]`
Categorie: `avviso_o_bando`, `pagina_ufficiale_misura`. Campi: `id`, `categoria`, `descrizione` (senza contenuti a memoria), `testo_incollato`, `riferimento_fonte`, più i campi di stato e fonte. Stati: PROPOSTA, VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE. Tutte le categorie si elencano, anche nella scheda bloccata.
- Testo non incollato (anche se consultato o scaricato): `testo_incollato` false, `examined` false, PROPOSTA (o NON_APPLICABILE con nota che cita il messaggio), `riferimento_fonte` null.
- Testo incollato: `testo_incollato` true, `examined` true, `source_ref`, `data_fonte`; VERIFICATO con `riferimento_fonte`; senza data DA_CONFERMARE con nota.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`. Al massimo 3; almeno min(3, essenziali aperti); prima le domande sugli essenziali aperti in ordine `misura`, `soggetto`. `resolves`: nome di un fatto o id di un evento, termine, documento o fonte aperti; id di un documento citato e non fornito; id di una fonte PROPOSTA; `<id evento>.data` per un evento senza data; id di un evento DICHIARATO solo se la domanda ne chiede il documento (incollarne, allegarne, fornirne, condividerne, trasmetterne o inviarne il testo o la copia: «Può fornire la ricevuta?», «Quali fatture ed estratti conto documentano la spesa?»); mai su una voce chiusa da un documento letto; `eventi` se il registro è vuoto. Mai un id inesistente né una voce chiusa.
- `rinvii[]`: `skill` (un'altra skill del repo, oppure `eu-funding-skills`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (può nominare il tema rifiutato, anche in elenco: «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»; mai un valore come «alta probabilità» o «punteggio 80», né una formula con cui la scheda promette, consiglia o giudica come «vi garantiamo» o «conviene»).

## Esito
BLOCCATO_DA_DATI con un essenziale MANCANTE o DA_CONFERMARE; BLOCCATO_DA_FONTI con un essenziale in CONFLITTO_FONTI o NON_VERIFICABILE; in entrambi almeno una domanda. Altrimenti PARZIALE se resta un elemento aperto (anche nessun evento o un evento senza data), COMPLETO se nessuno. COMPLETO non dice che la domanda sia accolta o finanziata.

## Cosa la scheda non contiene
Nessun termine calcolato o convertito in data, nessun conteggio di giorni, nessuna previsione di tempi o di esito, nessun silenzio-assenso presunto, nessuna risposta all'ente redatta o data per inviata, nessuna conclusione sul finanziamento, nessun punteggio, probabilità o garanzia, nessun dato personale. Il validatore rifiuta campi come `bozza_risposta`, `testo_risposta`, `data_prevista`, `esito_previsto`, `tempi_attesi`, `invio` e, in modo euristico, le formule.

Esempio completo con valori inventati: [`example-post-submission-tracker.json`](example-post-submission-tracker.json).
