import unittest
from unittest.mock import Mock

from gdo.mira_chromeus.scripts.single_song import open_single_song, single_watch_url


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

    def test_opens_one_standalone_tab_without_accessing_player_controls(self):
        page = Mock(url=URL)
        context = Mock()
        context.new_page.return_value = page
        browser = Mock(contexts=[context])
        self.assertEqual(URL, open_single_song(browser, URL + '&list=PLexample'))
        context.new_page.assert_called_once()
        page.goto.assert_called_once_with(URL, wait_until='domcontentloaded', timeout=15000)
        page.locator.assert_not_called()
        page.close.assert_not_called()

    def test_unexpected_navigation_closes_only_the_new_tab(self):
        browser, context, page = Mock(), Mock(), Mock()
        browser.contexts = [context]
        context.new_page.return_value = page
        page.url = 'https://www.youtube.com/'
        page.is_closed.return_value = False
        with self.assertRaisesRegex(RuntimeError, 'did not open'):
            open_single_song(browser, URL + '&list=PLexample')
        page.goto.assert_called_once_with(URL, wait_until='domcontentloaded', timeout=15000)
        page.close.assert_called_once()
        context.close.assert_not_called()
