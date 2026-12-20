import os
import unittest
from unittest.mock import patch

from twitter_sentiment.components.monitor import TwitterMonitor


@patch.dict(os.environ, {"BLIPBIRD_API_KEY": "new"}, clear=True)
@patch("twitter_sentiment.components.monitor.requests.request")
class TimelineTests(unittest.TestCase):
    def test_pinned_post_cannot_reset_checkpoint(self, request):
        monitor = TwitterMonitor(None, ["desk"], ["BTC"], blipbird=True)
        request.return_value.status_code = 200
        request.return_value.json.return_value = {
            "status": "success", "data": {"tweets": [
                {"id": "9", "text": "pinned BTC"}, {"id": "11", "text": "new btc"},
                {"id": "10", "text": "unrelated"},
            ]},
        }
        self.assertEqual([t["id"] for t in monitor.process_accounts()], ["11", "9"])
        self.assertEqual(monitor.process_accounts(), [])
        self.assertEqual(monitor.last_tweet_ids["desk"], "11")
        self.assertEqual(request.call_count, 2)
        args, kwargs = request.call_args
        self.assertEqual(args[1], "https://api.blipbird.com/twitter/user/last_tweets")
        self.assertEqual(kwargs["headers"], {"X-API-Key": "new"})
        self.assertEqual(kwargs["params"], {"userName": "desk"})
        self.assertFalse(kwargs["allow_redirects"])

    def test_failure_keeps_checkpoint(self, request):
        monitor = TwitterMonitor(None, ["desk"], [], blipbird=True)
        monitor.last_tweet_ids["desk"] = "99"
        request.return_value.status_code = 429
        self.assertEqual(monitor.process_accounts(), [])
        self.assertEqual(monitor.last_tweet_ids["desk"], "99")

    def test_keys_stay_separate(self, request):
        request.return_value.status_code = 410
        TwitterMonitor("old", ["desk"], []).process_accounts()
        self.assertEqual(request.call_args.args[1], "https://api.twitterapi.io/twitter/user/last_tweets")
        self.assertEqual(request.call_args.kwargs["headers"], {"X-API-Key": "old"})
        del os.environ["BLIPBIRD_API_KEY"]
        with self.assertRaises(ValueError):
            TwitterMonitor(None, [], [], blipbird=True)
        request.assert_called_once()
