#!/usr/bin/env python3
"""Open exactly one requested YouTube video in the existing Chromeus session."""

import argparse
import re
from urllib.parse import parse_qs, urlsplit


CDP = 'http://127.0.0.1:9222'
PLAYER = '#movie_player'
AUTOPLAY = PLAYER + ' .ytp-autonav-toggle-button'
VIDEO_ID = re.compile(r'[A-Za-z0-9_-]{11}')


def single_watch_url(link: str) -> str:
    parts = urlsplit(link)
    if parts.scheme != 'https':
        raise ValueError('Use a public HTTPS YouTube video URL')
    if parts.netloc == 'youtu.be':
        ids = [parts.path.removeprefix('/')]
    elif parts.netloc in ('www.youtube.com', 'youtube.com', 'm.youtube.com') and parts.path == '/watch':
        ids = parse_qs(parts.query, max_num_fields=64).get('v', [])
    else:
        ids = []
    if len(ids) != 1 or not VIDEO_ID.fullmatch(ids[0]):
        raise ValueError('Expected one unambiguous YouTube video ID')
    return f'https://www.youtube.com/watch?v={ids[0]}'


def turn_off_autoplay(page):
    player = page.locator(PLAYER)
    player.hover(timeout=6000)
    toggle = page.locator(AUTOPLAY)
    toggle.wait_for(state='visible', timeout=4000)
    checked = toggle.get_attribute('aria-checked', timeout=3000)
    if checked == 'true':
        toggle.click(timeout=3000)
        page.locator(f'{AUTOPLAY}[aria-checked="false"]').wait_for(state='attached', timeout=3000)
    elif checked != 'false':
        raise RuntimeError('Could not verify YouTube autoplay is off')


def open_single_song(browser, link):
    url = single_watch_url(link)
    if not browser.contexts:
        raise RuntimeError('Chromeus has no existing browser profile')
    # Never take over a pre-existing video, queue, or user-controlled tab.
    page = browser.contexts[0].new_page()
    try:
        page.goto(url, wait_until='domcontentloaded', timeout=15000)
        if page.url != url:
            raise RuntimeError('YouTube did not open the requested standalone video')
        turn_off_autoplay(page)
        if page.url != url:
            raise RuntimeError('YouTube navigated away from the requested video')
    except Exception:
        if not page.is_closed():
            page.close()
        raise
    return url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url', help='Selected public YouTube video URL')
    args = parser.parse_args()
    from playwright.sync_api import Error, sync_playwright

    try:
        url = single_watch_url(args.url)
        with sync_playwright() as pw:
            browser = pw.chromium.connect_over_cdp(CDP, timeout=5000)
            print(open_single_song(browser, url))
    except (Error, RuntimeError, ValueError) as error:
        parser.exit(1, f'Single song: {error}\n')


if __name__ == '__main__':
    main()
