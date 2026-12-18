import unittest
from unittest import mock

import requests

from call_transcriber.api_client import ApiClient, ApiError


def fake_response(status_code):
    response = mock.Mock()
    response.status_code = status_code
    return response


@mock.patch("call_transcriber.api_client.requests.post")
class ApiClientTest(unittest.TestCase):
    def setUp(self):
        self.client = ApiClient("http://example.test/hook", timeout=3)

    def test_posts_json(self, post):
        post.return_value = fake_response(200)
        self.client.send({"text": "salam"})
        post.assert_called_once_with(
            "http://example.test/hook", json={"text": "salam"}, timeout=3
        )

    def test_server_error_is_retryable(self, post):
        post.return_value = fake_response(503)
        with self.assertRaises(ApiError) as ctx:
            self.client.send({})
        self.assertTrue(ctx.exception.retryable)

    def test_too_many_requests_is_retryable(self, post):
        post.return_value = fake_response(429)
        with self.assertRaises(ApiError) as ctx:
            self.client.send({})
        self.assertTrue(ctx.exception.retryable)

    def test_bad_request_is_not_retryable(self, post):
        post.return_value = fake_response(400)
        with self.assertRaises(ApiError) as ctx:
            self.client.send({})
        self.assertFalse(ctx.exception.retryable)

    def test_network_error_is_retryable(self, post):
        post.side_effect = requests.ConnectionError("down")
        with self.assertRaises(ApiError) as ctx:
            self.client.send({})
        self.assertTrue(ctx.exception.retryable)

    def test_timeout_is_retryable(self, post):
        post.side_effect = requests.Timeout("too slow")
        with self.assertRaises(ApiError) as ctx:
            self.client.send({})
        self.assertTrue(ctx.exception.retryable)