"""Local QR code decoding via ZXing-C++ with bounded grayscale fallback."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PySide6.QtGui import QImage


def decode(image: QImage) -> str:
    """Decode the first QR code in a QImage, retrying with scaled grayscale if needed."""
    import numpy as np
    from PySide6.QtGui import QImage

    try:
        import zxingcpp
    except (ImportError, OSError) as exc:
        raise ImportError("QR decoder missing") from exc

    if image.isNull():
        raise ValueError("Screen capture returned an empty image")

    for retry in (False, True):
        fmt = QImage.Format.Format_Grayscale8 if retry else QImage.Format.Format_RGB888
        converted = image.convertToFormat(fmt)
        if retry:
            factor = max(
                1.0, min(2.0, 6400.0 / max(converted.width(), converted.height()))
            )
            converted = converted.scaled(
                round(converted.width() * factor),
                round(converted.height() * factor),
            )
        channels = 1 if retry else 3
        rows = np.frombuffer(converted.constBits(), dtype=np.uint8).reshape(
            converted.height(), converted.bytesPerLine()
        )
        pixels = rows[:, : converted.width() * channels]
        if not retry:
            pixels = pixels.reshape(converted.height(), converted.width(), channels)
        hits = zxingcpp.read_barcodes(
            pixels,
            formats=zxingcpp.BarcodeFormats(zxingcpp.BarcodeFormat.QRCode),
        )
        if hits:
            return str(hits[0].text)
    return ""
