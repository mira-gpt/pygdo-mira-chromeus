import unittest
from unittest.mock import Mock

from gdo.mira_chromeus.scripts.single_song import AUTOPLAY, open_single_song, single_watch_url, turn_off_autoplay


URL = 'https://www.youtube.com/watch?v=BdKu01WCMwk'


class SingleSongTest(unittest.TestCase):
    def test_strips_queue_parameters_from_watch_and_share_links(self):
        for link in (URL + '&list=PLexample&index=2&start_radio=1',
                     'https://youtu.be/BdKu01WCMwk?list=PLexample&si=example',
                     'https://www.youtube.com/watch?list=PLexample&v=BdKu01WCMwk'):
            with self.subTest(link=link):
                self.assertEqual(URL, single_watch_url(link))

    def test_refuses_playlists_and_ambiguous_or_other_origins(self):
        for link in ('https://www.youtube.com/playlist?list=PLexample', URL + '&v=CTFXetst_tw',
                     'https://www.youtube.com.example.com/watch?v=BdKu01WCMwk',
                     'https://username@www.youtube.com/watch?v=BdKu01WCMwk'):
            with self.subTest(link=link), self.assertRaises(ValueError):
                single_watch_url(link)

    def test_disables_autoplay_then_waits_for_confirmed_off_state(self):
        page = Mock()
        player, toggle, disabled = Mock(), Mock(), Mock()
        page.locator.side_effect = [player, toggle, disabled]
        toggle.get_attribute.return_value = 'true'
        turn_off_autoplay(page)
        toggle.click.assert_called_once()
        disabled.wait_for.assert_called_once_with(state='attached', timeout=3000)
        self.assertEqual(f'{AUTOPLAY}[aria-checked="false"]', page.locator.call_args.args[0])

    def test_leaves_an_already_disabled_switch_untouched(self):
        page = Mock()
        page.locator.return_value.get_attribute.return_value = 'false'
        turn_off_autoplay(page)
        page.locator.return_value.click.assert_not_called()

    def test_unverified_switch_closes_only_the_new_tab(self):
        browser, context, page = Mock(), Mock(), Mock()
        browser.contexts = [context]
        context.new_page.return_value = page
        page.url = URL
        page.is_closed.return_value = False
        page.locator.return_value.get_attribute.return_value = None
        with self.assertRaisesRegex(RuntimeError, 'Could not verify'):
            open_single_song(browser, URL + '&list=PLexample')
        page.goto.assert_called_once_with(URL, wait_until='domcontentloaded', timeout=15000)
        page.close.assert_called_once()
        context.close.assert_not_called()
