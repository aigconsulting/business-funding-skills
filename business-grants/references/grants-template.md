# Modello di scheda di lavoro: scheda della misura a contributo

La scheda è un file JSON validato con `python3 scripts/validate_grants.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie; ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»): il rifiuto dei segnaposto vale per il valore intero del campo. Nessun dato personale. La scheda non calcola il contributo spettante, non lo dà per acquisito e non giudica l'ammissibilità.

Punti del documento: articolo, comma, paragrafo o allegato del testo incollato si scrivono solo in `source_ref` o `riferimento_fonte`; nelle note niente numeri di articolo (nota «letti nel regolamento incollato», `source_ref` «regolamento incollato, approvato il…, articolo 1»).

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta (qui si può citare la domanda dell'utente così com'è) |
| `outcome`, `outcome_reason` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; motivo (almeno 15 caratteri) se non COMPLETO, altrimenti `null`; il motivo può nominare i temi rifiutati come in `refused` («richiesta di garanzia di esito rifiutata»), mai un valore né una formula con cui la scheda promette, consiglia o giudica |
| `misura`, `soggetto` | Fatti essenziali (testo o `null`); vedi «che cosa basta» nella SKILL |
| `condizioni` | Registro delle voci, vedi sotto |
| `aritmetica` | Operazioni sui soli valori dichiarati o letti, vedi sotto |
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

## `condizioni[]`
`id`, `voce`, `descrizione`, `valore`, `numero`, `unita`, `testo_letto`, `riferimento_fonte`, `fonti_ids`, `documenti_ids`, più i campi di stato e fonte.
- `voce` (etichette di lavoro): `stanziamento_complessivo`, `massimo_per_impresa`, `intensita_di_aiuto`, `costo_ammissibile`, `spese_ammissibili`, `periodo_di_ammissibilita_delle_spese`, `regime_di_aiuto`, `cumulo`, `anticipazione`, `erogazioni_e_liquidita`, `rendicontazione`, `mantenimento`, `revoca_e_recupero`, `altro`. Stanziamento, massimo per impresa, intensità, costo ammissibile ed erogazioni sono voci distinte: una condizione per voce.
- `descrizione`: sintesi neutra, senza giudizi né cifre. `valore`: come scritto o detto («50 per cento delle spese ammissibili», «per 3 anni dall'erogazione del saldo») oppure `null`; in una condizione letta i suoi numeri compaiono in `testo_letto`; `null` con CONFLITTO_FONTI e NON_APPLICABILE.
- `numero`: un numero che compare nel valore, oppure `null` (mai ricavato); `unita`: `euro`, `percentuale`, `mesi`, `anni`, `giorni`, `altro` o `null`, obbligatoria con un numero; `intensita_di_aiuto` in `percentuale` o `altro`; `stanziamento_complessivo`, `massimo_per_impresa`, `costo_ammissibile` in `euro` o `altro`.
- `testo_letto`: le parole dell'avviso come sono (qui sono ammessi «deve», importi, norme). `riferimento_fonte`: punto, articolo o pagina. Entrambi solo se la condizione è letta in un testo esaminato, altrimenti `null`.
- Stati: VERIFICATO (letta, con testo, punto e un testo incollato collegato in `fonti_ids` o `documenti_ids`), DICHIARATO (resta aperta), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE (per dichiarazione dell'utente, nota che cita il messaggio; se la voce è letta nel testo incollato, `examined` true con `testo_letto`, `riferimento_fonte`, `source_ref` e `data_fonte` del testo e valore null (lo stato lo dà la dichiarazione, non il testo); se non è letta, `examined` false e testo e punto null). Mai MANCANTE.
- Con l'avviso esaminato la scheda riporta almeno una condizione.

## `aritmetica[]`
`id`, `operazione` (`somma`, `differenza`, `prodotto`, `rapporto`), `operandi` (id di condizioni DICHIARATO o VERIFICATO con `numero`), `risultato` (numero; il validatore lo ricalcola), `descrizione` (dice che è aritmetica sui valori indicati; senza importi né giudizi). Somma e differenza fra valori con la stessa unità; somma solo fra condizioni della stessa voce; prodotto con al massimo una percentuale. Le righe non portano uno stato: valgono quanto i loro operandi. Nessuna operazione in una scheda bloccata.

## `documenti[]`
`id`, `categoria` (`preventivo_o_piano_spese`, `provvedimento_di_concessione`, `comunicazione_ente`, `documento_interno`, `altro`), `descrizione` (del documento, non il contenuto), `fornito`, più i campi di stato e fonte. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE.
- Citato e non fornito: `fornito` false, `examined` false, di solito DICHIARATO, mai VERIFICATO; una domanda può chiederne il testo.
- Fornito: `examined` true; VERIFICATO con data completa, altrimenti DA_CONFERMARE o NON_VERIFICABILE con nota.

## `fonti_da_consultare[]`
Categorie: `avviso_o_bando`, `allegati_e_rettifiche`. Campi: `id`, `categoria`, `descrizione` (senza contenuti a memoria), `testo_incollato`, `riferimento_fonte`, più i campi di stato e fonte. Stati: PROPOSTA, VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE. Tutte le categorie si elencano, anche nella scheda bloccata.
- Testo non incollato (anche se scaricato, consultato o indicato): `testo_incollato` false, `examined` false, PROPOSTA (o NON_APPLICABILE con nota che cita il messaggio), `riferimento_fonte` null.
- Testo incollato: `testo_incollato` true, `examined` true, `source_ref`, `data_fonte`; VERIFICATO con `riferimento_fonte`; senza data DA_CONFERMARE con nota.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`. Al massimo 3; almeno min(3, essenziali aperti); prima le domande sugli essenziali aperti in ordine `misura`, `soggetto`. Con gli essenziali noti e l'avviso non incollato, una domanda ha `resolves` = id della fonte `avviso_o_bando`. `resolves`: nome di un fatto o id di una condizione, documento o fonte aperti; id di un documento citato e non fornito; id di una fonte PROPOSTA; id di una condizione DICHIARATO solo se la domanda ne chiede il testo (incollarne, allegarne, fornirne, condividerne, trasmetterne o inviarne il testo o la copia: «Può fornire la ricevuta?», «Quali fatture ed estratti conto documentano la spesa?»); mai su una voce chiusa da un documento letto. Mai un id inesistente né una voce chiusa.
- `rinvii[]`: `skill` (un'altra skill del repo, oppure `eu-funding-skills`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (può nominare il tema rifiutato, anche in elenco: «garanzia di esito», «punteggio previsto», «giudizi di convenienza né raccomandazioni»; mai un valore come «alta probabilità» o «punteggio 80», né una formula con cui la scheda promette, consiglia o giudica come «vi garantiamo» o «conviene»).

## Esito
BLOCCATO_DA_DATI con un essenziale MANCANTE o DA_CONFERMARE; BLOCCATO_DA_FONTI con un essenziale in CONFLITTO_FONTI o NON_VERIFICABILE o senza avviso esaminato; in entrambi almeno una domanda. Altrimenti PARZIALE se resta un elemento aperto (anche una condizione solo dichiarata), COMPLETO se nessuno. COMPLETO non dice che l'impresa sia ammissibile né che il contributo sia acquisito.

## Cosa la scheda non contiene
Nessun contributo calcolato come spettante o dato per acquisito, nessun giudizio di ammissibilità, di regime o di convenienza, nessuna intensità o importo a memoria, nessuna previsione di tempi o esiti, nessun punteggio, probabilità o garanzia, nessun dato personale. Il validatore rifiuta campi come `contributo_spettante`, `contributo_calcolato`, `ammissibile`, `stima` e, in modo euristico, le formule.

Esempio completo con valori inventati: [`example-grants.json`](example-grants.json).
