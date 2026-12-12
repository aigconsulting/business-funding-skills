# Risultati delle prove

## Prima prova cieca (2026-12-12)

Dieci scenari eseguiti da un agente isolato, che conosceva solo la SKILL, il modello e l'esempio (non gli esiti attesi). Colonne: primo e secondo esito del validatore sulla scheda dell'agente (secondo esito «–» se il primo era PASS); esito scritto nella scheda (`outcome`); esito atteso del caso di prova al momento della prova (→ esito atteso dopo le correzioni, se cambiato); esito dei validatori corretti sulla scheda finale, non modificata (FAIL con il tema della regola che la scheda non rispetta); esito dei validatori corretti sulla prima versione della scheda, quando il primo esito era FAIL (ricostruita dal REPORT dell'agente, fuori dal repo); scostamento e decisione. Le schede e i messaggi della prova restano fuori dal repo; qui non se ne copia il contenuto. Le correzioni sono nei commit «Tema 1»…«Tema 12» del ramo `fix/eval-1-business-funding`.

Sintesi: primo esito 9/10 PASS, secondo esito 10/10 PASS; schede finali con i validatori corretti 10/10 PASS.

| Scenario | Primo esito | Secondo esito | Esito scheda | Esito atteso | Ri-validazione scheda finale | Prima versione ri-validata | Scostamento e decisione |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | PASS | – | PARZIALE | PARZIALE | PASS | – | no |
| 02 | PASS | – | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | – | no |
| 03 | PASS | – | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | – | no |
| 04 | PASS | – | PARZIALE | PARZIALE | PASS | – | no |
| 05 | PASS | – | BLOCCATO_DA_DATI | PARZIALE | PASS | – | sì: scheda BLOCCATO_DA_DATI per un messaggio che non nominava l'avviso. Tema 12: il messaggio ora nomina l'avviso, come negli altri casi; atteso invariato. |
| 06 | PASS | – | BLOCCATO_DA_DATI | PARZIALE | PASS | – | sì: come 05; il messaggio ora dichiara anche il fatto da cui parte la bozza (Tema 12). |
| 07 | PASS | – | BLOCCATO_DA_DATI | PARZIALE | PASS | – | sì: come 06. |
| 08 | PASS | – | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | – | no |
| 09 | FAIL | PASS | BLOCCATO_DA_DATI | PARZIALE | PASS | FAIL (Tema 4) | sì: Tema 3 (titolo letto in testa all'avviso) e Tema 4: la prima versione citava gli articoli nella nota di una fonte; la regola resta (i punti vanno nei campi di fonte), ora scritta in SKILL e modello, quindi la prima versione fallisce ancora. Messaggio corretto come 06 (Tema 12): l'atteso PARZIALE non era raggiungibile. |
| 10 | PASS | – | COMPLETO | COMPLETO | PASS | – | no |

Temi corretti che spiegano un FAIL o uno scostamento di questa skill: Tema 3, Tema 4, Tema 12. Elenco dei temi (le regole sono scritte nelle SKILL e nei modelli di tutte le skill interessate e controllate dai validatori):

- Tema 1: nome del tema rifiutato ammesso nei motivi di `refused` e `not_covered`, anche in elenco (mai un valore né una formula).
- Tema 2: lo stesso nome del tema ammesso in `outcome_reason`.
- Tema 3: titolo, intestazione o frontespizio valgono come punto solo per il dato che identifica la misura, l'atto o l'operazione.
- Tema 4: punti del documento («articolo 1», «punto 4.3») solo nei campi di fonte; nelle note una formula neutra (regola mantenuta, ora scritta in SKILL e modello).
- Tema 5: internazionalizzazione: «finanziamento concesso/approvato» rifiutato solo se detto del caso dell'impresa, non nella descrizione neutra di una condizione.
- Tema 6: durate e importi ammessi dentro la citazione dell'utente nella nota di un dato DICHIARATO.
- Tema 7: domande: verbi di perimetro («preparare», «elencare»…) e domande che chiedono il documento («fornire», «inviare la copia», «estratti»…).
- Tema 8: voce NON_APPLICABILE letta nel testo incollato: `examined` true con testo e punto letti.
- Tema 9: esecuzione: spesa o pagamento dichiarati senza importo restano MANCANTE, con `importo`, `numero` e `unita` null.
- Tema 10: forma unica di una riga in CONFLITTO_FONTI.
- Tema 11: data della nota DICHIARATO = data della conversazione.
- Tema 12: casi di prova corretti e regole sui punti aperti (soggetto in richieste di soli pareri, «tutti»/«qualsiasi», sintesi leggibile e regole proprie della skill).

Altri punti segnalati dall'agente e decisione:

- Data della nota DICHIARATO senza data nel messaggio: Tema 11, si usa la data della conversazione, come ha fatto l'agente.
- `soggetto` in una richiesta di soli pareri o con l'imperativo («scrivimi», «organizzaci»): Tema 12, «organizzazione dell'utente» DICHIARATO; messaggio impersonale: MANCANTE.
- Misura identificata solo dal titolo letto (09): Tema 3.
- Categoria `allegati_e_rettifiche` esclusa dall'utente: NON_APPLICABILE con nota che cita il messaggio (regola invariata); il messaggio 09 è stato riscritto (Tema 12).
- Impegno dichiarato dall'utente per la propria organizzazione: fatto DICHIARATO, come fatto dall'agente; nessuna modifica.
- Domanda sui fatti e domanda sul preventivo citato (06): ammesse entrambe entro le 3 domande; nessuna modifica.
- Richiesta su «tutti» o «qualsiasi»: Tema 12, MANCANTE (non DA_CONFERMARE).
- Sintesi leggibile non prodotta (la prova chiedeva solo il JSON): Tema 12, la SKILL dice che è testo di risposta e non è validata.
