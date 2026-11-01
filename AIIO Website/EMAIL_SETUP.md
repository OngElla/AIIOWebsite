# Daily AIIO post emails

The Flask application now includes `GET /api/cron/daily-email`. Vercel calls it
daily at 01:00 UTC (9 AM in the Philippines). On Hobby, invocation can occur
anywhere within that hour. This runs on the production deployment, without Codex.
Nothing is sent until you configure the service and explicitly enable it.

## Setup

1. Create a Resend account and verify a domain you control. Use a sender address
   on that domain. The Mapúa recipient address is not automatically an authorized
   sender, and the Vercel subdomain does not give you a domain you can verify for email.
2. Create a Resend API key with sending access.
3. In your Vercel project's **Settings → Environment Variables**, set these for
   **Production** (use `.env.example` as a reference; do not commit real secrets):

   | Variable | Value |
   | --- | --- |
   | `MONGODB_URI` | Your existing MongoDB connection string |
   | `RESEND_API_KEY` | Your Resend sending API key |
   | `EMAIL_FROM` | `AIIO Hub <posts@your-verified-domain>` |
   | `CRON_SECRET` | A random secret of at least 32 characters |
   | `DAILY_EMAIL_ENABLED` | `true` to activate, `false` to disable |

4. Deploy these files to Vercel. Confirm the cron appears in **Settings → Cron Jobs**.
5. Use the cron's **Run** action to send the first real email, then check Resend's
   delivery log and the recipient inbox. That consumes today's email; subsequent
   runs that Philippine calendar day will skip sending. Check spam too.

The recipient is fixed to `esong@mymail.mapua.edu.ph` in `daily_email.py`.
No new Python dependencies are needed; the existing `requests` and `pymongo`
packages are used. Local tests use mocked services and send no real email.

## Content and history

- Reads live posts from MongoDB, oldest numeric ID first; never emails the local
  demo data in `posts.json`.
- Includes the title, up to four sentences from the post (hashtags removed), its
  picture in the HTML body and as an attachment, and the AIIO website link.
  This is an extract, not an AI-generated summary. An optional `email_summary`
  field in MongoDB can supply a hand-written summary instead.
- Images must be public HTTPS files on the AIIO website. PNG, JPEG, GIF, and WebP
  are supported. Posts without a title, text, or suitable image are skipped.
  Resend fetches the attachment; inaccessible or oversized images may cause failure.
- Records accepted post identities in `aiio_database.email_delivery_state`.
  Stable `source_key` values prevent reposts with that key being emailed again;
  otherwise MongoDB's `_id` is used. Keep this collection across deployments.
- Skips the day when no eligible unsent post remains, and checks again tomorrow.
- `accepted` means Resend accepted the request, not proof of inbox delivery.
  Check Resend for bounces or delivery problems.

## Failure recovery

Concurrent requests share a five-minute MongoDB lock. Before sending, the exact
email payload and an idempotency key are saved in `pending`. A failed request
retains this record. A manual retry within 23 hours reuses that exact request,
even if the post has since been edited, so Resend can suppress duplicate sends.
Vercel does not automatically retry failed cron invocations; check its logs.

After 23 hours, the endpoint returns `review_required` and stops sending until an
operator resolves the pending record. This is deliberate: Resend's duplicate
protection expires after 24 hours, and blindly retrying could repeat a post.
Check the Resend logs against the pending recipient, subject, time, and key:

- If accepted, add `pending.key` to `sent_keys`, record the provider message ID
  and the acceptance date in Philippine time as `last_sent_day`, then unset `pending`.
- If definitively never accepted, unset `pending` and rerun the cron.
- If uncertain, leave it pending; do not delete history or blindly retry.

Disable the cron before manual recovery and wait for any running invocation to
finish. Enable it again afterward. Incomplete posts can be corrected and will be
eligible on a later run. Monitor both Vercel cron logs and Resend delivery logs.

## References

- [Vercel cron management and authorization](https://vercel.com/docs/cron-jobs/manage-cron-jobs)
- [Resend send-email API](https://resend.com/docs/api-reference/emails/send-email)
- [Resend idempotency and its 24-hour window](https://resend.com/docs/dashboard/emails/idempotency-keys)
