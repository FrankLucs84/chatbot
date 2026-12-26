"""Adapted from the Streamlit chatbot template for Mneme."""
import streamlit as st
from openai import OpenAI, OpenAIError

from memory import Memory, answer, extract

st.set_page_config(page_title="Mneme · Memoria di progetto", page_icon="◈", layout="wide")
state = st.session_state
state.setdefault("brain", Memory())
state.setdefault("history", [])
state.setdefault("hits", [])
state.setdefault("version", 0)
brain = state.brain


def reset(replacement=None):
    if replacement is not None:
        state.brain = replacement
    state.history = []
    state.hits = []
    state.version += 1
    st.rerun()


with st.sidebar:
    st.title("◈ Mneme")
    st.caption("ASSISTENTE DI PROGETTO")
    cloud = st.toggle("Usa OpenAI")
    key = ""
    if cloud:
        st.warning("Invia domanda, note da indicizzare e fino a 4 messaggi a OpenAI. Possibili costi API.")
        key = st.text_input("Chiave API personale", type="password")
    automatic = st.toggle("Impara dalle frasi", value=True)
    st.caption("Salvo anche frasi come «Il budget è 8.000 €». Il formato tema: valore salva sempre.")
    if st.button("＋ Nuova chat", use_container_width=True):
        reset()
    if st.button("Carica esempio Atlas", disabled=bool(brain.notes), use_container_width=True):
        reset(Memory({"scadenza atlas": "15 maggio", "responsabile atlas": "Elena",
                      "budget atlas": "42.000 €"}))
    st.divider()
    st.caption("ARCHIVIO PERSONALE")
    st.download_button("Esporta note", brain.dump(), "mneme.json", "application/json")
    archive = st.file_uploader("Ripristina in una memoria vuota", type="json", key=f"load{state.version}")
    if archive and st.button("Importa", disabled=bool(brain.notes)):
        try:
            reset(Memory.restore(archive.getvalue()))
        except (ValueError, RecursionError):
            st.error("Archivio non valido.")
    if st.checkbox("Confermo la cancellazione", key=f"clear{state.version}"):
        if st.button("Cancella note e chat"):
            reset(Memory())

chat, panel = st.columns([1.7, 1], gap="large")
with panel:
    st.subheader(f"Memoria · {len(brain.notes)}/50")
    st.caption("Le modifiche manuali aprono una nuova chat.")
    for i, (topic, value) in enumerate(reversed(brain.notes.items())):
        with st.container(border=True):
            st.text(topic.upper())
            st.text(value)
            with st.expander("Gestisci"):
                uid = f"{state.version}-{i}"
                updated = st.text_area("Valore", value, key="v"+uid, max_chars=1500)
                left, right = st.columns(2)
                if left.button("Aggiorna", key="u"+uid, disabled=not updated.strip()):
                    brain.put(topic, updated)
                    reset()
                if right.button("Elimina", key="d"+uid):
                    brain.forget(topic)
                    reset()
    if state.hits:
        st.subheader("Fonti dell’ultima risposta")
        for score, note in state.hits:
            st.text(note)
            st.progress(min(1., score), text=f"Similarità coseno · {score:.2f}")

with chat:
    st.caption("OPENAI   /   EMBEDDING + LLM" if cloud else "LOCALE   /   RICERCA TF-IDF")
    st.title("Il filo del progetto")
    st.write("Riparti dalle decisioni già prese, anche in una nuova chat.")
    if not state.history:
        st.info("Prova «Scadenza Atlas: 15 maggio», poi chiedi «Quando è il rilascio di Atlas?»")
    for role, message in state.history:
        with st.chat_message(role):
            st.text(message)
    prompt = st.chat_input("Scrivi un aggiornamento o fai una domanda…", max_chars=1500,
                           disabled=cloud and not key.strip())
    st.caption("Memoria di sessione · Esporta le note prima di ricaricare la pagina.")
    if prompt and prompt.strip():
        note = extract(prompt, automatic)
        state.hits = []
        if note:
            try:
                changed = note[0] in brain.notes
                brain.put(*note)
                if changed:
                    state.history = []
                state.version += 1
                reply = ("Aggiornato" if changed else "Memorizzato") + f" · {note[0]} → {note[1]}"
            except ValueError as error:
                reply = str(error)
        else:
            try:
                client = OpenAI(api_key=key.strip(), timeout=25, max_retries=1) if cloud else None
                with st.spinner("Cerco nelle conversazioni…"):
                    state.hits = brain.search(prompt, client)
                    reply = answer(prompt, state.hits, state.history, client)
            except OpenAIError:
                st.error("Servizio non disponibile. Verifica chiave, credito e connessione.")
                st.stop()
        state.history = (state.history + [("user", prompt), ("assistant", reply)])[-12:]
        st.rerun()
