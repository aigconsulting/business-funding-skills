# Modello di scheda: regola di calcolo

Tutte le chiavi sono obbligatorie; ciò che non serve è `""` o `[]`.

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `misura` | Nome ufficiale dell'agevolazione |
| `outcome` | `COMPLETO`, `BLOCCATO_DA_FONTI`, `BLOCCATO_DA_DATI` |
| `outcome_reason` | Che cosa manca, in una frase; vuoto se COMPLETO |
| `caso` | Caso a cui si riferisce il calcolo (tipo di investimento, dimensione, territorio), massimo 200 caratteri |
| `beneficio` | Che cosa rappresenta il risultato: «contributo totale», «credito d'imposta», «maggiorazione del costo deducibile» |
| `regola` | La regola in una frase semplice, massimo 300 caratteri |
| `valori[]` | `nome`, `etichetta`, `valore`, `unita`, `origine`, `fonte`, `citazione` |
| `limiti[]` | `etichetta`, `formula` (un confronto, vero se il limite è rispettato) |
| `passaggi[]` | `nome`, `etichetta`, `formula`; l'ultimo è l'importo dell'agevolazione |
| `questions[]` | Dati dell'impresa da chiedere, massimo 3 |

## `valori[]`
- `nome`: minuscolo, senza accenti né spazi (`spesa`, `rate_anno`), unico anche rispetto ai passaggi.
- `valore`: il numero come è scritto. Per il 5% è `5` con `unita` `"%"`: nelle formule vale 0,05. Per 2,5 milioni di euro è `2500000` con `unita` `"€"`. Altrimenti `unita` è il nome dell'unità (`"anni"`, `"rate all'anno"`).
- `origine`:
  - `fonte`: tutto ciò che stabilisce la regola. `fonte` è l'identificativo del testo (`S1`) e `citazione` la frase copiata alla lettera che contiene il valore, da 12 a 250 caratteri, senza omissioni;
  - `impresa`: dato presente nelle parole dell'impresa;
  - `ipotesi`: importo in euro presente soltanto nel piano in preparazione.
  Con `impresa` e `ipotesi`, `fonte` e `citazione` sono vuoti.

## Formule
Nomi dei valori e dei passaggi già scritti, `+ - * / ^`, confronti `< <= > >= = <>`, parentesi, argomenti separati da virgola e le funzioni `SUM`, `MIN`, `MAX`, `ABS`, `IF`, `AND`, `OR`, `NOT`, `PMT`, `IPMT`, `PPMT`. Gli unici numeri ammessi sono 0, 1 e 12: ogni altro numero è un valore con la sua citazione. Nessun arrotondamento.

## Forme ricorrenti
Mostrano come si scrive un calcolo, non la regola di una misura: quale forma vale lo dice la fonte.

- **Percentuale con massimale.** `contributo = MIN(spesa*aliquota,massimale)`.
- **Scaglioni.** Un passaggio per la parte di spesa di ogni scaglione: `parte_1 = MIN(spesa,soglia_1)`, `parte_2 = MAX(0,MIN(spesa,soglia_2)-soglia_1)`; poi `importo = parte_1*aliquota_1+parte_2*aliquota_2`. Una spesa oltre l'ultima soglia resta fuori dal calcolo solo se lo dice la fonte.
- **Interessi di un piano a rate costanti posticipate.** `rata = PMT(tasso/rate_anno,anni*rate_anno,-capitale)`; `interessi = rata*anni*rate_anno-capitale`.
- **Differenza fra due tassi.** Gli interessi dei due piani, uno per passaggio, e la loro differenza.
- **Rimborso in un'unica soluzione alla scadenza.** `interessi = capitale*tasso*anni`, solo se la fonte lo dice.
- **Importo fisso per unità.** `contributo = MIN(unita*importo_unitario,massimale)`.
