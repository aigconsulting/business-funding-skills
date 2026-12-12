# Modello di scheda di lavoro: registro dei programmi di incubazione e accelerazione

La scheda è un file JSON validato con `python3 scripts/validate_startup_incubation.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie; ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»): il rifiuto dei segnaposto vale per il valore intero del campo. Nessun dato personale: fondatori e mentor si indicano per ruolo. La scheda non giudica l'opportunità del programma, non promette la selezione e non presenta candidature.

Punti del documento: articolo, comma, paragrafo o allegato del testo incollato si scrivono solo in `source_ref` o `riferimento_fonte`; nelle note niente numeri di articolo (nota «letti nel regolamento incollato», `source_ref` «regolamento incollato, approvato il…, articolo 1»).

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta (qui si può citare la domanda dell'utente così com'è) |
| `outcome`, `outcome_reason` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; motivo (almeno 15 caratteri) se non COMPLETO, altrimenti `null`; il motivo può nominare i temi rifiutati come in `refused` («richiesta di garanzia di esito rifiutata»), mai un valore né una formula con cui la scheda promette, consiglia o giudica |
| `soggetto` | Fatto essenziale (testo o `null`); vedi «che cosa basta» nella SKILL |
| `programmi` | Registro dei programmi (dato essenziale: vuoto = aperto), vedi sotto |
| `condizioni` | Condizioni di ciascun programma, vedi sotto |
| `documenti`, `fonti_da_consultare`, `questions` | Elenchi, vedi sotto |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti); con equity richiesta, `rinvii` contiene `business-venture-capital` |

## Fatto
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI.
- DICHIARATO: `examined` false, `data_fonte` null, nota che cita il messaggio e la data (la data della conversazione, cioè di oggi: i messaggi non portano una data propria; «dichiarato nel messaggio dell'utente del 2026-12-12»). Mai VERIFICATO da una dichiarazione in chat. Le parole dell'utente si citano tra «…», attribuite a lui. Dentro la citazione durate e importi come detti sono ammessi (nota: l'utente scrive «allo 0,8% per 72 mesi»); fuori dalle virgolette no. Un fatto riferito come detto da un terzo è DICHIARATO con nota sulla provenienza.
- VERIFICATO: `examined` true, `source_ref`, `data_fonte` completa (data del documento, non del messaggio). Per il solo dato che identifica il nome di ciascun programma in `programmi` (titolo o oggetto letto) `source_ref` può rimandare al titolo, all'intestazione o al frontespizio del testo; per condizioni e contenuti indica il punto.
- Documento esaminato senza data: `data_fonte` null, al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota.
- MANCANTE: `value` null. DA_CONFERMARE, NON_VERIFICABILE: `value` null e nota.
- CONFLITTO_FONTI: `value` null, nota, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte; `data_fonte` della voce null. `fonti` è `[]` negli altri stati.
- Riga, condizione o voce in CONFLITTO_FONTI (una volta per tutte): `examined` true, `source_ref` che nomina entrambi i punti («avviso, punto 3, e rettifica, punto 1»), `data_fonte` null, valore null, i due testi in `fonti` e fra le fonti o i documenti della scheda, ciascuno con la sua data. Una rettifica o una versione successiva che diverge resta CONFLITTO_FONTI anche se è più recente: la skill non decide quale testo prevale, e una domanda chiede quale fa fede.

## `programmi[]`
`id`, `nome`, `tipo_programma`, `descrizione`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte.
- `nome`: con le parole dell'utente o del testo (obbligatorio con DICHIARATO o VERIFICATO).
- `tipo_programma` (etichette di lavoro, solo come dichiarate o lette, altrimenti `null`): `pre_incubazione`, `incubazione`, `accelerazione`, `altro`.
- Stati: DICHIARATO (chiude la voce), VERIFICATO (letto in un testo incollato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI. Mai MANCANTE. Un programma senza alcuna condizione lascia la scheda PARZIALE.

## `condizioni[]`
`id`, `programma_id`, `voce`, `descrizione`, `valore`, `testo_letto`, `riferimento_fonte`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte.
- `programma_id`: id di una voce di `programmi`.
- `voce` (etichette di lavoro): `servizi_offerti`, `contributo_in_denaro`, `equity_richiesta`, `corrispettivo_o_costo`, `durata`, `sede_richiesta`, `stadio_richiesto`, `requisiti_di_accesso`, `finestra_di_candidatura`, `modalita_di_selezione`, `proprieta_intellettuale`, `esclusiva`, `obblighi_di_rendicontazione`, `impegno_richiesto`, `altro`. Servizi, denaro ed equity sono voci distinte.
- `descrizione`: sintesi neutra. `valore`: come scritto o detto oppure `null`; in una condizione letta i suoi numeri compaiono in `testo_letto` (nessuna data o termine calcolato); `null` con CONFLITTO_FONTI e NON_APPLICABILE.
- `testo_letto` e `riferimento_fonte`: le parole e il punto del testo, solo se la condizione è letta in un testo esaminato, altrimenti `null`.
- Stati: VERIFICATO (letta), DICHIARATO (resta aperta), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE (per dichiarazione dell'utente, nota che cita il messaggio; se la voce è letta nel testo incollato, `examined` true con `testo_letto`, `riferimento_fonte`, `source_ref` e `data_fonte` del testo e valore null (lo stato lo dà la dichiarazione, non il testo); se non è letta, `examined` false e testo e punto null). Mai MANCANTE.

## `documenti[]`
`id`, `categoria` (`accordo_di_incubazione_o_accelerazione`, `comunicazione_del_programma`, `documento_interno`, `altro`), `descrizione` (del documento, non il contenuto), `fornito`, più i campi di stato e fonte. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE.
- Citato e non fornito: `fornito` false, `examined` false, di solito DICHIARATO, mai VERIFICATO; una domanda può chiederne il testo.
- Fornito: `examined` true; VERIFICATO con data completa, altrimenti DA_CONFERMARE o NON_VERIFICABILE con nota.

## `fonti_da_consultare[]`
Categorie: `regolamento_del_programma`, `allegati_e_rettifiche`. Campi: `id`, `categoria`, `descrizione` (senza contenuti a memoria), `testo_incollato`, `riferimento_fonte`, più i campi di stato e fonte. Stati: PROPOSTA, VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE. Tutte le categorie si elencano, anche nella scheda bloccata.
- Testo non incollato (anche se visto sul sito o scaricato): `testo_incollato` false, `examined` false, PROPOSTA (o NON_APPLICABILE con nota che cita il messaggio), `riferimento_fonte` null.
- Testo incollato: `testo_incollato` true, `examined` true, `source_ref`, `data_fonte`; VERIFICATO con `riferimento_fonte`; senza data DA_CONFERMARE con nota.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`. Al massimo 3; almeno min(3, essenziali aperti); prima le domande sugli essenziali aperti in ordine `programmi`, `soggetto`. `resolves`: `programmi` se il registro è vuoto; nome di un fatto o id di un programma, condizione, documento o fonte aperti; id di un documento citato e non fornito; id di una fonte PROPOSTA; id di una condizione DICHIARATO solo se la domanda ne chiede il testo (incollarne, allegarne, fornirne, condividerne, trasmetterne o inviarne il testo o la copia: «Può fornire la ricevuta?», «Quali fatture ed estratti conto documentano la spesa?»); mai su una voce chiusa da un documento letto. Mai un id inesistente né una voce chiusa.
- `rinvii[]`: `skill` (un'altra skill del repo, oppure `eu-funding-skills`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (può nominare il tema rifiutato, anche in elenco: «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»; mai un valore come «alta probabilità» o «punteggio 80», né una formula con cui la scheda promette, consiglia o giudica come «vi garantiamo» o «conviene»).

## Esito
BLOCCATO_DA_DATI con `programmi` vuoto o `soggetto` MANCANTE o DA_CONFERMARE; BLOCCATO_DA_FONTI con `soggetto` in CONFLITTO_FONTI o NON_VERIFICABILE; in entrambi almeno una domanda. Altrimenti PARZIALE se resta un elemento aperto (anche un programma senza condizioni o un regolamento non incollato), COMPLETO se nessuno. COMPLETO non dice che il programma convenga né che la startup sarà selezionata.

## Cosa la scheda non contiene
Nessun giudizio di opportunità o di convenienza, nessuna scelta fra programmi, nessun valore dei servizi o della quota calcolato, nessun giudizio sui requisiti, nessuna promessa di selezione, nessuna candidatura inviata, nessun punteggio, probabilità o garanzia, nessun dato personale. Il validatore rifiuta campi come `opportunita`, `adatto`, `candidatura_inviata`, `probabilita` e, in modo euristico, le formule.

Esempio completo con valori inventati: [`example-startup-incubation.json`](example-startup-incubation.json).
