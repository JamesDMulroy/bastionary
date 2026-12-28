import io
import logging
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from utils.access_logging import UTCFormatter, configure_access_logging


class AccessLogUTCTests(unittest.TestCase):
    def setUp(self):
        # covers: BAS-034
        self.access = logging.getLogger("uvicorn.access")
        self.original_handlers = self.access.handlers[:]
        self.original_access_formatter = {
            handler: handler.formatter for handler in self.original_handlers
        }
        self.original_level = self.access.level
        self.original_propagate = self.access.propagate
        self.original_root_handlers = logging.root.handlers[:]
        self.original_root_level = logging.root.level
        self.original_root_formatter = {
            handler: handler.formatter for handler in self.original_root_handlers
        }
        self.original_error = logging.getLogger("uvicorn.error")
        self.error_handlers = self.original_error.handlers[:]
        self.error_level = self.original_error.level
        self.error_propagate = self.original_error.propagate
        self.error_formatter = {
            handler: handler.formatter for handler in self.error_handlers
        }

    def tearDown(self):
        # covers: BAS-034
        for handler in self.access.handlers[:]:
            if handler not in self.original_handlers:
                self.access.removeHandler(handler)
                handler.close()
        self.access.handlers[:] = self.original_handlers
        for handler, formatter in self.original_access_formatter.items():
            handler.setFormatter(formatter)
        self.access.setLevel(self.original_level)
        self.access.propagate = self.original_propagate
        self.error_handlers_restore()
        logging.root.handlers[:] = self.original_root_handlers
        logging.root.setLevel(self.original_root_level)
        for handler, formatter in self.original_root_formatter.items():
            handler.setFormatter(formatter)

    def error_handlers_restore(self):
        # covers: BAS-034
        self.original_error.handlers[:] = self.error_handlers
        self.original_error.setLevel(self.error_level)
        self.original_error.propagate = self.error_propagate
        for handler, formatter in self.error_formatter.items():
            handler.setFormatter(formatter)

    def test_epoch_timestamp_is_utc_and_millisecond_precision(self):
        # covers: BAS-034
        record = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, "GET / 200", (), None)
        record.created = 0
        formatter = UTCFormatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        self.assertEqual(
            formatter.format(record),
            "1970-01-01T00:00:00.000Z INFO uvicorn.access GET / 200",
        )

    def test_formatting_does_not_call_localtime(self):
        # covers: BAS-034
        record = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, "request", (), None)
        record.created = 0
        formatter = UTCFormatter("%(asctime)s %(message)s")
        with patch("logging.time.localtime", side_effect=AssertionError("local time used")):
            self.assertEqual(formatter.format(record), "1970-01-01T00:00:00.000Z request")

    def test_existing_file_handler_and_request_status_are_preserved(self):
        # covers: BAS-034
        scratch = Path(__file__).resolve().parents[2] / ".tmp"
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="ca02-log-test-", dir=scratch) as directory:
            path = os.path.join(directory, "access.log")
            handler = logging.FileHandler(path)
            self.access.handlers[:] = [handler]
            configure_access_logging()
            self.assertIs(self.access.handlers[0], handler)
            self.assertEqual(handler.baseFilename, path)
            record = logging.LogRecord(
                "uvicorn.access", logging.INFO, "", 0,
                '%s - "%s %s HTTP/1.1" %d',
                ("127.0.0.1", "GET", "/health", 200), None,
            )
            record.created = 0
            handler.emit(record)
            handler.flush()
            with open(path, encoding="utf-8") as output:
                self.assertIn("1970-01-01T00:00:00.000Z INFO uvicorn.access 127.0.0.1 - \"GET /health HTTP/1.1\" 200", output.read())
            handler.close()

    def test_repeated_configuration_has_one_stdout_handler_and_one_line(self):
        # covers: BAS-034
        self.access.handlers[:] = []
        output = io.StringIO()
        with patch("utils.access_logging.sys.stdout", output):
            configure_access_logging()
            configure_access_logging()
            self.assertEqual(len(self.access.handlers), 1)
            self.access.info("request status=%d", 200)
        self.assertEqual(output.getvalue().count("request status=200"), 1)
        self.assertEqual(len(self.access.handlers), 1)

    def test_root_and_error_logger_configuration_is_untouched(self):
        # covers: BAS-034
        root_state = (self.original_root_level, self.original_root_handlers[:])
        error_state = (self.error_level, self.error_handlers[:], self.error_propagate)
        configure_access_logging()
        self.assertEqual(logging.root.level, root_state[0])
        self.assertEqual(logging.root.handlers, root_state[1])
        self.assertEqual(self.original_error.level, error_state[0])
        self.assertEqual(self.original_error.handlers, error_state[1])
        self.assertEqual(self.original_error.propagate, error_state[2])
        for handler, formatter in self.original_root_formatter.items():
            self.assertIs(handler.formatter, formatter)
        for handler, formatter in self.error_formatter.items():
            self.assertIs(handler.formatter, formatter)

    def test_handler_shared_with_root_keeps_root_formatter(self):
        # A root handler that also sits on the access logger must not be reformatted.
        shared = logging.StreamHandler(io.StringIO())
        root_fmt = logging.Formatter("%(message)s")
        shared.setFormatter(root_fmt)
        logging.root.addHandler(shared)
        self.access.addHandler(shared)
        try:
            configure_access_logging()
            self.assertIs(shared.formatter, root_fmt)
            self.assertNotIn(shared, self.access.handlers)
            self.assertEqual(len(self.access.handlers), 1)
        finally:
            logging.root.removeHandler(shared)


if __name__ == "__main__":
    unittest.main()
