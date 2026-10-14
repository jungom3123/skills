import unittest
from tests.support import brief
from workflow.runtime.brief import normalize_brief
from workflow.runtime.validation import validate_submission, ValidationError


class ContractTests(unittest.TestCase):
    def test_four_inputs_normalize_and_isolate_books(self):
        a, b = normalize_brief(brief()), normalize_brief(brief())
        self.assertNotEqual(a['book_id'], b['book_id'])
        self.assertEqual(a['language'], 'ko')
        self.assertEqual(a['input_artifact_refs'], [])
        self.assertEqual(a['length']['tolerance_ratio'], .1)
        self.assertIn('book_type', a['decisions'])

    def test_invalid_length_and_empty_input_are_rejected(self):
        for value in (True, 0, -1, float('nan'), '10'):
            data = brief(); data['length']['value'] = value
            with self.subTest(value=value), self.assertRaises(ValidationError):
                normalize_brief(data)
        data = brief(); data['audience'] = ' '
        with self.assertRaises(ValidationError): normalize_brief(data)
        data = brief(); data['length']['unit'] = 'paragraphs'
        with self.assertRaises(ValidationError): normalize_brief(data)

    def test_explicit_fiction_and_no_inherited_content(self):
        data = brief(); data['book_type'] = 'fiction'; data['book_id'] = '../../evil'
        with self.assertRaises(ValidationError): normalize_brief(data)
        del data['book_id']
        self.assertEqual(normalize_brief(data)['book_type'], 'fiction')

    def test_partial_example_is_not_a_submission(self):
        with self.assertRaises(ValidationError):
            validate_submission({'submission_id':'S-1', 'files':[]})
