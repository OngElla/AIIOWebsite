"""Offline upload and download regression tests; no live database writes."""
from io import BytesIO
from unittest import TestCase
from unittest.mock import Mock, patch

from app import app, MAX_ATTACHMENT_SIZE


class AttachmentTests(TestCase):
    def setUp(self):
        self.client = app.test_client()
        with self.client.session_transaction() as session:
            session['role'] = 'employee'
        self.collection = Mock()
        self.collection.find_one.return_value = None
        self.db_patch = patch('app.get_db_collection', return_value=self.collection)
        self.db_patch.start()
        self.addCleanup(self.db_patch.stop)

    def upload(self, name, content):
        return self.client.post('/api/post', data={
            'title': 'Update', 'content': 'Details',
            'attachment': (BytesIO(content), name),
        })

    def test_picture_is_stored_and_publicly_served(self):
        content = b'GIF89a' + b'picture-data'
        self.assertTrue(self.upload('picture.gif', content).json['success'])
        post = self.collection.insert_one.call_args.args[0]
        self.assertEqual(post['attachment_data'], content)
        self.assertEqual(post['image'], post['attachment']['url'])
        self.collection.find_one.return_value = post
        response = app.test_client().get(post['image'])
        self.assertEqual(response.data, content)
        self.assertEqual(response.mimetype, 'image/gif')
        self.assertTrue(response.headers['Content-Disposition'].startswith('inline'))

    def test_document_download(self):
        self.assertTrue(self.upload('report.pdf', b'%PDF-example').json['success'])
        post = self.collection.insert_one.call_args.args[0]
        self.assertIsNone(post['image'])
        self.collection.find_one.return_value = post
        response = self.client.get(post['attachment']['url'])
        self.assertTrue(response.headers['Content-Disposition'].startswith('attachment'))
        self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')

    def test_invalid_uploads_are_not_saved(self):
        for name, content in [('script.html', b'<script>'), ('fake.png', b'wrong'),
                              ('empty.txt', b''), ('large.txt', b'x' * (MAX_ATTACHMENT_SIZE + 1))]:
            with self.subTest(name=name):
                self.assertEqual(self.upload(name, content).status_code, 400)
        self.collection.insert_one.assert_not_called()

    def test_request_limit_returns_json(self):
        response = self.upload('large.txt', b'x' * (5 * 1024 * 1024))
        self.assertEqual(response.status_code, 413)
        self.assertFalse(response.json['success'])

    def test_guest_cannot_upload(self):
        with self.client.session_transaction() as session:
            session.clear()
        self.assertEqual(self.upload('file.txt', b'hello').status_code, 403)
        self.collection.insert_one.assert_not_called()

    def test_original_json_post_still_works(self):
        response = self.client.post('/api/post', json={'title': 'Text', 'content': 'Only text'})
        self.assertTrue(response.json['success'])
        self.assertNotIn('attachment', self.collection.insert_one.call_args.args[0])

    def test_feed_excludes_binary_data(self):
        with patch.dict('os.environ', {'MONGODB_URI': 'test'}):
            self.collection.find.return_value = []
            self.assertEqual(self.client.get('/api/posts').json, [])
        self.collection.find.assert_called_once_with({}, {'_id': 0, 'attachment_data': 0})

    def test_missing_attachment_is_not_found(self):
        self.assertEqual(self.client.get('/api/attachments/missing/file.txt').status_code, 404)
