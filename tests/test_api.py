import tempfile
import unittest
from pathlib import Path

from daily_diet import create_app
from daily_diet.extensions import db
from daily_diet.models import User


class DailyDietTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({'TESTING': True, 'SECRET_KEY': 'test-only',
                               'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:'})
        self.client = self.app.test_client()
        self.data = {'name': 'Almoço', 'description': 'Arroz, feijão e salada',
                     'date_time': '2026-12-04T12:30:00', 'is_on_diet': True}

    def register(self, client=None, email='teste@example.com'):
        client = client or self.client
        return client.post('/auth/register', json={'name': 'Pessoa Teste',
                           'email': email, 'password': 'senha-teste-123'})

    def login(self, client=None, email='teste@example.com'):
        client = client or self.client
        return client.post('/auth/login', json={'email': email, 'password': 'senha-teste-123'})

    def authenticate(self):
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.login().status_code, 200)

    def create_meal(self):
        response = self.client.post('/meals', json=self.data)
        self.assertEqual(response.status_code, 201)
        return response.get_json()['id']

    def test_home(self):
        self.assertEqual(self.client.get('/').get_json()['status'], 'online')

    def test_authentication(self):
        self.assertEqual(self.register().status_code, 201)
        with self.app.app_context():
            user = db.session.scalar(db.select(User))
            self.assertNotEqual(user.password_hash, 'senha-teste-123')
        self.assertEqual(self.register().status_code, 409)
        self.assertEqual(self.client.post('/auth/login', json={'email': 'teste@example.com',
                         'password': 'errada'}).status_code, 401)
        self.assertEqual(self.login().status_code, 200)
        self.assertEqual(self.client.get('/auth/me').status_code, 200)
        self.assertEqual(self.client.post('/auth/logout').status_code, 200)
        self.assertEqual(self.client.get('/meals').status_code, 401)

    def test_requires_login(self):
        for method, path in [('GET', '/meals'), ('POST', '/meals'), ('GET', '/meals/1'),
                             ('PUT', '/meals/1'), ('DELETE', '/meals/1')]:
            self.assertEqual(self.client.open(path, method=method).status_code, 401)

    def test_create_and_list(self):
        self.authenticate()
        self.assertEqual(self.client.get('/meals').get_json(), [])
        meal_id = self.create_meal()
        meals = self.client.get('/meals').get_json()
        self.assertEqual(len(meals), 1)
        self.assertEqual(meals[0]['id'], meal_id)
        self.assertTrue(meals[0]['is_on_diet'])

    def test_get_and_update_all_fields(self):
        self.authenticate()
        meal_id = self.create_meal()
        path = f'/meals/{meal_id}'
        self.assertEqual(self.client.get(path).get_json()['name'], 'Almoço')
        edited = {'name': 'Jantar', 'description': 'Pizza',
                  'date_time': '2026-12-04T20:00:00', 'is_on_diet': False}
        response = self.client.put(path, json=edited)
        self.assertEqual(response.status_code, 200)
        for field, value in edited.items():
            self.assertEqual(response.get_json()[field], value)
            self.assertEqual(self.client.get(path).get_json()[field], value)

    def test_delete(self):
        self.authenticate()
        path = f'/meals/{self.create_meal()}'
        self.assertEqual(self.client.delete(path).status_code, 204)
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.get('/meals').get_json(), [])

    def test_validation(self):
        self.authenticate()
        for invalid in [{}, {**self.data, 'name': ''}, {**self.data, 'description': ''},
                        {**self.data, 'date_time': '2026-02-30T12:00:00'},
                        {**self.data, 'is_on_diet': 'true'}, {**self.data, 'user_id': 2}]:
            self.assertEqual(self.client.post('/meals', json=invalid).status_code, 400)
        self.assertEqual(self.client.post('/meals', data='{', content_type='application/json').status_code, 400)
        self.assertEqual(self.client.get('/meals').get_json(), [])
        path = f'/meals/{self.create_meal()}'
        self.assertEqual(self.client.put(path, json={**self.data, 'name': 'Outro', 'is_on_diet': 1}).status_code, 400)
        self.assertEqual(self.client.get(path).get_json()['name'], 'Almoço')

    def test_missing_id(self):
        self.authenticate()
        for method in ['GET', 'PUT', 'DELETE']:
            self.assertEqual(self.client.open('/meals/999', method=method, json=self.data).status_code, 404)

    def test_user_isolation(self):
        self.authenticate()
        meal_id = self.create_meal()
        other = self.app.test_client()
        self.assertEqual(self.register(other, 'outro@example.com').status_code, 201)
        self.assertEqual(self.login(other, 'outro@example.com').status_code, 200)
        self.assertEqual(other.get('/meals').get_json(), [])
        for method in ['GET', 'PUT', 'DELETE']:
            self.assertEqual(other.open(f'/meals/{meal_id}', method=method, json=self.data).status_code, 404)
        self.assertEqual(self.client.get(f'/meals/{meal_id}').status_code, 200)

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            uri = 'sqlite:///' + (Path(folder) / 'test.db').as_posix()
            config = {'TESTING': True, 'SECRET_KEY': 'test-only', 'SQLALCHEMY_DATABASE_URI': uri}
            first_app = create_app(config)
            first = first_app.test_client()
            self.assertEqual(self.register(first).status_code, 201)
            self.assertEqual(self.login(first).status_code, 200)
            self.assertEqual(first.post('/meals', json=self.data).status_code, 201)
            with first_app.app_context():
                db.engine.dispose()
            second_app = create_app(config)
            second = second_app.test_client()
            self.assertEqual(self.login(second).status_code, 200)
            self.assertEqual(second.get('/meals').get_json()[0]['name'], 'Almoço')
            with second_app.app_context():
                db.engine.dispose()


if __name__ == '__main__':
    unittest.main()
