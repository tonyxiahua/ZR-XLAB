/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Host-side ZR recording experiment. No camera binary interface. */
#ifndef NIKON_XLAB_MAIN10_H
#define NIKON_XLAB_MAIN10_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* One pair of output lines in a validated, even-phase RGGB scene. The source
 * has pitch samples per line, black 0, white 16383, linear Rec.709/sRGB
 * primaries. top and bottom each point to a full pair of input lines.
 * sx[width] names the even, absolute column of each cell. Each destination
 * is separate, tightly packed, low 10 bits in host uint16_t. y has 2*width
 * entries, uv has width entries. On false discard the entire scratch frame.
 * No access to display planes, RAW storage or the firmware update package. */
bool zr_xlab_slog3_pair(const uint16_t *top, const uint16_t *bottom,
                        unsigned pitch, const unsigned *sx, unsigned width,
                        uint16_t *y, uint16_t *uv);

#ifdef __cplusplus
}
#endif
#endif
