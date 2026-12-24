# Rights and licenses

This is an independent project for research and learning. Nikon and RED have not sponsored, endorsed or supplied it. Product names identify what the software works with and belong to their owners.

The repository contains no camera firmware, no data copied from a camera or its firmware, no keys, no firmware update and no tool to decrypt or install firmware. Users supply their own files. The licenses below do not give any rights to them.

The screenshots in `docs/images` show the user interface of the camera firmware. Its design belongs to Nikon.

| Part | Origin | License |
| --- | --- | --- |
| `qemu/` overlay, `tools/build*.py`, exFAT readers in `tools/` | [WonderLantern/zr-qemu](https://github.com/WonderLantern/zr-qemu), changed for C2.00 | GPL-2.0-or-later |
| `zrui/` | port of the idea, window layout and control socket of [WonderLantern/z63ui](https://github.com/WonderLantern/z63-qemu/tree/main/z63ui). The server, page, style sheet and macOS window were written for this project. | GPL-2.0-or-later |
| Lossless 14-bit encoder in `qemu/nikon-expeed-lossless.h` and `qemu/nikon-z9-lab.c` | Copyright (C) 2026 RdWing, from RdWing/z8-qemu | GPL-2.0-or-later |
| `qemu/nikon-he-public/` | LibRaw authors including Dmitri Sotnikov, LibRaw pull request 826, commit `499bfd4c`. Changes are in the two `public-he-*.patch` files. | LGPL-2.1 (chosen from LGPL-2.1 or CDDL-1.0) |
| QEMU 10.2.4 | downloaded by the build | GPL-2.0, see `LICENSES/QEMU-LICENSE.txt` |
| x264, x265, libjpeg, glib, pixman | installed by the user | their own |
