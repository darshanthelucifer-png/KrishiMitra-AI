"""Test-only audio helpers."""

import math
import struct


def sine_wav(
    frequency_hz: float = 440.0,
    duration_seconds: float = 0.5,
) -> bytes:
    """
    Synthesizes a valid, standards-compliant 16-bit 16,000Hz mono PCM WAV file in memory.
    Constructs the standard 44-byte RIFF/WAVE header followed by smoothly enveloped sine wave samples.
    """
    sample_rate = 16000
    num_samples = int(sample_rate * duration_seconds)
    bytes_per_sample = 2  # 16-bit
    data_size = num_samples * bytes_per_sample
    file_size = 36 + data_size

    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        file_size,
        b"WAVE",
        b"fmt ",
        16,
        1,  # PCM
        1,  # Mono
        sample_rate,
        sample_rate * bytes_per_sample,
        bytes_per_sample,
        16,
        b"data",
        data_size,
    )

    samples = bytearray()
    for i in range(num_samples):
        t = float(i) / sample_rate
        envelope = min(1.0, i / (num_samples * 0.1)) * min(1.0, (num_samples - i) / (num_samples * 0.1))
        amplitude = 0.3 * envelope
        sample_val = int(amplitude * 32767.0 * math.sin(2.0 * math.pi * frequency_hz * t))
        sample_val = max(-32768, min(32767, sample_val))
        samples.extend(struct.pack("<h", sample_val))

    return header + bytes(samples)
