import unittest
from sqlalchemy import create_engine
from unittest.mock import patch
from pydantic import ValidationError
from app import database, migrations
from app.routers.workspace import get_preferences, update_preferences
from app.schemas import InterfacePreferencesInput


class PreferencesTests(unittest.TestCase):
    def test_layout_choices_are_persisted_and_old_preferences_get_defaults(self):
        saved=InterfacePreferencesInput(navGroups={'Trabalho':False},favorites=['Tarefas'],cardFields={'due':False},cardMode='compact',density='compact',dashboardHidden=['Atrasadas'],dashboardOrder=['Concluídas','Projetos ativos'])
        update_preferences(saved)
        migrations.migrate(self.engine)
        self.assertEqual(get_preferences(),saved)
        self.assertEqual(InterfacePreferencesInput(page='Tarefas').density,'comfortable')
        self.assertEqual(InterfacePreferencesInput().visualStyle,'tech')
        self.assertEqual(InterfacePreferencesInput(visualStyle='classic').visualStyle,'classic')
        for values in ({'cardMode':'other'},{'density':'other'},{'visualStyle':'neon'},{'favorites':['x']*15}):
            with self.assertRaises(ValidationError):InterfacePreferencesInput(**values)
    def setUp(self):
        self.engine = create_engine('sqlite:///:memory:')
        migrations.migrate(self.engine)
        self.patch = patch.object(database, 'engine', self.engine)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.engine.dispose()

    def test_defaults_and_saved_preferences_survive_startup(self):
        self.assertEqual(get_preferences().page, 'Projetos')
        saved = InterfacePreferencesInput(page='Tarefas', collapsed=True, project='7', calendarView='week', sections={'Checklist': False})
        update_preferences(saved)
        migrations.migrate(self.engine)
        self.assertEqual(get_preferences(), saved)

    def test_invalid_preferences_are_rejected(self):
        for data in ({'page': 'Unknown'}, {'calendarView': 'day'}, {'query': 'x' * 201}, {'sections': {str(n): True for n in range(31)}}):
            with self.subTest(data=data), self.assertRaises(ValidationError):
                InterfacePreferencesInput(**data)

    def test_saved_filters_persist_with_conditions(self):
        saved=InterfacePreferencesInput(savedFilters=[{'id':'a','name':'Atrasadas','specialFilter':'overdue','priority':'high'}])
        update_preferences(saved)
        migrations.migrate(self.engine)
        self.assertEqual(get_preferences().savedFilters,saved.savedFilters)
        with self.assertRaises(ValidationError):
            InterfacePreferencesInput(savedFilters=[{'id':'a','name':'Teste','specialFilter':'invalid'}])

class ReleaseNotePreferencesTest(unittest.TestCase):
    def test_today_page_and_release_note_markers_are_saved(self):
        saved = InterfacePreferencesInput(page='Hoje', lastSeenVersion='1.13.0', dismissedUpdate='1.14.0')
        self.assertEqual((saved.page, saved.lastSeenVersion, saved.dismissedUpdate), ('Hoje', '1.13.0', '1.14.0'))
        for values in ({'lastSeenVersion': 'v1'}, {'dismissedUpdate': '1.2'}):
            with self.assertRaises(ValueError):
                InterfacePreferencesInput(**values)

