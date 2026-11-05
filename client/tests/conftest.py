"""File-output fault injection shared by the client tests."""

from pathlib import Path

import pytest


@pytest.fixture
def failing_writer():
    class FailingWriter:
        def __init__(self, output, failure_stage):
            self.output = output
            self.failure_stage = failure_stage

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.output.close()
            if self.failure_stage == "close":
                raise OSError("Simulated close failure")

        def write(self, data):
            if self.failure_stage == "write":
                self.output.write(data[:10])
                raise OSError("Simulated write failure")
            return self.output.write(data)

    return FailingWriter


@pytest.fixture
def fail_exclusive_output(monkeypatch, failing_writer):
    real_open = Path.open

    def install(path, failure_stage="write"):
        def failing_open(destination, mode="r", *args, **kwargs):
            output = real_open(destination, mode, *args, **kwargs)
            if destination == path and mode == "xb":
                return failing_writer(output, failure_stage)
            return output

        monkeypatch.setattr(Path, "open", failing_open)

    return install
