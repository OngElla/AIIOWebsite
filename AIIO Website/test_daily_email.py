"""Offline regression tests: python -m unittest -v test_daily_email.py"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import os
import unittest
from unittest.mock import Mock, patch

from flask import Flask
from pymongo.errors import DuplicateKeyError

from daily_email import RECIPIENT, deliver_daily, email_payload, register_daily_email, provider_error_details


class State:
    """Small in-memory implementation of only the Mongo operations under test."""
    def __init__(self):
        self.doc = None

    def insert_one(self, doc):
        if self.doc is not None:
            raise DuplicateKeyError('exists')
        self.doc = deepcopy(doc)

    def find_one_and_update(self, query, update, **kwargs):
        if self.doc['lock_until'] > query['lock_until']['$lte']:
            return None
        self.doc.update(update['$set'])
        return deepcopy(self.doc)

    def update_one(self, query, update):
        if self.doc.get('lock_token') != query.get('lock_token'):
            return Mock(matched_count=0)
        self.doc.update(deepcopy(update.get('$set', {})))
        for key in update.get('$unset', {}):
            self.doc.pop(key, None)
        for key, value in update.get('$addToSet', {}).items():
            if value not in self.doc[key]:
                self.doc[key].append(value)
        return Mock(matched_count=1)


class EmailTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            'EMAIL_FROM': 'AIIO <posts@example.org>', 'RESEND_API_KEY': 'test',
            'CRON_SECRET': 'test-secret', 'DAILY_EMAIL_ENABLED': 'true',
            'MONGODB_URI': 'unused-in-tests',
        })
        self.env.start()
        self.addCleanup(self.env.stop)
        self.now = datetime(2026, 11, 1, 1, tzinfo=timezone.utc)
        self.state = State()
        self.items = [dict(_id=str(i), id=i, title=f'Post {i}',
                           content='First sentence. Second sentence. #Framework',
                           image='/static/framework.png') for i in (1, 2)]
        self.posts = Mock()
        self.posts.database = {'email_delivery_state': self.state}
        self.posts.find.return_value.sort.side_effect = lambda *args: iter(self.items)
        self.send = Mock(return_value=Mock(status_code=200, json=lambda: {'id': 'msg-1'}))

    def run_delivery(self, offset=timedelta()):
        return deliver_daily(self.posts, self.now + offset, self.send)

    def test_daily_limit_and_repeated_rotation(self):
        self.assertEqual(self.run_delivery()[0]['status'], 'accepted')
        self.assertEqual(self.run_delivery()[0]['status'], 'already_sent_today')
        self.assertEqual(self.run_delivery(timedelta(days=1))[0]['status'], 'accepted')
        subjects = [call.kwargs['json']['subject'] for call in self.send.call_args_list]
        self.assertEqual(subjects, ['AIIO Post: Post 1', 'AIIO Post: Post 2'])
        for day in range(2, 6):
            self.assertEqual(self.run_delivery(timedelta(days=day))[0]['status'], 'accepted')
            self.assertEqual(self.run_delivery(timedelta(days=day))[0]['status'], 'already_sent_today')
        subjects = [call.kwargs['json']['subject'] for call in self.send.call_args_list]
        self.assertEqual(subjects, ['AIIO Post: Post 1', 'AIIO Post: Post 2'] * 3)
        keys = [call.kwargs['headers']['Idempotency-Key'] for call in self.send.call_args_list]
        self.assertEqual(len(set(keys)), 6)

    def test_new_posts_take_priority_then_rotation_resumes(self):
        for day in range(3):
            self.run_delivery(timedelta(days=day))
        self.items.append(dict(self.items[0], _id='3', id=3, title='Post 3'))
        for day in range(3, 7):
            self.run_delivery(timedelta(days=day))
        subjects = [call.kwargs['json']['subject'] for call in self.send.call_args_list]
        self.assertEqual(subjects, [f'AIIO Post: Post {i}' for i in (1, 2, 1, 3, 2, 3, 1)])

    def test_single_post_repeats_daily(self):
        self.items.pop()
        for day in range(3):
            self.assertEqual(self.run_delivery(timedelta(days=day))[0]['status'], 'accepted')
        self.assertEqual(self.send.call_count, 3)

    def test_empty_site_does_not_send(self):
        self.items.clear()
        self.assertEqual(self.run_delivery()[0]['status'], 'no_eligible_posts')
        self.send.assert_not_called()

    def test_replay_failure_preserves_cursor_and_saved_request(self):
        for day in range(3):
            self.run_delivery(timedelta(days=day))
        previous = self.state.doc['last_replayed_key']
        self.send.side_effect = TimeoutError('uncertain')
        with self.assertRaises(TimeoutError):
            self.run_delivery(timedelta(days=3))
        pending = deepcopy(self.state.doc['pending'])
        self.assertEqual(self.state.doc['last_replayed_key'], previous)
        self.send.side_effect = None
        self.run_delivery(timedelta(days=3, minutes=1))
        self.assertEqual(self.send.call_args.kwargs['json'], pending['payload'])
        self.assertEqual(self.send.call_args.kwargs['headers']['Idempotency-Key'], pending['idempotency_key'])
        self.assertEqual(self.state.doc['last_replayed_key'], pending['key'])

    def test_rotation_handles_removed_or_incomplete_posts(self):
        for day in range(3):
            self.run_delivery(timedelta(days=day))
        self.items.pop(0)
        self.assertEqual(self.run_delivery(timedelta(days=3))[0]['status'], 'accepted')
        self.assertEqual(self.send.call_args.kwargs['json']['subject'], 'AIIO Post: Post 2')
        self.items[0].pop('image')
        self.assertEqual(self.run_delivery(timedelta(days=4))[0]['status'], 'no_eligible_posts')

    def test_ambiguous_failure_retries_exact_saved_request(self):
        self.send.side_effect = TimeoutError('uncertain')
        with self.assertRaises(TimeoutError):
            self.run_delivery()
        pending = deepcopy(self.state.doc['pending'])
        self.items[0]['title'] = 'Edited after timeout'
        self.send.side_effect = None
        self.assertEqual(self.run_delivery(timedelta(minutes=1))[0]['status'], 'accepted')
        call = self.send.call_args.kwargs
        self.assertEqual(call['json'], pending['payload'])
        self.assertEqual(call['headers']['Idempotency-Key'], pending['idempotency_key'])

    def test_expired_uncertain_request_requires_review(self):
        self.send.return_value.status_code = 500
        self.assertEqual(self.run_delivery()[1], 502)
        self.assertEqual(self.run_delivery(timedelta(days=1))[0]['status'], 'review_required')
        self.assertEqual(self.send.call_count, 1)

    def test_concurrent_invocation_cannot_send(self):
        self.run_delivery()
        self.state.doc['lock_until'] = self.now + timedelta(minutes=5)
        self.assertEqual(self.run_delivery()[0]['status'], 'busy')
        self.assertEqual(self.send.call_count, 1)

    def test_image_required_and_unsafe_host_skipped(self):
        self.items[0].pop('image')
        self.items[1]['image'] = 'https://other.example/image.png'
        result, _ = self.run_delivery()
        self.assertEqual(result['skipped_incomplete'], 2)
        self.send.assert_not_called()

    def test_email_escapes_html_has_attachment_and_four_sentences(self):
        post = dict(self.items[0], title='<script>bad</script>',
                    content='One. Two. Three. Four. Five. #Tag')
        payload = email_payload(post, 'sender@example.org')
        self.assertNotIn('<script>', payload['html'])
        self.assertNotIn('Five.', payload['text'])
        self.assertNotIn('#Tag', payload['text'])
        self.assertEqual(payload['attachments'][0]['path'],
                         'https://aiiowebsite.vercel.app/static/framework.png')
        self.assertEqual(payload['to'], [RECIPIENT])

    def test_endpoint_authorization_disable_and_configuration(self):
        app = Flask(__name__)
        get_posts = Mock()
        register_daily_email(app, get_posts)
        client = app.test_client()
        url = '/api/cron/daily-email'
        self.assertEqual(client.get(url).status_code, 401)
        headers = {'Authorization': 'Bearer test-secret'}
        with patch.dict(os.environ, {'CRON_SECRET': ''}):
            self.assertEqual(client.get(url, headers=headers).status_code, 401)
        with patch.dict(os.environ, {'DAILY_EMAIL_ENABLED': 'false'}):
            self.assertEqual(client.get(url, headers=headers).json['status'], 'disabled')
        with patch.dict(os.environ, {'EMAIL_FROM': ''}):
            self.assertEqual(client.get(url, headers=headers).status_code, 503)
        get_posts.assert_not_called()

    def test_provider_rejection_is_visible_without_secrets(self):
        self.send.return_value = Mock(status_code=403, json=lambda: {
            'name': 'validation_error', 'message': 'Sending domain is not verified.'})
        result, status = self.run_delivery()
        self.assertEqual(status, 502)
        self.assertEqual(result['provider_status'], 403)
        self.assertEqual(result['provider_message'], 'Sending domain is not verified.')
        self.assertIn('pending', self.state.doc)
        response = Mock(json=lambda: {'message': 'Token re_private123 test-secret'})
        details = provider_error_details(response)
        self.assertNotIn('re_private123', details['provider_message'])
        self.assertNotIn('test-secret', details['provider_message'])

    def test_endpoint_logs_result_and_hides_exception_text(self):
        app = Flask(__name__)
        register_daily_email(app, Mock(side_effect=RuntimeError('sensitive connection string')))
        with self.assertLogs(app.logger, level='WARNING') as logs:
            response = app.test_client().get('/api/cron/daily-email',
                headers={'Authorization': 'Bearer test-secret'})
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json['error_type'], 'RuntimeError')
        self.assertIn('delivery_error', str(logs.output))
        self.assertNotIn('sensitive connection string', str(logs.output))


if __name__ == '__main__':
    unittest.main()
