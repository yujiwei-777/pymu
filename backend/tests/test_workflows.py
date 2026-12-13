import io
import tempfile
import unittest
import wave
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from app import create_app, db
from app.models import Category, ForumPost, Item, User, UserRating
from app.services.recommend_service import RecommendationService
from app.services.separation import SeparationQueue
from flask_jwt_extended import create_access_token


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.uploads = tempfile.TemporaryDirectory()
        self.addCleanup(self.uploads.cleanup)
        self.paths = {
            'UPLOAD_FOLDER': str(Path(self.uploads.name) / 'uploads'),
            'SEPARATION_ROOT': str(Path(self.uploads.name) / 'separation'),
        }
        self.app = create_app('testing', self.paths)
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

    def test_related_tracks_prioritize_feedback_then_genre_then_popularity(self):
        genre = Category(name='Pop')
        source = Item(name='Source', category=self.category, price=20)
        same = Item(name='Same', category=self.category, price=20)
        popular = Item(name='Popular', category=genre, hot_score=90)
        match = Item(name='Match', category=genre, price=99)
        hidden = Item(name='Hidden', category=self.category, status=0)
        db.session.add_all([source, same, popular, match, hidden])
        db.session.commit()
        path = f'/api/recommend/item-based/{source.id}'
        cold = self.client.get(path).get_json()['recommendations']
        self.assertEqual([row['id'] for row in cold], [same.id, popular.id, match.id])
        self.assertTrue(all(row['similarity_score'] is None for row in cold))
        for track in (source, match, hidden):
            db.session.add(UserRating(user_id=self.user.id, item_id=track.id, rating=4))
        db.session.commit()
        rows = self.client.get(path).get_json()['recommendations']
        self.assertEqual([row['id'] for row in rows], [match.id, same.id, popular.id])
        self.assertEqual([row['recommendation_reason'] for row in rows], ['collaborative', 'genre', 'popular'])
        self.assertEqual(rows[0]['similarity_score'], 1.0)

    def test_track_interactions_and_recommendation_fallback(self):
        first = Item(name='First track', category=self.category)
        second = Item(name='Second track', category=self.category)
        db.session.add_all([first, second])
        db.session.commit()
        headers = self.token()
        path = f'/api/items/{first.id}'
        for action, undo, flag, key, weight in (
            ('like', 'unlike', 'is_liked', 'like_count', 3),
            ('collect', 'uncollect', 'is_collected', 'collect_count', 4),
        ):
            for _ in range(2):
                added = self.client.post(f'{path}/{action}', headers=headers)
                self.assertEqual(added.status_code, 200, added.get_json())
                self.assertEqual(added.get_json()[key], 1)
            self.assertTrue(self.client.get(path, headers=headers).get_json()[flag])
            self.assertEqual(RecommendationService.build_user_item_matrix()[self.user.id][first.id], weight)
            recommendations = self.client.get('/api/recommend/personalized', headers=headers).get_json()
            self.assertEqual([r['id'] for r in recommendations['recommendations']], [second.id, first.id])
            self.assertEqual(recommendations['total'], 2)
            for _ in range(2):
                removed = self.client.delete(f'{path}/{undo}', headers=headers)
                self.assertEqual(removed.status_code, 200, removed.get_json())
                self.assertEqual(removed.get_json()[key], 0)
            self.assertNotIn(first.id, RecommendationService.build_user_item_matrix()[self.user.id])

        for value in (True, '5', 0, 6, 4.5, None):
            result = self.client.post(f'{path}/rate', headers=headers, json={'rating': value})
            self.assertEqual(result.status_code, 400, result.get_json())
        for value in (2, 5, 5):
            result = self.client.post(f'{path}/rate', headers=headers, json={'rating': value})
            self.assertEqual(result.status_code, 200, result.get_json())
            self.assertEqual(result.get_json()['avg_rating'], value)
        self.assertEqual(self.client.get(path, headers=headers).get_json()['user_rating'], 5)

        self.client.post(f'{path}/collect', headers=headers)
        self.assertEqual(self.client.get('/api/user/collections', headers=headers).get_json()['total'], 1)
        first.status = 0
        db.session.commit()
        self.assertEqual(self.client.get('/api/user/collections', headers=headers).get_json()['total'], 0)
        self.assertEqual(self.client.post(f'{path}/like', headers=headers).status_code, 404)
        self.assertEqual(self.client.delete(f'{path}/uncollect', headers=headers).status_code, 200)

    def test_forum_moderation_and_interactions(self):
        endpoint = '/api/forum/posts'
        headers = self.token()

        def publish(title):
            response = self.client.post(endpoint, json={'title': title, 'content': 'A discussion'}, headers=headers)
            self.assertEqual(response.status_code, 201, response.get_json())
            return response.get_json()['post']['id']

        pinned = publish('Pinned')
        recent = publish('Recent')
        db.session.get(ForumPost, pinned).is_top = 1
        db.session.commit()
        post = f'{endpoint}/{pinned}'
        self.assertEqual(self.client.post(f'{endpoint}/{recent}/like', headers=headers).status_code, 200)
        for sort in ('latest', 'hot', 'replies'):
            response = self.client.get(endpoint, query_string={'sort': sort, 'page': 0, 'per_page': 500})
            listing = response.get_json()
            self.assertEqual((listing['page'], listing['per_page']), (1, 100))
            self.assertEqual([row['id'] for row in listing['posts']], [pinned, recent])

        self.assertEqual(self.client.post(f'{post}/like', headers=headers).status_code, 200)
        self.assertEqual(self.client.post(f'{post}/like', headers=headers).status_code, 400)
        detail = self.client.get(post, headers=headers).get_json()
        self.assertTrue(detail['is_liked'])
        self.assertEqual(detail['like_count'], 1)
        self.assertFalse(self.client.get(post).get_json()['is_liked'])

        reply = self.client.post(f'{post}/replies', json={'content': 'First reply'}, headers=headers)
        self.assertEqual(reply.status_code, 201, reply.get_json())
        reply_id = reply.get_json()['reply']['id']
        self.assertEqual(self.client.get(f'{post}/replies').get_json()['total'], 1)
        self.assertEqual(self.client.get(post).get_json()['reply_count'], 1)
        reply_like_path = f'/api/forum/replies/{reply_id}/like'
        self.assertEqual(self.client.post(reply_like_path, headers=headers).status_code, 200)
        self.assertEqual(self.client.post(reply_like_path, headers=headers).status_code, 400)
        self.assertEqual(self.client.get(f'{post}/replies').get_json()['replies'][0]['like_count'], 1)
        bad = self.client.post(f'{endpoint}/{recent}/replies', json={
            'content': 'Wrong post', 'reply_to_id': reply_id,
        }, headers=headers)
        self.assertEqual(bad.status_code, 404)

        self.assertEqual(self.client.delete(f'{post}/like', headers=headers).status_code, 200)
        self.assertEqual(self.client.delete(f'{post}/like', headers=headers).status_code, 400)
        detail = self.client.get(post, headers=headers).get_json()
        self.assertFalse(detail['is_liked'])
        self.assertEqual(detail['like_count'], 0)

        self.assertEqual(self.client.delete(post, headers=headers).status_code, 200)
        self.assertEqual(self.client.get(post).status_code, 404)
        self.assertEqual(self.client.get(f'{post}/replies').status_code, 404)
        self.assertEqual(self.client.post(f'{post}/like', headers=headers).status_code, 404)
        reply_like = self.client.post(reply_like_path, headers=headers)
        self.assertEqual(reply_like.status_code, 404)

    def test_forum_validates_payload_and_disabled_accounts(self):
        endpoint = '/api/forum/posts'
        headers = self.token()
        for payload in ({'title': None, 'content': 'ok'}, {'title': ' ', 'content': 'ok'},
                        [{'title': 'Test', 'content': 'Content'}]):
            response = self.client.post(endpoint, json=payload, headers=headers)
            self.assertEqual(response.status_code, 400, response.get_json())
        created = self.client.post(endpoint, json={'title': 'Original', 'content': 'Content'}, headers=headers)
        post = f"{endpoint}/{created.get_json()['post']['id']}"
        update = self.client.put(post, json={'title': 'Changed', 'content': None}, headers=headers)
        self.assertEqual(update.status_code, 400)
        self.assertEqual(self.client.get(post).get_json()['title'], 'Original')
        self.user.status = 0
        db.session.commit()
        response = self.client.post(endpoint, json={'title': 'Test', 'content': 'Content'}, headers=headers)
        self.assertEqual(response.status_code, 401)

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

    def test_demo_seed_is_idempotent_and_audio_is_playable(self):
        runner = self.app.test_cli_runner()
        for _ in range(2):
            result = runner.invoke(args=['seed-demo'])
            self.assertEqual(result.exit_code, 0, result.exception)
        self.assertEqual(Item.query.filter(Item.file_path.contains('pymu-demo-')).count(), 3)
        popular = self.client.get('/api/recommend/popular').get_json()['items']
        previews = [row['file_path'] for row in popular if 'pymu-demo-' in (row['file_path'] or '')]
        self.assertEqual(len(set(previews)), 3)
        result = self.client.get(previews[0], headers={'Range': 'bytes=0-3'})
        self.assertEqual(result.status_code, 206)
        self.assertEqual(result.data, b'RIFF')
        result.close()

    def test_separation_queue_survives_app_recreation(self):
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
        first, second = ids
        for job_id in (first, first, second):
            result = self.client.post(f'/api/audio-separate/separate?job_id={job_id}')
            self.assertEqual(result.get_json()['data']['status'], 'queued')

        restarted = create_app('testing', self.paths).test_client()
        worker = SeparationQueue(self.paths['SEPARATION_ROOT'])
        worker2 = SeparationQueue(self.paths['SEPARATION_ROOT'])

        def run(command, **options):
            self.assertIsNone(worker2.claim())
            source = Path(command[command.index('--input_audio') + 1])
            self.assertEqual(source.read_bytes(), b'music')
            output = Path(command[command.index('--output_folder') + 1])
            (output / 'vocals.wav').write_bytes(b'audio-files')

        with patch('app.services.separation.subprocess.run', side_effect=run):
            result = self.app.test_cli_runner().invoke(args=['separation-worker', '--once'])
            self.assertEqual(result.exit_code, 0, result.exception)
        self.assertEqual(worker.get(second)['status'], 'queued')
        links = restarted.get(f'/api/audio-separate/download?job_id={first}')
        self.assertEqual(links.status_code, 200, links.get_json())
        url = links.get_json()['data']['file_links'][0]
        played = restarted.get(url, headers={'Range': 'bytes=0-4'})
        self.assertEqual(played.status_code, 206)
        self.assertEqual(played.data, b'audio')
        played.close()
        self.assertEqual(restarted.get(url.replace(first, second)).status_code, 404)

    def test_failed_separation_can_retry_without_reupload(self):
        from subprocess import CalledProcessError

        worker = self.app.extensions['separation_queue']

        def submit(name):
            upload = self.client.post('/api/audio-separate/upload', data={
                'audio': (io.BytesIO(b'original audio'), name),
            })
            job_id = upload.json['data']['job_id']
            path = f'/api/audio-separate/separate?job_id={job_id}'
            return job_id, path, self.client.post(path).json['data']

        job_id, path, first = submit('track.wav')
        _, _, second = submit('other.wav')
        self.assertEqual((first['queue_position'], second['queue_position']), (1, 2))

        def fail(command, **options):
            (worker.output_dir(job_id) / 'partial.wav').write_bytes(b'partial output')
            raise CalledProcessError(1, command)

        with patch('app.services.separation.subprocess.run', side_effect=fail):
            self.assertTrue(worker.run_next())
        worker.finish(worker.claim()['id'], 'failed')
        failed = self.client.get(f'/api/audio-separate/status?job_id={job_id}').json['data']
        self.assertEqual(failed['status'], 'failed')
        self.assertTrue(failed['can_retry'])
        self.assertEqual(self.client.post(path).json['data']['status'], 'failed')
        self.assertEqual(self.client.post(path + '&retry=1').json['data']['status'], 'queued')

        def succeed(command, **options):
            source = Path(command[command.index('--input_audio') + 1])
            self.assertEqual(source.read_bytes(), b'original audio')
            self.assertFalse((worker.output_dir(job_id) / 'partial.wav').exists())
            (worker.output_dir(job_id) / 'vocals.wav').write_bytes(b'fresh output')

        with patch('app.services.separation.subprocess.run', side_effect=succeed):
            self.assertTrue(worker.run_next())
        links = self.client.get(f'/api/audio-separate/download?job_id={job_id}').json['data']
        self.assertEqual(links['files'], ['vocals.wav'])
        self.assertFalse(worker.source_path(worker.get(job_id)).exists())

    def test_separation_worker_handles_lost_and_failed_jobs(self):
        uploaded = self.client.post('/api/audio-separate/upload', data={
            'audio': (io.BytesIO(b'music'), 'track.wav'),
        })
        job_id = uploaded.get_json()['data']['job_id']
        worker = self.app.extensions['separation_queue']
        worker.submit(job_id)
        with patch('app.services.separation.subprocess.run', side_effect=FileNotFoundError):
            self.assertTrue(worker.run_next())
        self.assertEqual(worker.get(job_id)['status'], 'failed')

        with worker.connect() as db:
            db.execute("UPDATE jobs SET status = 'running', updated = 0 WHERE id = ?", (job_id,))
        db.close()
        worker.cleanup()
        self.assertEqual(worker.get(job_id)['status'], 'failed')


if __name__ == '__main__':
    unittest.main()
