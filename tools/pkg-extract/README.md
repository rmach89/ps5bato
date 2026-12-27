# ps5-pkg-extract

Unpacks fake (fpkg) PS4 and PS5 packages, games, updates and DLC, into folders, for the PS5 on Batocera add-on.
It uses the package reader of [SharpEmu](https://github.com/sharpemu/sharpemu) and is licensed the same way,
GPL-2.0-or-later.

Retail packages are encrypted with the console's keys and cannot be read.

GitHub builds it (`.github/workflows/pkg-extract.yml`) inside a SharpEmu checkout and publishes it as a
`pkg-extract-*` release, which the add-on downloads, checked against GitHub's checksum, the first time it is needed.

    ps5-pkg-extract info <file.pkg>
    ps5-pkg-extract extract <file.pkg> <folder>
