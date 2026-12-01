# -*- coding: utf-8 -*-
# Arabic font discovery using Python standard library only.

import os
import struct

ARABIC_CORE = tuple(range(0x0621, 0x064B))
ARABIC_REQUIRED = (0x0627, 0x0628, 0x062A, 0x062C, 0x062D, 0x062F,
                   0x0631, 0x0633, 0x0634, 0x0639, 0x0641, 0x0642,
                   0x0644, 0x0645, 0x0646, 0x0647, 0x0648, 0x064A)
FONT_EXTENSIONS = (".ttf", ".otf")
SKIP_DIRECTORIES = ("/proc", "/sys", "/dev", "/run", "/tmp")


def _u16(data, offset):
    if offset < 0 or offset + 2 > len(data):
        return 0
    return struct.unpack_from(">H", data, offset)[0]


def _u32(data, offset):
    if offset < 0 or offset + 4 > len(data):
        return 0
    return struct.unpack_from(">I", data, offset)[0]


def _is_skipped(path):
    path = os.path.normpath(path)
    for skip in SKIP_DIRECTORIES:
        if path == skip or path.startswith(skip + os.sep):
            return True
    return False


def _cmap_glyphs(data, table_offset, table_length, codepoints):
    found = set()
    if table_length < 4 or table_offset + table_length > len(data):
        return found
    count = _u16(data, table_offset + 2)
    records = []
    for index in range(count):
        record = table_offset + 4 + (index * 8)
        if record + 8 > table_offset + table_length:
            break
        platform = _u16(data, record)
        encoding = _u16(data, record + 2)
        relative = _u32(data, record + 4)
        subtable = table_offset + relative
        fmt = _u16(data, subtable)
        if platform == 0 or (platform == 3 and encoding in (1, 10)):
            records.append((fmt, subtable))
    for fmt, pos in records:
        if fmt == 4:
            length = _u16(data, pos + 2)
            end = min(pos + length, table_offset + table_length)
            segments = _u16(data, pos + 6) // 2
            if not segments or pos + 16 + segments * 8 > end:
                continue
            end_base = pos + 14
            start_base = end_base + segments * 2 + 2
            delta_base = start_base + segments * 2
            range_base = delta_base + segments * 2
            for cp in codepoints:
                if cp > 0xFFFF:
                    continue
                for seg in range(segments):
                    end_code = _u16(data, end_base + seg * 2)
                    start_code = _u16(data, start_base + seg * 2)
                    if start_code <= cp <= end_code:
                        delta = _u16(data, delta_base + seg * 2)
                        range_offset = _u16(data, range_base + seg * 2)
                        if range_offset == 0:
                            glyph = (cp + delta) & 0xFFFF
                        else:
                            glyph_pos = range_base + seg * 2 + range_offset + (cp - start_code) * 2
                            glyph = _u16(data, glyph_pos) if glyph_pos + 2 <= end else 0
                            if glyph:
                                glyph = (glyph + delta) & 0xFFFF
                        if glyph:
                            found.add(cp)
                        break
        elif fmt in (12, 13):
            length = _u32(data, pos + 4)
            end = min(pos + length, table_offset + table_length)
            groups = _u32(data, pos + 12)
            if groups > 200000 or pos + 16 + groups * 12 > end:
                continue
            for group in range(groups):
                entry = pos + 16 + group * 12
                first = _u32(data, entry)
                last = _u32(data, entry + 4)
                glyph = _u32(data, entry + 8)
                if last < first:
                    continue
                for cp in codepoints:
                    if first <= cp <= last:
                        glyph_id = glyph if fmt == 13 else glyph + cp - first
                        if glyph_id:
                            found.add(cp)
    return found


def isArabicFont(filename):
    try:
        if not os.path.isfile(filename) or os.path.splitext(filename)[1].lower() not in FONT_EXTENSIONS:
            return False
        handle = open(filename, "rb")
        try:
            header = handle.read(12)
            if len(header) < 12 or header[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true", b"typ1"):
                return False
            table_count = _u16(header, 4)
            if not table_count or table_count > 4096:
                return False
            directory = handle.read(table_count * 16)
            if len(directory) < table_count * 16:
                return False
            cmap_offset = None
            cmap_length = None
            for index in range(table_count):
                record = index * 16
                if directory[record:record + 4] == b"cmap":
                    cmap_offset = _u32(directory, record + 8)
                    cmap_length = _u32(directory, record + 12)
                    break
            if cmap_offset is None or not cmap_length or cmap_length > 8 * 1024 * 1024:
                return False
            handle.seek(cmap_offset)
            cmap_data = handle.read(cmap_length)
        finally:
            handle.close()
        if len(cmap_data) != cmap_length:
            return False
        glyphs = _cmap_glyphs(cmap_data, 0, len(cmap_data), ARABIC_CORE + ARABIC_REQUIRED)
        return len(glyphs.intersection(ARABIC_CORE)) >= 21 and len(glyphs.intersection(ARABIC_REQUIRED)) >= 12
    except Exception:
        return False


def _font_label(filename):
    return os.path.splitext(os.path.basename(filename))[0]


def scanFontDirectory(directory):
    choices = []
    try:
        names = os.listdir(directory)
    except Exception:
        return choices
    for name in names:
        if os.path.splitext(name)[1].lower() not in FONT_EXTENSIONS:
            continue
        filename = os.path.join(directory, name)
        if isArabicFont(filename):
            choices.append((filename, _font_label(filename)))
    choices.sort(key=lambda item: item[1].lower())
    return choices


def scanArabicFonts(root="/", extra_directories=None):
    found = {}
    roots = [root]
    if extra_directories:
        roots.extend(extra_directories)
    for scan_root in roots:
        if not scan_root or not os.path.isdir(scan_root):
            continue
        for current, directories, files in os.walk(scan_root, topdown=True, followlinks=False):
            current_real = os.path.realpath(current)
            if _is_skipped(current_real):
                directories[:] = []
                continue
            kept = []
            for directory in directories:
                candidate = os.path.join(current, directory)
                real = os.path.realpath(candidate)
                if _is_skipped(real) or os.path.islink(candidate):
                    continue
                kept.append(directory)
            directories[:] = kept
            for name in files:
                if os.path.splitext(name)[1].lower() not in FONT_EXTENSIONS:
                    continue
                filename = os.path.join(current, name)
                try:
                    resolved = os.path.realpath(filename)
                    if resolved in found or not os.path.isfile(resolved):
                        continue
                    if isArabicFont(resolved):
                        found[resolved] = (resolved, _font_label(resolved))
                except Exception:
                    pass
    result = list(found.values())
    result.sort(key=lambda item: item[1].lower())
    return result
