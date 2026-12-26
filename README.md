![Mneme • La memoria delle decisioni di progetto](mneme.svg)

# Mneme · Chatbot con memoria conversazionale

Il rilascio di Atlas slitta di un mese. Alla riunione successiva chiedi «Quando è il rilascio di Atlas?». Mneme recupera la data aggiornata e mostra la nota da cui proviene, anche se hai aperto una nuova chat nella stessa sessione.

**[Prova guidata](#prova-guidata) · [Motore di memoria](memory.py) · [Interfaccia](streamlit_app.py) · [Test](test_memory.py)**

## Prova guidata

Usa Python 3.11 o 3.12. La modalità predefinita funziona senza chiave API.

```bash
git clone https://github.com/FrankLucs84/chatbot.git
cd chatbot
python -m venv .venv
```

Attiva l'ambiente con `.venv\Scripts\Activate.ps1` in PowerShell oppure `source .venv/bin/activate` su macOS e Linux.

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py --server.address 127.0.0.1
```

Apri [localhost:8501](http://localhost:8501) e seleziona **Carica esempio Atlas**. I dati sono fittizi.

| Passaggio | Cosa provare | Risultato atteso in locale |
| --- | --- | --- |
| 1 | Quando è il rilascio di Atlas? | La nota sulla scadenza riporta il 15 maggio. |
| 2 | La scadenza Atlas è il 20 giugno | La stessa voce cambia valore. La vecchia chat viene azzerata. |
| 3 | Premi **Nuova chat** e ripeti la domanda | Il richiamo restituisce il 20 giugno. |
| 4 | Chiedi «Chi coordina Atlas?» | Il dizionario associa “coordina” a “responsabile” e recupera Elena. |
| 5 | Elimina la nota del responsabile | La voce sparisce dalla memoria e dall'indice. |

## Cosa impara

Ogni aggiornamento modifica la conoscenza disponibile per le risposte successive. Il modello linguistico mantiene i suoi pesi. L'applicazione aggiorna un archivio di fatti e usa il recupero semantico per costruire il contesto della risposta (*Retrieval-Augmented Generation*, RAG).

```mermaid
flowchart TD
    A[Messaggio utente] --> B{Nota riconosciuta?}
    B -->|Sì| C[Inserisci o correggi il fatto]
    C --> D[Memoria di sessione]
    B -->|No| E[Ricerca per similarità]
    D --> E
    E --> F[Massimo tre note pertinenti]
    F --> G[Consultazione locale]
    F --> H[Risposta generativa OpenAI]
```

| Funzione | Locale | OpenAI facoltativo |
| --- | --- | --- |
| Indice | TF-IDF ricalcolato sulle note, con sinonimi italiani di progetto | Embedding `text-embedding-3-small` delle note nuove o corrette alla prima ricerca utile |
| Risposta | Mostra direttamente le note recuperate | `gpt-4.1-mini` sintetizza note, domanda e fino a quattro messaggi recenti |
| Esempio | «Qual è il budget Atlas?» | «Prepara un SAL con le informazioni disponibili e indica cosa manca» |

Il pannello **Fonti** mostra le note recuperate e la similarità coseno. Il punteggio misura affinità testuale, non affidabilità. Le soglie sono sperimentali. Una domanda sul progetto può richiamare note relative ad altri aspetti dello stesso progetto.

### Controllo della memoria

- **Scrittura esplicita** — Usa `Scadenza Atlas: 20 giugno`. Riutilizza la stessa etichetta per correggere un dato. Etichette diverse restano separate.
- **Apprendimento automatico** — Regole italiane riconoscono alcune frasi dichiarative, come «Il budget Atlas è 42.000 €». Disattiva **Impara dalle frasi** per usare solo la scrittura esplicita. Termina le domande con `?` per evitare salvataggi accidentali.
- **Revisione** — Controlla le note in **Gestisci**. Solo i messaggi dell'utente possono produrre note automatiche. Il riconoscimento può sbagliare e non risolve conflitti tra etichette diverse.
- **Continuità** — Nuova chat conserva fino a 50 note. Ricaricando la pagina puoi perdere la sessione. Esporta il JSON prima di uscire e importalo in una memoria vuota. Il file contiene solo le note in chiaro, senza chat, vettori o credenziali.

## Dati e limiti

Per la generazione attiva **Usa OpenAI** e inserisci una chiave API personale. La prima ricerca può inviare tutte le note per calcolarne i vettori, incluse quelle importate. Anche i messaggi recenti scritti in modalità locale possono entrare nel contesto. Apri una nuova chat prima del cambio per escluderli. Le richieste API possono comportare costi.

Il prototipo è pensato per esecuzione personale su localhost. Se ospitato su un server, anche la modalità locale elabora i dati su quel server. Non caricare segreti o dati riservati. La cancellazione nella sessione non rimuove copie esportate o informazioni già trasmesse a servizi esterni. Prima di un uso aziendale servono autenticazione, controlli di accesso, gestione della conservazione e valutazione delle risposte su casi reali.

## Verifica

```bash
python -m unittest -v
```

La suite copre estrazione, ordinamento, isolamento delle memorie, import/export, aggiornamento dei vettori e un flusso Streamlit completo. Il client OpenAI è simulato nei test. Per valutare la qualità semantica servono prove con API reali.

Derivato dal template chatbot Streamlit. Interfaccia e logica conversazionale rielaborate per Mneme. [Licenza Apache 2.0](LICENSE).
