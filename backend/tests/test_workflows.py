import io
import tempfile
import unittest
import wave
from datetime import datetime
from unittest.mock import patch

from app import create_app, db
from app.api import audio_separate
from app.models import Category, Item, User, UserRating
from app.services.recommend_service import RecommendationService
from flask_jwt_extended import create_access_token


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.uploads = tempfile.TemporaryDirectory()
        self.addCleanup(self.uploads.cleanup)
        self.app.config['UPLOAD_FOLDER'] = self.uploads.name
        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)
        db.create_all()
        self.client = self.app.test_client()
        self.user = User(username='tester', email='test@example.com', role='user')
        self.user.set_password('local-test-credential')
        self.category = Category(name='Jazz')
        db.session.add_all([self.user, self.category])
        db.session.commit()

    def token(self, role='user'):
        access = create_access_token(identity=str(self.user.id), additional_claims={'role': role})
        return {'Authorization': f'Bearer {access}'}

    def test_login_and_refresh(self):
        login = self.client.post('/api/auth/login', json={
            'username': 'tester', 'password': 'local-test-credential',
        })
        self.assertEqual(login.status_code, 200, login.get_json())
        tokens = login.get_json()
        expired = self.client.get('/api/recommend/personalized', headers={'Authorization': 'Bearer invalid'})
        self.assertEqual(expired.status_code, 401)
        result = self.client.post('/api/auth/refresh', headers={
            'Authorization': 'Bearer ' + tokens['refresh_token'],
        })
        self.assertEqual(result.status_code, 200, result.get_json())
        status = self.client.get('/api/auth/test', headers={
            'Authorization': 'Bearer ' + result.get_json()['access_token'],
        })
        self.assertEqual(status.status_code, 200)

    def test_recommendation_pagination_and_similar_items(self):
        items = [Item(name=f'Track {index}', category=self.category) for index in range(6)]
        db.session.add_all(items)
        db.session.commit()
        cold = self.client.get('/api/recommend/personalized?page=3&per_page=2', headers=self.token())
        self.assertEqual(cold.status_code, 200, cold.get_json())
        self.assertEqual(cold.get_json()['total'], 6)
        self.assertEqual(len(cold.get_json()['recommendations']), 2)

        other = User(username='listener', email='listener@example.com')
        other.set_password('local-test-credential')
        db.session.add(other)
        db.session.commit()
        db.session.add(UserRating(user_id=self.user.id, item_id=items[0].id, rating=5))
        db.session.add_all(UserRating(user_id=other.id, item_id=item.id, rating=4) for item in items)
        db.session.commit()

        warm = self.client.get('/api/recommend/personalized?page=3&per_page=2', headers=self.token())
        self.assertEqual(warm.status_code, 200, warm.get_json())
        self.assertEqual(warm.get_json()['total'], 6)
        self.assertEqual(len(warm.get_json()['recommendations']), 2)
        self.assertEqual(len(RecommendationService.find_similar_items(items[0].id)), 5)

    def test_local_media_upload(self):
        uploaded = self.client.post('/api/admin/upload', data={
            'file': (io.BytesIO(b'123456'), 'track.wav'),
        }, headers=self.token('admin'))
        self.assertEqual(uploaded.status_code, 200, uploaded.get_json())
        served = self.client.get(uploaded.get_json()['url'], headers={'Range': 'bytes=1-3'})
        self.assertEqual(served.status_code, 206)
        self.assertEqual(served.data, b'234')
        served.close()

    def test_catalog_literal_search_and_stable_pagination(self):
        timestamp = datetime(2026, 1, 1)
        items = [
            Item(name=name, category=self.category, created_at=timestamp)
            for name in ('100% Jazz', '100X Jazz', 'Track_A', 'TrackBA')
        ]
        db.session.add_all(items)
        db.session.commit()

        catalog = self.client.get('/api/items', query_string={'keyword': '%', 'page': 0, 'per_page': 500})
        self.assertEqual(catalog.status_code, 200)
        data = catalog.get_json()
        self.assertEqual((data['page'], data['per_page'], data['total']), (1, 100, 1))
        self.assertEqual(data['items'][0]['category_name'], 'Jazz')
        self.assertEqual(data['items'][0]['name'], '100% Jazz')

        search = self.client.get('/api/items/search', query_string={'q': '_'})
        self.assertEqual([row['name'] for row in search.get_json()['results']], ['Track_A'])
        for page, expected in ((1, items[3]), (2, items[2])):
            response = self.client.get('/api/items', query_string={'page': page, 'per_page': 1})
            self.assertEqual(response.get_json()['items'][0]['id'], expected.id)

    def test_analyze_stereo_pcm_24_wav(self):
        data = io.BytesIO()
        left = (1 << 21).to_bytes(3, 'little', signed=True)
        right = (1 << 22).to_bytes(3, 'little', signed=True)
        with wave.open(data, 'wb') as audio:
            audio.setparams((2, 3, 8000, 0, 'NONE', 'not compressed'))
            audio.writeframes((left + right) * 8000)
        data.seek(0)
        result = self.client.post('/api/audio-analyzer/upload', data={'file': (data, '测试.wav')})
        self.assertEqual(result.status_code, 200, result.get_json())
        payload = result.get_json()
        self.assertTrue(payload['success'], payload.get('message'))
        self.assertEqual((payload['channels'], payload['sample_rate'], payload['duration']), (2, 8000, 1.0))
        self.assertEqual(len(payload['wave_data']), 2048)
        self.assertAlmostEqual(payload['wave_data'][0], 1536)
        self.assertEqual(len(payload['spec_data']), 2048)
        self.assertTrue(all(value == 0 for value in payload['spec_data']))

    def test_unreadable_audio_returns_an_error(self):
        result = self.client.post('/api/audio-analyzer/upload', data={
            'file': (io.BytesIO(b'invalid audio'), 'track.wav'),
        })
        self.assertFalse(result.get_json()['success'])
        self.assertEqual(result.get_json()['wave_data'], [])

    def test_separation_keeps_each_upload_and_result_separate(self):
        self.addCleanup(audio_separate.jobs.clear)
        self.assertEqual(self.client.post('/api/audio-separate/upload', data={
            'audio': (io.BytesIO(b'bad'), 'music.mp3.txt'),
        }).status_code, 400)
        ids = []
        for client in (self.client, self.app.test_client()):
            result = client.post('/api/audio-separate/upload', data={
                'audio': (io.BytesIO(b'music'), '测试.wav'),
            })
            self.assertEqual(result.status_code, 200)
            job_id = result.get_json()['data']['job_id']
            ids.append(job_id)
            self.addCleanup(audio_separate.shutil.rmtree, audio_separate.jobs[job_id].directory, True)
        first, second = (audio_separate.jobs[job_id] for job_id in ids)
        self.assertNotEqual(first.source, second.source)
        self.assertEqual(first.source.read_bytes(), second.source.read_bytes())

        with patch.object(audio_separate, 'Thread') as worker:
            response = self.client.post(f'/api/audio-separate/separate?job_id={first.id}')
            self.assertEqual(response.status_code, 200)
            busy = self.client.post(f'/api/audio-separate/separate?job_id={second.id}')
            self.assertEqual(busy.status_code, 409)
            worker.return_value.start.assert_called_once()

        first.output.mkdir()
        name = 'vocals.wav'
        (first.output / name).write_bytes(b'audio-files')
        first.files = [name]
        first.status = 'finished'
        links = self.client.get(f'/api/audio-separate/download?job_id={first.id}')
        self.assertEqual(links.status_code, 200, links.get_json())
        url = links.get_json()['data']['file_links'][0]
        played = self.client.get(url, headers={'Range': 'bytes=0-4'})
        self.assertEqual(played.status_code, 206)
        self.assertEqual(played.data, b'audio')
        played.close()
        self.assertEqual(self.client.get(url.replace(first.id, second.id)).status_code, 404)


if __name__ == '__main__':
    unittest.main()
