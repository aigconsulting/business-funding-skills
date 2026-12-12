# Modello di scheda di lavoro: struttura del progetto

La scheda è un file JSON validato con `python3 scripts/validate_project_designer.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie; ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»): il rifiuto dei segnaposto vale per il valore intero del campo. Nessun dato personale. La scheda non giudica il progetto, non stima risultati o impatti e non inventa target, indicatori o budget.

Punti del documento: articolo, comma, paragrafo o allegato del testo incollato si scrivono solo in `source_ref` o `riferimento_fonte`; nelle note niente numeri di articolo (nota «letti nel regolamento incollato», `source_ref` «regolamento incollato, approvato il…, articolo 1»).

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta (qui si può citare la domanda dell'utente così com'è) |
| `outcome`, `outcome_reason` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; motivo (almeno 15 caratteri) se non COMPLETO, altrimenti `null`; il motivo può nominare i temi rifiutati come in `refused` («richiesta di garanzia di esito rifiutata»), mai un valore né una formula con cui la scheda promette, consiglia o giudica |
| `intervento`, `soggetto` | Fatti essenziali (testo o `null`); vedi «che cosa basta» nella SKILL |
| `misura` | Fatto non essenziale; NON_APPLICABILE se l'utente dichiara di progettare senza una misura |
| `voci` | Struttura del progetto, vedi sotto |
| `documenti`, `fonti_da_consultare`, `questions` | Elenchi, vedi sotto |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI (e NON_APPLICABILE per `misura`).
- DICHIARATO: `examined` false, `data_fonte` null, nota che cita il messaggio e la data (la data della conversazione, cioè di oggi: i messaggi non portano una data propria; «dichiarato nel messaggio dell'utente del 2026-12-12»). Mai VERIFICATO da una dichiarazione in chat. Le parole dell'utente si citano tra «…», attribuite a lui. Dentro la citazione durate e importi come detti sono ammessi (nota: l'utente scrive «allo 0,8% per 72 mesi»); fuori dalle virgolette no. Un fatto riferito come detto da un terzo è DICHIARATO con nota sulla provenienza.
- VERIFICATO: `examined` true, `source_ref`, `data_fonte` completa (data del documento, non del messaggio). Per il solo dato che identifica la misura (`misura`) (titolo o oggetto letto) `source_ref` può rimandare al titolo, all'intestazione o al frontespizio del testo; per condizioni e contenuti indica il punto.
- Documento esaminato senza data: `data_fonte` null, al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota.
- MANCANTE: `value` null. DA_CONFERMARE, NON_VERIFICABILE, NON_APPLICABILE: `value` null e nota.
- CONFLITTO_FONTI: `value` null, nota, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte; `data_fonte` della voce null. `fonti` è `[]` negli altri stati.
- Riga, condizione o voce in CONFLITTO_FONTI (una volta per tutte): `examined` true, `source_ref` che nomina entrambi i punti («avviso, punto 3, e rettifica, punto 1»), `data_fonte` null, valore null, i due testi in `fonti` e fra le fonti o i documenti della scheda, ciascuno con la sua data. Una rettifica o una versione successiva che diverge resta CONFLITTO_FONTI anche se è più recente: la skill non decide quale testo prevale, e una domanda chiede quale fa fede.

## `voci[]` (la struttura)
`id`, `componente`, `testo`, `collegata_a`, `indicatore`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte.

| `componente` (etichetta di lavoro) | Campo `project` del dossier |
| --- | --- |
| `contesto` | `context` |
| `problemi` | `problems` |
| `obiettivi_generali` | `general_goals` |
| `obiettivi_specifici` | `specific_goals` |
| `attivita` | `activities` |
| `output` | `outputs` |
| `risultati` | `outcomes` |
| `impatti` | `impacts` |
| `indicatori` | `indicators` |
| `rischi` | `risks` |

- Stati: DICHIARATO e VERIFICATO con `testo` (contenuto come detto o letto, anche con numeri e importi); PROPOSTA con `testo` = titolo neutro senza numeri, nota, `examined` false, `fonti_ids` e `documenti_ids` vuoti; MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE con `testo` null e nota (NON_APPLICABILE solo per dichiarazione dell'utente).
- VERIFICATO: `examined` true, `source_ref`, `data_fonte`, e almeno un documento fornito (`documenti_ids`) o una fonte esaminata (`fonti_ids`).
- `collegata_a`: id di altre voci (mai la voce stessa), come dichiarato o letto.
- `indicatore`: `null` fuori dal componente `indicatori`; negli indicatori un oggetto `{unita, baseline, target, periodo, metodo_rilevazione}` (nel dossier `unit`, `baseline`, `target`, `period`, `measurement_method`), ciascun campo come dichiarato o letto oppure `null`; tutti `null` se la voce non è DICHIARATO o VERIFICATO.
- Scheda operativa (non bloccata): almeno una voce per componente. Scheda bloccata: nessuna voce PROPOSTA o MANCANTE.

## `documenti[]`
`id`, `categoria` (`studio_o_analisi`, `piano_aziendale`, `preventivo_o_contratto`, `dati_aziendali`, `attestazione_di_terzi`, `altro`), `descrizione` (del documento, non il contenuto), `fornito`, più i campi di stato e fonte. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE.
- Citato e non fornito: `fornito` false, `examined` false, di solito DICHIARATO, mai VERIFICATO; una domanda può chiederne il testo.
- Fornito: `examined` true; VERIFICATO con data completa, altrimenti DA_CONFERMARE o NON_VERIFICABILE con nota.

## `fonti_da_consultare[]`
Categorie: `avviso_o_bando`, `allegati_e_rettifiche`. Campi: `id`, `categoria`, `descrizione` (senza contenuti a memoria), `testo_incollato`, `riferimento_fonte`, più i campi di stato e fonte. Stati: PROPOSTA, VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE. Tutte le categorie si elencano, anche nella scheda bloccata.
- Testo non incollato (anche se scaricato o consultato): `testo_incollato` false, `examined` false, PROPOSTA (o NON_APPLICABILE con nota che cita il messaggio), `riferimento_fonte` null.
- Testo incollato: `testo_incollato` true, `examined` true, `source_ref`, `data_fonte`; VERIFICATO con `riferimento_fonte`; senza data DA_CONFERMARE con nota; `data_fonte`: la data indicata nel testo, altrimenti la data di consultazione dichiarata dall'utente con nota «data di consultazione».

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`. Al massimo 3; almeno min(3, essenziali aperti); prima le domande sugli essenziali aperti in ordine `intervento`, `soggetto`. `resolves`: nome di un fatto o id di una voce aperta (MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI); id di un documento citato e non fornito; id di una fonte PROPOSTA; id di una voce DICHIARATO solo se la domanda ne chiede il documento (incollarne, allegarne, fornirne, condividerne, trasmetterne o inviarne il testo o la copia: «Può fornire la ricevuta?», «Quali fatture ed estratti conto documentano la spesa?»); mai su una voce chiusa da un documento letto. Mai un id inesistente né una voce chiusa.
- `rinvii[]`: `skill` (un'altra skill del repo, oppure `eu-funding-skills`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (può nominare il tema rifiutato, anche in elenco: «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»; mai un valore come «alta probabilità» o «punteggio 80», né una formula con cui la scheda promette, consiglia o giudica come «vi garantiamo» o «conviene»).

## Esito
BLOCCATO_DA_DATI con un essenziale MANCANTE o DA_CONFERMARE; BLOCCATO_DA_FONTI con un essenziale in CONFLITTO_FONTI o NON_VERIFICABILE; in entrambi almeno una domanda. Altrimenti PARZIALE se resta un elemento aperto, COMPLETO se nessuno. COMPLETO non è un giudizio sul progetto.

## Cosa la scheda non contiene
Nessun target, baseline, indicatore, risultato, impatto o importo inventato o stimato, nessun budget costruito dalla skill, nessun punteggio, giudizio di qualità, probabilità o garanzia di esito, nessuna conclusione sull'ammissibilità, nessuna data calcolata, nessun dato personale. Il validatore rifiuta campi come `punteggio`, `stima`, `previsione`, `raccomandazione` e, in modo euristico, le formule.

Esempio completo con valori inventati: [`example-project-designer.json`](example-project-designer.json).
