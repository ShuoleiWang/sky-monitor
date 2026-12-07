"""Reading imaging-camera frames: FITS (the first image HDU) and uncompressed or zlib XISF.

Only what the seeing log needs: the pixels as float32 and the header keywords. Files are
opened so that the imaging program may still write, rename or delete them while they are
read (on Windows Python's own ``open()`` refuses a rename by N.I.N.A. during the read).
"""

from __future__ import annotations

import os
import struct
import sys
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path
from typing import Any, BinaryIO

import numpy as np

SUFFIXES = (".fits", ".fit", ".fts", ".xisf")
_BLOCK = 2880
_TYPES = {8: ">u1", 16: ">i2", 32: ">i4", 64: ">i8", -32: ">f4", -64: ">f8"}


class FrameError(ValueError):
    """The file is not a readable image."""


def is_frame(path: Path) -> bool:
    return path.suffix.lower() in SUFFIXES and not path.name.startswith(".")


def open_shared(path: Path) -> BinaryIO:
    """``path`` opened for reading; on Windows other programs may write, rename and delete it meanwhile."""

    if sys.platform != "win32":
        return Path(path).open("rb")
    import ctypes
    import msvcrt
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.CreateFileW.argtypes = (
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    )
    generic_read, share_all, open_existing, sequential_scan = 0x80000000, 0x7, 3, 0x08000000
    handle = kernel32.CreateFileW(str(path), generic_read, share_all, None, open_existing, sequential_scan, None)
    if handle is None or handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        descriptor = msvcrt.open_osfhandle(handle, os.O_RDONLY)
    except OSError:
        kernel32.CloseHandle(wintypes.HANDLE(handle))
        raise
    return open(descriptor, "rb")


def read_header(path: Path) -> dict[str, Any]:
    """The keywords of the frame's image, without reading its pixels when that can be avoided."""

    path = Path(path)
    with open_shared(path) as stream:
        if path.suffix.lower() == ".xisf":
            return _xisf(stream.read(), pixels=False)[1]
        head = stream.read(64 * _BLOCK)
    header, _ = _fits_header(head, 0)
    if int(header.get("NAXIS", 0)) < 2:
        return read_frame(path)[1]
    return header


def read_frame(path: Path) -> tuple[np.ndarray, dict[str, Any]]:
    """The frame's pixels (float32, rows × columns, physical values) and its keywords."""

    path = Path(path)
    with open_shared(path) as stream:
        content = stream.read()
    if path.suffix.lower() == ".xisf":
        image, header = _xisf(content, pixels=True)
        assert image is not None
        return image, header
    offset = 0
    while offset < len(content):
        header, offset = _fits_header(content, offset)
        axes = [int(header.get(f"NAXIS{i}", 0)) for i in range(1, int(header.get("NAXIS", 0)) + 1)]
        bitpix = int(header.get("BITPIX", 8))
        size = abs(bitpix) // 8 * (int(np.prod(axes)) if axes else 0)
        if len(axes) >= 2 and size:
            if bitpix not in _TYPES:
                raise FrameError(f"BITPIX {bitpix} is not supported")
            if offset + size > len(content):
                raise FrameError("the file is truncated")
            data = np.frombuffer(content, dtype=_TYPES[bitpix], count=size // (abs(bitpix) // 8), offset=offset)
            data = data.reshape(tuple(reversed(axes)))
            if data.ndim > 2:
                data = data.reshape((-1, axes[1], axes[0]))[0]
            image = data.astype(np.float32)
            zero, scale = float(header.get("BZERO", 0.0)), float(header.get("BSCALE", 1.0))
            if scale != 1.0:
                image *= np.float32(scale)
            if zero:
                image += np.float32(zero)
            return image, header
        offset += (size + _BLOCK - 1) // _BLOCK * _BLOCK
    raise FrameError("no image in the file")


def _fits_header(content: bytes, offset: int) -> tuple[dict[str, Any], int]:
    header: dict[str, Any] = {}
    position = offset
    while True:
        block = content[position : position + _BLOCK]
        if len(block) < _BLOCK:
            raise FrameError("the FITS header is truncated")
        position += _BLOCK
        for start in range(0, _BLOCK, 80):
            card = block[start : start + 80].decode("ascii", "replace")
            key = card[:8].strip()
            if key == "END":
                return header, position
            if card[8:10] == "= " and key and key not in header:
                header[key] = _value(card[10:])


def _value(text: str) -> Any:
    text = text.strip()
    if text.startswith("'"):
        end = text.find("'", 1)
        while end != -1 and text[end + 1 : end + 2] == "'":
            end = text.find("'", end + 2)
        return text[1:end].replace("''", "'").rstrip() if end != -1 else text[1:].rstrip()
    text = text.split("/", 1)[0].strip()
    if text in ("T", "F"):
        return text == "T"
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return text


def _xisf(content: bytes, *, pixels: bool) -> tuple[np.ndarray | None, dict[str, Any]]:
    if content[:8] != b"XISF0100":
        raise FrameError("not an XISF file")
    (length,) = struct.unpack_from("<I", content, 8)
    root = ET.fromstring(content[16 : 16 + length])
    image = next((element for element in root.iter() if element.tag.endswith("Image")), None)
    if image is None:
        raise FrameError("no image in the XISF file")
    header: dict[str, Any] = {}
    for element in image.iter():
        if element.tag.endswith("FITSKeyword"):
            header[element.attrib.get("name", "")] = _value(element.attrib.get("value", ""))
    if not pixels:
        return None, header
    width, height, *channels = (int(value) for value in image.attrib["geometry"].split(":"))
    dtype = {"UInt8": "<u1", "UInt16": "<u2", "UInt32": "<u4", "Float32": "<f4", "Float64": "<f8"}[
        image.attrib.get("sampleFormat", "UInt16")
    ]
    kind, position, size = image.attrib["location"].split(":")
    if kind != "attachment":
        raise FrameError("only attached XISF pixels are supported")
    payload = content[int(position) : int(position) + int(size)]
    compression = image.attrib.get("compression")
    if compression:
        codec = compression.split(":")[0]
        if codec != "zlib":
            raise FrameError(f"XISF compression {codec} is not supported")
        payload = zlib.decompress(payload)
    planes = channels[0] if channels else 1
    data = np.frombuffer(payload, dtype=dtype, count=width * height * planes).reshape((planes, height, width))
    return data[0].astype(np.float32), header
