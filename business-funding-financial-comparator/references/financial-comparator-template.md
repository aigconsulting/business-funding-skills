# Modello di scheda di lavoro: confronto economico

La scheda è un file JSON validato con `python3 scripts/validate_financial_comparator.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie; ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»): il rifiuto dei segnaposto vale per il valore intero del campo. Nessun dato personale. La scheda non valuta la convenienza, non raccomanda e non inventa tassi, intensità o importi.

Punti del documento: articolo, comma, paragrafo o allegato del testo incollato si scrivono solo in `source_ref` o `riferimento_fonte`; nelle note niente numeri di articolo (nota «letti nel regolamento incollato», `source_ref` «regolamento incollato, approvato il…, articolo 1»).

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta (qui si può citare la domanda dell'utente così com'è) |
| `outcome`, `outcome_reason` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; motivo (almeno 15 caratteri) se non COMPLETO, altrimenti `null`; il motivo può nominare i temi rifiutati come in `refused` («richiesta di garanzia di esito rifiutata»), mai un valore né una formula con cui la scheda promette, consiglia o giudica |
| `soggetto`, `fabbisogno` | Fatti essenziali (testo o `null`); vedi «che cosa basta» nella SKILL |
| `strumenti` | Registro degli strumenti (essenziale: vuoto = dato aperto), vedi sotto |
| `aritmetica` | Operazioni sui valori dichiarati o letti (anche vuoto) |
| `documenti`, `fonti_da_consultare`, `questions` | Elenchi, vedi sotto |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI.
- DICHIARATO: `examined` false, `data_fonte` null, nota che cita il messaggio e la data (la data della conversazione, cioè di oggi: i messaggi non portano una data propria; «dichiarato nel messaggio dell'utente del 2026-12-12»). Le parole dell'utente si citano tra «…», attribuite a lui. Dentro la citazione durate e importi come detti sono ammessi (nota: l'utente scrive «allo 0,8% per 72 mesi»); fuori dalle virgolette no. Mai VERIFICATO da una dichiarazione in chat; un dato riferito come detto da un terzo è DICHIARATO con nota sulla provenienza.
- VERIFICATO: `examined` true, `source_ref`, `data_fonte` completa (data del documento, non del messaggio). Per il solo dato che identifica il nome di ciascuno strumento in `strumenti` (titolo o oggetto letto) `source_ref` può rimandare al titolo, all'intestazione o al frontespizio del testo; per condizioni e contenuti indica il punto.
- Documento esaminato senza data: `data_fonte` null, al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota.
- MANCANTE: `value` null. DA_CONFERMARE, NON_VERIFICABILE: `value` null e nota.
- CONFLITTO_FONTI: `value` null, nota, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte; `data_fonte` della voce null. `fonti` è `[]` negli altri stati.
- Riga, condizione o voce in CONFLITTO_FONTI (una volta per tutte): `examined` true, `source_ref` che nomina entrambi i punti («avviso, punto 3, e rettifica, punto 1»), `data_fonte` null, valore null, i due testi in `fonti` e fra le fonti o i documenti della scheda, ciascuno con la sua data. Una rettifica o una versione successiva che diverge resta CONFLITTO_FONTI anche se è più recente: la skill non decide quale testo prevale, e una domanda chiede quale fa fede.

## `strumenti[]`
`id`, `nome` (testo o `null`), `tipologia` (fatto; `value` fra `contributo`, `prestito_agevolato`, `garanzia`, `equity`, `credito_d_imposta`, `accompagnamento`, `altro` oppure `null`, solo come dichiarata o letta), `valori`, `fonti_ids`, `documenti_ids` (almeno uno dei due non vuoto), più i campi di stato e fonte della voce. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI. Una voce o un suo valore esaminato poggia su una fonte esaminata o un documento fornito dello strumento.

### `valori[]`
`id` (univoco nella scheda), `voce`, `valore`, `numero`, `unita`, più i campi di stato e fonte.
- `voce` (etichette di lavoro): `importo_richiesto`, `importo_concesso_o_offerto`, `importo_massimo_indicato`, `spesa_ammissibile_indicata`, `intensita_o_percentuale`, `tasso_di_interesse`, `durata`, `preammortamento`, `garanzia_richiesta`, `quota_di_capitale_offerta`, `valutazione_indicata`, `costi_e_commissioni`, `quota_a_carico_dell_impresa`, `tempi_di_erogazione`, `altro`.
- `valore`: come scritto nel testo o detto dall'utente, con l'unità; solo con DICHIARATO o VERIFICATO, altrimenti `null`.
- `numero`: il numero che compare nel valore (letto con il punto delle migliaia o con la virgola decimale), oppure `null`; mai un numero ricavato o stimato.
- `unita`: `euro`, `percentuale`, `mesi`, `anni`, `giorni`, `altro`.

## `aritmetica[]`
`id`, `operazione` (`somma`, `differenza`, `prodotto`, `rapporto`), `operandi` (almeno due id di valori; esattamente due per differenza e rapporto), `risultato` (numero), `descrizione` (che cosa mostra, senza giudizi né importi scritti). Regole: operandi DICHIARATO o VERIFICATO con `numero`; somma e differenza fra valori con la stessa unità; prodotto con al massimo una percentuale (divisa per cento); il validatore ricalcola il risultato. Le righe non portano uno stato: valgono quanto i loro operandi. Nessuna riga nella scheda bloccata.

## `documenti[]`
`id`, `categoria` (`offerta_o_delibera_bancaria`, `term_sheet`, `provvedimento_di_concessione`, `preventivo_o_piano_spese`, `comunicazione_ente`, `altro`), `descrizione` (del documento, non il contenuto), `fornito`, più i campi di stato e fonte. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE.
- Citato e non fornito: `fornito` false, `examined` false, di solito DICHIARATO, mai VERIFICATO.
- Fornito: `examined` true; VERIFICATO con data completa, altrimenti DA_CONFERMARE o NON_VERIFICABILE con nota.

## `fonti_da_consultare[]`
Categorie: `avviso_o_bando` (anche più voci, una per strumento), `allegati_e_rettifiche`. Campi: `id`, `categoria`, `descrizione` (senza contenuti a memoria), `testo_incollato`, `riferimento_fonte`, più i campi di stato e fonte. Stati: PROPOSTA, VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE. Tutte le categorie si elencano, anche nella scheda bloccata (PROPOSTA se il testo non è incollato).
- Testo non incollato (anche se scaricato o consultato dall'utente o dall'agente): `testo_incollato` false, `examined` false, PROPOSTA (o NON_APPLICABILE con nota che cita il messaggio), `riferimento_fonte` null.
- Testo incollato: `testo_incollato` true, `examined` true, `source_ref`, `data_fonte`; VERIFICATO con `riferimento_fonte`; senza data DA_CONFERMARE con nota; due versioni che divergono: CONFLITTO_FONTI; `data_fonte`: la data indicata nel testo, altrimenti la data di consultazione dichiarata dall'utente con nota «data di consultazione».

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`. Al massimo 3; almeno min(3, essenziali aperti); prima le domande sugli essenziali aperti in ordine `strumenti`, `fabbisogno`, `soggetto`. `resolves`: `strumenti` (registro vuoto); nome di un fatto o id di una voce aperta (strumento, valore, documento, fonte); tipologia come `s1.tipologia`; id di un documento citato e non fornito; id di una fonte PROPOSTA; id di una voce DICHIARATO solo se la domanda ne chiede il documento (incollarne, allegarne, fornirne, condividerne, trasmetterne o inviarne il testo o la copia: «Può fornire la ricevuta?», «Quali fatture ed estratti conto documentano la spesa?»); mai su una voce chiusa da un documento letto. Mai un id inesistente né una voce chiusa.
- `rinvii[]`: `skill` (un'altra skill del repo, oppure `eu-funding-skills`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (può nominare il tema rifiutato, anche in elenco: «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»; mai un valore come «alta probabilità» o «punteggio 80», né una formula con cui la scheda promette, consiglia o giudica come «vi garantiamo» o «conviene»).

## Esito
BLOCCATO_DA_DATI con `strumenti` vuoto o `fabbisogno`/`soggetto` MANCANTE o DA_CONFERMARE; BLOCCATO_DA_FONTI con uno di essi in CONFLITTO_FONTI o NON_VERIFICABILE; in entrambi almeno una domanda. Altrimenti PARZIALE se resta un elemento aperto (anche un solo strumento), COMPLETO se nessuno. COMPLETO non dice che uno strumento conviene.

## Cosa la scheda non contiene
Nessun giudizio di convenienza, raccomandazione o ordine di preferenza; nessuna rata, costo effettivo, valore attuale, risparmio, diluizione o rendimento calcolati; nessun tasso, intensità, massimale o importo scritto a memoria; nessuna previsione su concessione o erogazione; nessuna garanzia; nessun dato personale. Il validatore rifiuta campi come `convenienza`, `raccomandazione`, `stima`, `miglior_strumento` e, in modo euristico, le formule.

Esempio completo con valori inventati: [`example-financial-comparator.json`](example-financial-comparator.json).
