"""Synthetic inputs and file-output fault injection shared by the tests."""

from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from client.app.crypto.keys import field_for_curve
from client.app.crypto.sss import Share


@pytest.fixture
def key_pair():
    private_key = ec.derive_private_key(67, ec.SECP256R1())
    return private_key, private_key.public_key()


@pytest.fixture
def share():
    return Share(1, 8, 2, field_for_curve(ec.SECP256R1()), "test-key")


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
def fail_public_key_output(monkeypatch, failing_writer):
    real_open = Path.open

    def install(path, failure_stage="write"):
        def failing_open(destination, mode="r", *args, **kwargs):
            output = real_open(destination, mode, *args, **kwargs)
            if destination == path and mode == "xb":
                return failing_writer(output, failure_stage)
            return output

        monkeypatch.setattr(Path, "open", failing_open)

    return install
