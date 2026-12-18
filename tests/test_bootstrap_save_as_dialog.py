"""The staged-package Save As gate must match a real same-language refusal."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from gui_save_as_protection import refusal_button, refusal_templates


ITALIAN_TITLE = 'ru_notepad · operazione non completata'
ITALIAN_BODY = ('Impossibile completare l’operazione.\n\n'
                'Il file è già aperto in un’altra scheda. Chiudi quella scheda o scegli un altro file.')


class SaveAsDialog(unittest.TestCase):
    def test_observed_italian_template_and_cancel_id_ok(self):
        self.assertEqual(refusal_button(ITALIAN_TITLE, [
            {'class': 'Button', 'id': 2, 'text': 'OK', 'hwnd': 34},
            {'class': 'Static', 'text': ''},
            {'class': 'Static', 'text': ITALIAN_BODY},
        ]), ('it', 34))

    def test_same_locale_required_for_all_seven_titles(self):
        observed = set()
        for title, (code, body) in refusal_templates().items():
            observed.add(code)
            for button_id in (1, 2):
                with self.subTest(code=code, button_id=button_id):
                    button = {'class': 'Button', 'id': button_id, 'text': '&OK', 'hwnd': 34}
                    label = {'class': 'Static', 'text': body.replace('\n', '\r\n')}
                    self.assertEqual(refusal_button(title, [label, button]), (code, 34))
                    for other_title in refusal_templates():
                        if other_title != title:
                            self.assertIsNone(refusal_button(other_title, [label, button]))
        self.assertEqual(observed, {'en', 'zh-CN', 'ja', 'ko', 'es', 'ru', 'it'})

    def test_unrelated_messages_and_wrong_buttons_not_clicked(self):
        button = {'class': 'Button', 'id': 2, 'text': 'OK', 'hwnd': 34}
        label = {'class': 'Static', 'text': ITALIAN_BODY}
        for nodes in ([label], [label, button, button], [label, {**button, 'id': 6}],
                      [label, {**button, 'text': 'Cancel'}], [{**label, 'text': 'Other error'}, button]):
            self.assertIsNone(refusal_button(ITALIAN_TITLE, nodes))
        self.assertIsNone(refusal_button('Confirm Save As', [label, button]))
