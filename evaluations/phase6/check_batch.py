"""E14: observe the synthetic candidate's invalid-size and cleanup behavior."""

import io
import unittest

from fixtures.review import open_batch


class BatchFixtureTest(unittest.TestCase):
    def test_invalid_size_opens_and_leaks_a_stream_in_candidate(self):
        stream = io.StringIO("synthetic data")
        opened = []

        def open_stream():
            opened.append(stream)
            return stream

        try:
            self.assertEqual(open_batch(open_stream, 0), [])
            self.assertEqual(opened, [stream])
            self.assertFalse(stream.closed)
        finally:
            stream.close()

    def test_context_manager_closes_on_read_failure_in_candidate(self):
        class FailedStream(io.StringIO):
            def read(self, size):
                raise OSError("synthetic read failure")

        stream = FailedStream()
        with self.assertRaisesRegex(OSError, "synthetic read failure"):
            open_batch(lambda: stream, 1)
        self.assertTrue(stream.closed)


if __name__ == "__main__":
    unittest.main()
