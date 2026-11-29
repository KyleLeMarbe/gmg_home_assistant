"""Regression tests for UDP socket lifecycle handling."""

import socket
import unittest
from unittest.mock import Mock, patch

from custom_components.gmg.gmg import grill


class SocketLifecycleTests(unittest.TestCase):
    def test_status_recovers_after_socket_creation_failure(self):
        device = grill("127.0.0.1")
        response = Mock()
        response.recvfrom.return_value = (bytes(34), ("127.0.0.1", 8080))
        with patch.object(socket, "socket", side_effect=[OSError("offline"), response]):
            self.assertIsNone(device.status())
            self.assertIsNotNone(device.status())
        response.close.assert_called_once_with()

    def test_timeout_closes_created_socket(self):
        device = grill("127.0.0.1")
        response = Mock()
        response.recvfrom.side_effect = socket.timeout
        with patch.object(socket, "socket", return_value=response):
            self.assertIsNone(device.status())
        response.close.assert_called_once_with()
