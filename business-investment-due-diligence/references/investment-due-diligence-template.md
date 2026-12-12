# Modello di scheda di lavoro: lista di controllo di due diligence

La scheda è un file JSON validato con `python3 scripts/validate_investment_due_diligence.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie; ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»): il rifiuto dei segnaposto vale per il valore intero del campo. Nessun dato personale: soci, amministratori, dipendenti e controparti persone fisiche si indicano per ruolo. La scheda non trae conclusioni su rischio, valore o idoneità dell'investimento, non assegna gravità ai riscontri e non interpreta clausole.

Punti del documento: articolo, comma, paragrafo o allegato del testo incollato si scrivono solo in `source_ref` o `riferimento_fonte`; nelle note niente numeri di articolo (nota «letti nel regolamento incollato», `source_ref` «regolamento incollato, approvato il…, articolo 1»).

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta (qui si può citare la domanda dell'utente così com'è) |
| `outcome`, `outcome_reason` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; motivo (almeno 15 caratteri) se non COMPLETO, altrimenti `null`; il motivo può nominare i temi rifiutati come in `refused` («richiesta di garanzia di esito rifiutata»), mai un valore né una formula con cui la scheda promette, consiglia o giudica |
| `operazione`, `soggetto`, `prospettiva` | Fatti essenziali; `prospettiva` ha `value` `impresa_oggetto_dell_investimento`, `investitore` o `null`; vedi «che cosa basta» nella SKILL |
| `controlli` | Lista di controllo con i riscontri, vedi sotto |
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

## `controlli[]`
`id`, `area`, `descrizione`, `origine`, `riscontro`, `evidenza`, `testo_letto`, `riferimento_fonte`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte.
- `area` (etichette di lavoro): `societario`, `cap_table_e_strumenti`, `governance_e_patti`, `contratti`, `proprieta_intellettuale`, `dati_e_privacy`, `sicurezza_informatica`, `lavoro`, `finanza_e_contabilita`, `fiscale`, `contenziosi`, `autorizzazioni_e_regolatorio`, `mercato_e_commerciale`, `term_sheet_e_accordi`, `altro`.
- `descrizione`: che cosa si cerca, senza giudizi né valori.
- `origine` (etichette di lavoro): `letto_in_richiesta` (con `testo_letto` e `riferimento_fonte` della richiesta incollata ed esaminata, collegata in `fonti_ids`), `dichiarato_dall_utente`, `proposto_dalla_skill` (solo la voce; mai in una scheda bloccata). `testo_letto` e `riferimento_fonte` sono `null` per le altre origini.
- `riscontro` (etichette di lavoro) e stati ammessi:

| `riscontro` | Stati | Condizioni |
| --- | --- | --- |
| `riscontrato` | VERIFICATO, DA_CONFERMARE | `evidenza` (che cosa si vede), `examined` true, documento fornito in `documenti_ids` |
| `non_riscontrato` | VERIFICATO, DA_CONFERMARE | `evidenza` (che cosa si è esaminato), `examined` true, documento fornito in `documenti_ids`; assenza di prova, non prova contraria |
| `difforme` | CONFLITTO_FONTI | due documenti forniti divergono: `fonti` con ciò che ciascuno riporta, `evidenza` null |
| `difforme` | DA_CONFERMARE | un documento differisce da ciò che l'utente dichiara: `evidenza` dice che cosa riporta il documento |
| `dichiarato` | DICHIARATO | l'utente dice che c'è ma non lo fornisce; `evidenza` null; resta aperto |
| `da_confermare` | DA_CONFERMARE, NON_VERIFICABILE | documento illeggibile o parziale; nota |
| `null` | PROPOSTA, NON_APPLICABILE | proposto e non riscontrato (aperto); non applicabile per dichiarazione dell'utente (nota che cita il messaggio) |

## `documenti[]`
`id`, `categoria` (`atto_costitutivo_e_statuto`, `libro_soci_o_cap_table`, `patti_parasociali`, `bilancio_o_situazione_contabile`, `contratto`, `documento_proprieta_intellettuale`, `documento_privacy_e_sicurezza`, `documento_lavoro`, `documento_fiscale`, `documento_contenzioso`, `autorizzazione_o_certificato`, `business_plan_o_presentazione`, `term_sheet`, `altro`), `descrizione` (del documento, non il contenuto), `fornito`, più i campi di stato e fonte. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE.
- Citato e non fornito: `fornito` false, `examined` false, di solito DICHIARATO, mai VERIFICATO; una domanda può chiederne il testo.
- Fornito: `examined` true; VERIFICATO con data completa, altrimenti DA_CONFERMARE o NON_VERIFICABILE con nota.

## `fonti_da_consultare[]`
Categoria: `richiesta_documentale` (lista di controllo o richiesta di documenti). Campi: `id`, `categoria`, `descrizione` (senza contenuti a memoria), `testo_incollato`, `riferimento_fonte`, più i campi di stato e fonte. Stati: PROPOSTA, VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE. Si elenca anche nella scheda bloccata.
- Testo non incollato (anche se ricevuto o consultato): `testo_incollato` false, `examined` false, PROPOSTA (o NON_APPLICABILE con nota che cita il messaggio), `riferimento_fonte` null.
- Testo incollato: `testo_incollato` true, `examined` true, `source_ref`, `data_fonte`; VERIFICATO con `riferimento_fonte`; senza data DA_CONFERMARE con nota.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`. Al massimo 3; almeno min(3, essenziali aperti); prima le domande sugli essenziali aperti in ordine `operazione`, `soggetto`, `prospettiva`. `resolves`: nome di un fatto o id di un controllo, documento o fonte aperti; id di un documento citato e non fornito; id di una fonte PROPOSTA; id di un controllo DICHIARATO solo se la domanda ne chiede il documento (incollarne, allegarne, fornirne, condividerne, trasmetterne o inviarne il testo o la copia: «Può fornire la ricevuta?», «Quali fatture ed estratti conto documentano la spesa?»); mai su una voce chiusa da un documento letto. Mai un id inesistente né una voce chiusa.
- `rinvii[]`: `skill` (un'altra skill del repo, oppure `eu-funding-skills`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (può nominare il tema rifiutato, anche in elenco: «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»; mai un valore come «alta probabilità» o «punteggio 80», né una formula con cui la scheda promette, consiglia o giudica come «vi garantiamo» o «conviene»).

## Esito
BLOCCATO_DA_DATI con un essenziale MANCANTE o DA_CONFERMARE; BLOCCATO_DA_FONTI con un essenziale in CONFLITTO_FONTI o NON_VERIFICABILE; in entrambi almeno una domanda e nessun controllo proposto dalla skill. Altrimenti PARZIALE se resta un elemento aperto, COMPLETO se nessuno. COMPLETO non dice che l'investimento sia sicuro, adeguato o da fare.

## Cosa la scheda non contiene
Nessuna conclusione su rischio, valore o idoneità dell'investimento, nessuna gravità, materialità o severità dei riscontri, nessuna interpretazione giuridica, nessuna valutazione o diluizione calcolata, nessuna scelta fra documenti difformi, nessuna certificazione, nessun invito a procedere, nessuna divulgazione di documenti, nessun dato personale. Il validatore rifiuta campi come `severita`, `rischio`, `criticita`, `red_flag`, `materialita`, `rilievo`, `valore_impresa`, `interpretazione` e, in modo euristico, le formule.

Esempio completo con valori inventati: [`example-investment-due-diligence.json`](example-investment-due-diligence.json).
