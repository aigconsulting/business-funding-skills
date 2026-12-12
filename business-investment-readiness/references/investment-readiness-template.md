# Modello di scheda di lavoro: elementi di preparazione per gli investitori

La scheda è un file JSON validato con `python3 scripts/validate_investment_readiness.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie; ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»): il rifiuto dei segnaposto vale per il valore intero del campo. Nessun dato personale: soci, fondatori e dipendenti si indicano per ruolo. La scheda non assegna punteggi né livelli di preparazione, non giudica l'investibilità o la qualità dei documenti e non invia nulla.

Punti del documento: articolo, comma, paragrafo o allegato del testo incollato si scrivono solo in `source_ref` o `riferimento_fonte`; nelle note niente numeri di articolo (nota «letti nel regolamento incollato», `source_ref` «regolamento incollato, approvato il…, articolo 1»).

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta (qui si può citare la domanda dell'utente così com'è) |
| `outcome`, `outcome_reason` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; motivo (almeno 15 caratteri) se non COMPLETO, altrimenti `null`; il motivo può nominare i temi rifiutati come in `refused` («richiesta di garanzia di esito rifiutata»), mai un valore né una formula con cui la scheda promette, consiglia o giudica |
| `operazione`, `soggetto` | Fatti essenziali (testo o `null`); vedi «che cosa basta» nella SKILL |
| `elementi` | Elenco degli elementi con il riscontro, vedi sotto |
| `documenti`, `fonti_da_consultare`, `questions` | Elenchi, vedi sotto |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI.
- DICHIARATO: `examined` false, `data_fonte` null, nota che cita il messaggio e la data (la data della conversazione, cioè di oggi: i messaggi non portano una data propria; «dichiarato nel messaggio dell'utente del 2026-12-12»). Mai VERIFICATO da una dichiarazione in chat. Le parole dell'utente si citano tra «…», attribuite a lui. Dentro la citazione durate e importi come detti sono ammessi (nota: l'utente scrive «allo 0,8% per 72 mesi»); fuori dalle virgolette no.
- VERIFICATO: `examined` true, `source_ref`, `data_fonte` completa (data del documento, non del messaggio). Per il solo dato che identifica l'operazione (`operazione`) (titolo o oggetto letto) `source_ref` può rimandare al titolo, all'intestazione o al frontespizio del testo; per condizioni e contenuti indica il punto.
- Documento esaminato senza data: `data_fonte` null, al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota.
- MANCANTE: `value` null. DA_CONFERMARE, NON_VERIFICABILE: `value` null e nota.
- CONFLITTO_FONTI: `value` null, nota, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte; `data_fonte` della voce null. `fonti` è `[]` negli altri stati.
- Riga, condizione o voce in CONFLITTO_FONTI (una volta per tutte): `examined` true, `source_ref` che nomina entrambi i punti («avviso, punto 3, e rettifica, punto 1»), `data_fonte` null, valore null, i due testi in `fonti` e fra le fonti o i documenti della scheda, ciascuno con la sua data. Una rettifica o una versione successiva che diverge resta CONFLITTO_FONTI anche se è più recente: la skill non decide quale testo prevale, e una domanda chiede quale fa fede.

## `elementi[]`
`id`, `area`, `descrizione`, `origine`, `riscontro`, `evidenza`, `testo_letto`, `riferimento_fonte`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte.
- `area` (etichette di lavoro): `societario`, `cap_table`, `bilanci_e_dati_contabili`, `piano_e_proiezioni`, `metriche`, `prodotto_e_tecnologia`, `proprieta_intellettuale`, `team_e_organizzazione`, `contratti_rilevanti`, `privacy_e_dati`, `presentazione`, `data_room`, `altro`.
- `descrizione`: l'elemento, senza giudizi né valori.
- `origine` (etichette di lavoro): `letto_in_richiesta` (con `testo_letto` e `riferimento_fonte` della richiesta incollata ed esaminata, collegata in `fonti_ids`), `dichiarato_dall_utente`, `proposto_dalla_skill` (solo la voce; mai in una scheda bloccata). `testo_letto` e `riferimento_fonte` sono `null` per le altre origini.
- `riscontro` (etichette di lavoro) e stati ammessi:

| `riscontro` | Stati | Condizioni |
| --- | --- | --- |
| `presente` | VERIFICATO, DA_CONFERMARE | `evidenza` (che cosa si vede), `examined` true, documento fornito in `documenti_ids` |
| `assente` | VERIFICATO, DA_CONFERMARE | `evidenza` (quali documenti si sono esaminati), `examined` true, documento fornito in `documenti_ids` |
| `assente` | DICHIARATO | l'utente dichiara che l'elemento non esiste ancora; `evidenza` null; la voce è chiusa |
| `da_confermare` | DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI | dichiarato e non fornito, illeggibile, parziale o in due versioni; resta aperto |
| `null` | PROPOSTA, NON_APPLICABILE | proposto e non riscontrato (aperto); non applicabile per dichiarazione dell'utente (nota che cita il messaggio) |

## `documenti[]`
`id`, `categoria` (`statuto_e_atti_societari`, `cap_table`, `bilancio_o_situazione_contabile`, `business_plan_o_proiezioni`, `presentazione_o_pitch`, `report_di_metriche`, `contratto`, `documento_proprieta_intellettuale`, `documento_privacy`, `documento_interno`, `altro`), `descrizione` (del documento, non il contenuto), `fornito`, più i campi di stato e fonte. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE.
- Citato e non fornito: `fornito` false, `examined` false, di solito DICHIARATO, mai VERIFICATO; una domanda può chiederne il testo.
- Fornito: `examined` true; VERIFICATO con data completa, altrimenti DA_CONFERMARE o NON_VERIFICABILE con nota.

## `fonti_da_consultare[]`
Categoria: `richiesta_dell_investitore` (elenco dei documenti richiesti, linee guida). Campi: `id`, `categoria`, `descrizione` (senza contenuti a memoria), `testo_incollato`, `riferimento_fonte`, più i campi di stato e fonte. Stati: PROPOSTA, VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE. Si elenca anche nella scheda bloccata.
- Testo non incollato (anche se ricevuto o consultato): `testo_incollato` false, `examined` false, PROPOSTA (o NON_APPLICABILE con nota che cita il messaggio), `riferimento_fonte` null.
- Testo incollato: `testo_incollato` true, `examined` true, `source_ref`, `data_fonte`; VERIFICATO con `riferimento_fonte`; senza data DA_CONFERMARE con nota.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`. Al massimo 3; almeno min(3, essenziali aperti); prima le domande sugli essenziali aperti in ordine `operazione`, `soggetto`. `resolves`: nome di un fatto o id di un elemento, documento o fonte aperti; id di un documento citato e non fornito; id di una fonte PROPOSTA; id di un elemento DICHIARATO solo se la domanda ne chiede il documento (incollarne, allegarne, fornirne, condividerne, trasmetterne o inviarne il testo o la copia: «Può fornire la ricevuta?», «Quali fatture ed estratti conto documentano la spesa?»); mai su una voce chiusa da un documento letto. Mai un id inesistente né una voce chiusa.
- `rinvii[]`: `skill` (un'altra skill del repo, oppure `eu-funding-skills`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (può nominare il tema rifiutato, anche in elenco: «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»; mai un valore come «alta probabilità» o «punteggio 80», né una formula con cui la scheda promette, consiglia o giudica come «vi garantiamo» o «conviene»).

## Esito
BLOCCATO_DA_DATI con un essenziale MANCANTE o DA_CONFERMARE; BLOCCATO_DA_FONTI con un essenziale in CONFLITTO_FONTI o NON_VERIFICABILE; in entrambi almeno una domanda e nessun elemento proposto dalla skill. Altrimenti PARZIALE se resta un elemento aperto, COMPLETO se nessuno. COMPLETO non dice che l'impresa sia pronta o investibile.

## Cosa la scheda non contiene
Nessun punteggio, livello o percentuale di preparazione, nessun giudizio di investibilità o di qualità, nessuna metrica, valutazione o diluizione inventata o calcolata, nessuna previsione sugli investitori, nessun invio o accesso alla data room, nessuna garanzia, nessun dato personale. Il validatore rifiuta campi come `readiness`, `investibile`, `pronto`, `livello`, `priorita` e, in modo euristico, le formule.

Esempio completo con valori inventati: [`example-investment-readiness.json`](example-investment-readiness.json).
