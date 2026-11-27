"""Daily post email delivery. No AI service or browser session is required."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from html import escape
import os
import re
import secrets
from urllib.parse import urljoin, urlparse
from uuid import uuid4

import requests
from flask import jsonify, request
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

SITE_URL = 'https://aiiowebsite.vercel.app/'
RECIPIENT = 'ellasantosong71@gmail.com'
MANILA = timezone(timedelta(hours=8))


def provider_error_details(response):
    """Expose useful provider errors without logging credentials or email bodies."""
    try:
        body = response.json()
    except ValueError:
        body = {}
    if not isinstance(body, dict):
        body = {}
    details = {}
    for field in ('name', 'message'):
        value = str(body.get(field) or '')
        for name in ('RESEND_API_KEY', 'CRON_SECRET', 'MONGODB_URI'):
            secret = os.environ.get(name)
            if secret:
                value = value.replace(secret, '[redacted]')
        value = re.sub(r're_[A-Za-z0-9_-]+', '[redacted]', value)
        details['provider_' + field] = ' '.join(value.split())[:600]
    return details


def post_key(post):
    # MongoDB identity survives edits and prevents reused numeric IDs colliding.
    identity = post.get('source_key') or str(post['_id'])
    return sha256(str(identity).encode()).hexdigest()


def email_payload(post, sender):
    title = str(post.get('title') or '').strip()
    content = str(post.get('email_summary') or post.get('content') or '')
    content = re.sub(r'(?<!\w)#\w+', '', content)
    content = re.sub(r'\s+', ' ', content).strip()
    summary = ' '.join(re.split(r'(?<=[.!?])\s+', content)[:4])
    image = urljoin(SITE_URL, str(post.get('image') or ''))
    parsed = urlparse(image)
    if not title or not summary or not post.get('image'):
        raise ValueError('Post needs a title, summary/content, and image.')
    if parsed.scheme != 'https' or parsed.netloc != urlparse(SITE_URL).netloc:
        raise ValueError('Post image must be hosted on the AIIO website.')
    filename = os.path.basename(parsed.path)
    if not filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
        raise ValueError('Post image must be PNG, JPEG, GIF, or WebP.')
    return {
        'from': sender,
        'to': [RECIPIENT],
        'subject': 'AIIO Post: ' + title.replace('\r', ' ').replace('\n', ' '),
        'text': f'{title}\n\n{summary}\n\nVisit AIIO: {SITE_URL}\nPicture: {image}',
        'html': (
            f'<h1>{escape(title)}</h1><p>{escape(summary)}</p>'
            f'<p><img src="{escape(image, quote=True)}" '
            f'alt="{escape(str(post.get("image_alt") or title), quote=True)}" '
            'style="max-width:100%;height:auto"></p>'
            f'<p><a href="{SITE_URL}">Visit the AIIO website</a></p>'
        ),
        'attachments': [{'path': image, 'filename': filename}],
    }


def deliver_daily(posts, now=None, send=None):
    """Serialize jobs; persist the exact request before contacting the provider."""
    now = now or datetime.now(timezone.utc)
    send = send or requests.post
    day = now.astimezone(MANILA).date().isoformat()
    state = posts.database['email_delivery_state']
    state_id = 'daily-aiio:' + RECIPIENT
    try:
        state.insert_one({'_id': state_id, 'sent_keys': [],
                          'lock_until': datetime(1970, 1, 1, tzinfo=timezone.utc)})
    except DuplicateKeyError:
        pass
    token = uuid4().hex
    doc = state.find_one_and_update(
        {'_id': state_id, 'lock_until': {'$lte': now}},
        {'$set': {'lock_until': now + timedelta(minutes=5), 'lock_token': token}},
        return_document=ReturnDocument.AFTER,
    )
    if not doc:
        return {'status': 'busy'}, 200
    owner = {'_id': state_id, 'lock_token': token}
    try:
        if doc.get('last_sent_day') == day:
            return {'status': 'already_sent_today'}, 200
        pending = doc.get('pending')
        if pending:
            # Provider keys expire after 24h. Never blindly resend an uncertain job.
            created = pending['created_at'].replace(tzinfo=timezone.utc)
            if now - created >= timedelta(hours=23):
                return {'status': 'review_required',
                        'message': 'Check the pending email in Resend before recovery.'}, 409
        else:
            skipped = 0
            eligible = []
            for post in posts.find({}, {'attachment_data': 0}).sort('id', 1):
                key = post_key(post)
                try:
                    payload = email_payload(post, os.environ['EMAIL_FROM'])
                except ValueError:
                    skipped += 1
                    continue
                eligible.append((key, payload))
            if not eligible:
                return {'status': 'no_eligible_posts', 'skipped_incomplete': skipped}, 200

            sent_keys = set(doc.get('sent_keys', []))
            selected = next((item for item in eligible if item[0] not in sent_keys), None)
            replay = selected is None
            if replay:
                # Resume the old-post rotation after any newly published posts.
                keys = [item[0] for item in eligible]
                previous = doc.get('last_replayed_key')
                index = (keys.index(previous) + 1) % len(keys) if previous in keys else 0
                selected = eligible[index]
            key, payload = selected
            pending = {'key': key, 'created_at': now, 'payload': payload,
                           'replay': replay,
                           'idempotency_key': 'aiio-' + uuid4().hex}
            result = state.update_one(owner, {'$set': {'pending': pending}})
            if result.matched_count != 1:
                raise RuntimeError('Email lock lost before saving request.')

        response = send(
            'https://api.resend.com/emails',
            headers={'Authorization': 'Bearer ' + os.environ['RESEND_API_KEY'],
                     'Idempotency-Key': pending['idempotency_key']},
            json=pending['payload'], timeout=20,
        )
        if not 200 <= response.status_code < 300:
            # Retain pending even on errors: a timeout/5xx can hide an accepted send.
            return {'status': 'provider_error', 'provider_status': response.status_code,
                    **provider_error_details(response)}, 502
        message_id = response.json().get('id')
        if not message_id:
            raise RuntimeError('Email provider returned no message ID.')
        accepted = {'last_sent_day': day, 'last_message_id': message_id,
                    'last_accepted_at': now}
        if pending.get('replay'):
            accepted['last_replayed_key'] = pending['key']
        result = state.update_one(owner, {
            '$addToSet': {'sent_keys': pending['key']},
            '$set': accepted,
            '$unset': {'pending': ''},
        })
        if result.matched_count != 1:
            raise RuntimeError('Email lock lost before recording acceptance.')
        return {'status': 'accepted', 'message_id': message_id}, 200
    finally:
        state.update_one(owner, {'$set': {'lock_until': now}, '$unset': {'lock_token': ''}})


def register_daily_email(app, get_posts_collection):
    @app.get('/api/cron/daily-email')
    def daily_email():
        secret = os.environ.get('CRON_SECRET', '')
        supplied = request.headers.get('Authorization', '')
        if not secret or not secrets.compare_digest(supplied, 'Bearer ' + secret):
            return jsonify({'status': 'unauthorized'}), 401
        if os.environ.get('DAILY_EMAIL_ENABLED', '').lower() != 'true':
            return jsonify({'status': 'disabled'})
        missing = [name for name in ('RESEND_API_KEY', 'EMAIL_FROM', 'MONGODB_URI')
                   if not os.environ.get(name)]
        if missing:
            return jsonify({'status': 'configuration_missing', 'variables': missing}), 503
        try:
            result, status = deliver_daily(get_posts_collection())
        except Exception as error:
            # Exception text can include database credentials; report only the class.
            result, status = {'status': 'delivery_error',
                              'error_type': type(error).__name__}, 502
        # Warnings are emitted by Flask's default logger, including successful skips.
        # The result contains diagnostics only, never the saved payload or headers.
        app.logger.warning('AIIO daily email result: %s', result)
        response = jsonify(result)
        response.headers['Cache-Control'] = 'no-store'
        return response, status
