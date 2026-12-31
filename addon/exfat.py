# Reads files out of an exFAT disk image, without mounting it.
# SPDX-License-Identifier: GPL-2.0-or-later
"""PS5 games are also kept as exFAT disk images (.exfat): the game's folder on a small drive, in one file. This reads
such an image and copies files out. It only reads; nothing in the image is changed."""

from __future__ import annotations

import struct

FILE, STREAM, NAME = 0x85, 0xC0, 0xC1
DIRECTORY = 0x10
CHUNK = 8 * 1024 * 1024


class ImageError(ValueError):
    """The image is damaged, or is something else."""


class Entry:
    def __init__(self, name, folder, cluster, length, valid, contiguous):
        self.name, self.folder, self.cluster, self.length = name, folder, cluster, length
        self.valid, self.contiguous = valid, contiguous


class Image:
    def __init__(self, path):
        self.file = open(path, "rb")
        try:
            self.file.seek(0, 2)
            self.size = self.file.tell()
            self.start = self.find_volume()
            boot = self.read_at(self.start, 512)
            fat, _, heap, self.clusters, root = struct.unpack_from("<5I", boot, 80)
            sector, cluster = boot[108], boot[109]
            if not 9 <= sector <= 12 or sector + cluster > 25 or root < 2:
                raise ImageError("it is not a readable exFAT image")
            self.fat = self.start + (fat << sector)
            self.heap = self.start + (heap << sector)
            self.cluster_size = 1 << (sector + cluster)
            self.root = Entry("", True, root, None, None, False)
        except BaseException:
            self.file.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.file.close()

    def read_at(self, offset, length):
        self.file.seek(offset)
        data = self.file.read(length)
        if len(data) != length:
            raise ImageError("it ends too early, so it is not complete")
        return data

    def find_volume(self):
        """Where the exFAT volume starts: at the front, or in a partition."""
        def is_exfat(offset):
            self.file.seek(offset)
            return self.file.read(11)[3:] == b"EXFAT   "

        if is_exfat(0):
            return 0
        self.file.seek(0)
        first = self.file.read(512)
        starts = []
        if first[510:512] == b"\x55\xaa":
            starts += [struct.unpack_from("<I", first, 446 + 16 * n + 8)[0] * 512 for n in range(4)]
        for sector in (512, 4096):
            self.file.seek(sector)
            header = self.file.read(92)
            if header[:8] == b"EFI PART":
                table, = struct.unpack_from("<Q", header, 72)
                count, size = struct.unpack_from("<2I", header, 80)
                if size >= 128:
                    for number in range(min(count, 128)):
                        self.file.seek(table * sector + number * size)
                        entry = self.file.read(48)
                        if len(entry) == 48:
                            starts.append(struct.unpack_from("<Q", entry, 32)[0] * sector)
        for start in starts:
            if 0 < start < self.size and is_exfat(start):
                return start
        raise ImageError("it is not an exFAT image")

    def runs(self, entry):
        """[(offset, length)] of an entry's clusters, joined where they follow each other."""
        length = entry.length
        if length == 0:
            return
        cluster, left = entry.cluster, length
        if entry.contiguous:
            count = -(-length // self.cluster_size)
            if cluster < 2 or cluster + count > self.clusters + 2:
                raise ImageError("it is damaged: a file lies outside it")
            yield self.heap + (cluster - 2) * self.cluster_size, length
            return
        run_start, run, seen = cluster, 0, 0
        while left is None or left > 0:
            if not 2 <= cluster < self.clusters + 2 or seen > self.clusters:
                raise ImageError("it is damaged: a file's parts cannot be followed")
            seen += 1
            run += 1
            if left is not None:
                left -= self.cluster_size
            following = 0xFFFFFFFF
            if left is None or left > 0:
                following, = struct.unpack("<I", self.read_at(self.fat + cluster * 4, 4))
            if following != cluster + 1:
                yield self.heap + (run_start - 2) * self.cluster_size, run * self.cluster_size
                run_start, run = following, 0
                if following >= 0xFFFFFFF8:
                    if left is not None and left > 0:
                        raise ImageError("it is damaged: a file ends too early")
                    return
            cluster = following

    def chunks(self, entry):
        """The contents of a file, piece by piece. What was never written reads as zeros."""
        done = 0
        for offset, length in self.runs(entry):
            length = min(length, entry.length - done)
            while length > 0:
                step = min(length, CHUNK)
                written = max(0, min(step, entry.valid - done))
                data = self.read_at(offset, written) if written else b""
                yield data + bytes(step - written)
                offset, length, done = offset + step, length - step, done + step

    def list(self, folder):
        """The entries of a folder."""
        data = bytearray()
        for offset, length in self.runs(folder):
            if len(data) + length > 256 * 1024 * 1024:
                raise ImageError("it is damaged: a folder is too large")
            data += self.read_at(offset, length)
        found, position = [], 0
        while position + 32 <= len(data) and data[position]:
            if data[position] != FILE:
                position += 32
                continue
            more = data[position + 1]
            attributes, = struct.unpack_from("<H", data, position + 4)
            parts = [bytes(data[position + 32 * n:position + 32 * n + 32]) for n in range(1, more + 1)]
            position += 32 * (more + 1)
            if not parts or len(parts[-1]) != 32 or parts[0][0] != STREAM:
                continue
            stream = parts[0]
            name = b"".join(part[2:32] for part in parts[1:] if part[0] == NAME)[:stream[3] * 2]
            name = name.decode("utf-16-le", "replace")
            if not name or name in (".", "..") or "/" in name or "\0" in name:
                raise ImageError("it is damaged: a file has an impossible name")
            valid, = struct.unpack_from("<Q", stream, 8)
            cluster, length = struct.unpack_from("<IQ", stream, 20)
            if length > self.size:
                raise ImageError("it is damaged: a file is larger than the image")
            found.append(Entry(name, bool(attributes & DIRECTORY), cluster, length, valid, bool(stream[1] & 2)))
        return found

    def walk(self, folder):
        """(path, entry) for everything in a folder and the folders in it."""
        waiting, seen, total = [((), folder)], {folder.cluster}, 0
        while waiting:
            path, folder = waiting.pop()
            for entry in self.list(folder):
                if entry.folder and entry.length:
                    if entry.cluster in seen:
                        raise ImageError("it is damaged: a folder is inside itself")
                    seen.add(entry.cluster)
                    waiting.append(((*path, entry.name), entry))
                elif not entry.folder:
                    total += entry.length
                    if total > self.size:
                        raise ImageError("it is damaged: its files are larger than the image")
                yield (*path, entry.name), entry

    def child(self, folder, *names):
        """The file or folder at names, whatever the case, or None."""
        for name in names:
            if folder is None or not folder.folder:
                return None
            folder = next((e for e in self.list(folder) if e.name.lower() == name.lower()), None)
        return folder

    def find(self, wanted):
        """The nearest folders, at most three down, for which wanted(folder) is true."""
        level = [self.root]
        for _ in range(4):
            hits = [folder for folder in level if wanted(folder)]
            if hits:
                return hits
            level = [entry for folder in level for entry in self.list(folder)
                     if entry.folder and not entry.name.startswith((".", "$")) and entry.name != "System Volume Information"][:500]
        return []

    def extract(self, folder, target, progress=lambda done: None):
        """Copies a folder's contents into target, a new folder."""
        done = 0
        target.mkdir(parents=True)
        for path, entry in self.walk(folder):
            place = target.joinpath(*path)
            if entry.folder:
                place.mkdir()
                continue
            with open(place, "xb") as output:
                for data in self.chunks(entry):
                    output.write(data)
                    done += len(data)
                    progress(done)
                progress(done)
