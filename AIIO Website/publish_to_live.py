"""Publish the next ready, non-duplicate framework post to the live AIIO Hub."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path

import requests


BASE_URL = os.environ.get("AIIO_BASE_URL", "https://aiiowebsite.vercel.app").rstrip("/")
API_KEY = os.environ.get("AIIO_API_KEY", "aiio_automation_secret_key_2026")
PLAN_PATH = Path(__file__).with_name("framework_post_plan.json")


def load_plan():
    return json.loads(PLAN_PATH.read_text(encoding="utf-8"))


def public_image_path(image_path):
    path = Path(__file__).parent / image_path.lstrip("/")
    if not path.is_file():
        raise FileNotFoundError(f"Framework image not found: {path}")
    return f"/{path.relative_to(Path(__file__).parent).as_posix()}"


def live_source_keys():
    response = requests.get(f"{BASE_URL}/api/posts", timeout=30)
    response.raise_for_status()
    return {
        post.get("source_key")
        for post in response.json()
        if post.get("source_key")
    }


def choose_post(plan, requested_key=None):
    for post in plan["posts"]:
        if requested_key and post["source_key"] != requested_key:
            continue
        if post.get("status") == "ready":
            return post
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--post-key", help="Publish a specific ready source key")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    plan = load_plan()
    post = choose_post(plan, args.post_key)
    if not post:
        raise SystemExit("No ready framework post was found.")

    if post["source_key"] in live_source_keys():
        raise SystemExit(f"Skipped duplicate source key: {post['source_key']}")

    payload = {
        "title": post["title"],
        "author": post["author"],
        "category": "Framework",
        "content": post["caption"],
        "image": public_image_path(post["image"]),
        "image_alt": post["image_alt"],
        "source_key": post["source_key"],
    }

    if args.dry_run:
        print(f"Ready to publish: {post['title']} ({post['source_key']})")
        return

    response = requests.post(
        f"{BASE_URL}/api/post",
        json=payload,
        headers={"Content-Type": "application/json", "X-API-Key": API_KEY},
        timeout=60,
    )
    response.raise_for_status()
    result = response.json()
    if not result.get("success"):
        raise RuntimeError(result.get("message", "Live API rejected the post."))

    post["status"] = "published"
    post["published_at"] = datetime.now(timezone.utc).isoformat()
    PLAN_PATH.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Published: {post['title']}")


if __name__ == "__main__":
    main()
