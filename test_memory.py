import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from streamlit.testing.v1 import AppTest
from memory import Memory, extract, answer


class Tests(unittest.TestCase):
    def test_capture(self):
        self.assertEqual(extract("La scadenza Atlas è il 15 maggio", True),
                         ("scadenza atlas", "il 15 maggio"))
        self.assertIsNone(extract("Qual è la scadenza?", True))
        self.assertIsNone(extract("Il budget è zero", False))
        self.assertEqual(extract("Budget: zero", False), ("budget", "zero"))

    def test_ranking(self):
        m = Memory({"scadenza atlas": "15 maggio", "budget atlas": "100 euro"})
        self.assertIn("15 maggio", m.search("Rilascio Atlas?")[0][1])
        self.assertFalse(m.search("Meteo?"))

    def test_archive(self):
        m = Memory({"team": "Napoli"})
        self.assertEqual(Memory.restore(m.dump()).notes, m.notes)
        for raw in ["[]", '{"a": 2}', '{"a": ""}']:
            with self.assertRaises(ValueError):
                Memory.restore(raw)

    def test_isolation(self):
        a, b = Memory(), Memory()
        a.put("team", "Napoli")
        self.assertFalse(b.notes)
        a.forget("team")
        self.assertFalse(a.search("team"))

    def test_cloud_cache(self):
        api = Mock()
        def embed(model, input):
            return SimpleNamespace(data=[SimpleNamespace(index=i, embedding=[1., 0.])
                                         for i in range(len(input))])
        api.embeddings.create.side_effect = embed
        m = Memory({"data": "ieri"})
        m.search("quando?", api)
        m.search("quando?", api)
        self.assertEqual(api.embeddings.create.call_args.kwargs["input"], ["quando?"])
        m.put("data", "oggi")
        self.assertFalse(m.vectors)
        hits = m.search("quando?", api)
        self.assertEqual(hits, [(1., "data: oggi")])
        api.responses.create.return_value.output_text = "oggi"
        self.assertEqual(answer("quando?", hits, [], api), "oggi")
        self.assertFalse(api.responses.create.call_args.kwargs["store"])

    def test_chat(self):
        ui = AppTest.from_file("streamlit_app.py", default_timeout=20).run()
        ui.chat_input[0].set_value("Scadenza Atlas: 15 maggio").run()
        ui.chat_input[0].set_value("Scadenza Atlas: 20 giugno").run()
        next(b for b in ui.button if "Nuova chat" in b.label).click().run()
        self.assertFalse(ui.session_state["history"])
        ui.chat_input[0].set_value("Quando è il rilascio di Atlas?").run()
        self.assertIn("20 giugno", ui.session_state["history"][-1][1])
        self.assertNotIn("maggio", str(ui.session_state["hits"]))
        next(b for b in ui.button if b.label == "Elimina").click().run()
        self.assertFalse(ui.session_state["brain"].notes)
        self.assertFalse(ui.exception)
