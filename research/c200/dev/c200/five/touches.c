/* SPDX-License-Identifier: GPL-2.0-or-later
 * Single-threaded system TCG only. Collect counts for a fixed, public list
 * of external device ranges. Never request memory values, PCs or registers.
 */
#include <qemu-plugin.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

typedef struct {
    uint64_t first, limit;
    unsigned char *seen;
    uint64_t reads, bytes, distinct, stores;
} Bank;

static Bank regions[] = {
#include "zones.inc"
};
#define COUNT (sizeof(regions) / sizeof(regions[0]))
static int output = -1;
static uint64_t skipped;

static void access_count(unsigned cpu, qemu_plugin_meminfo_t info, uint64_t va, void *opaque)
{
    struct qemu_plugin_hwaddr *h = qemu_plugin_get_hwaddr(info, va);
    if (h == NULL) {
        skipped++;
        return;
    }
    uint64_t begin = qemu_plugin_hwaddr_phys_addr(h);
    if (begin >= regions[COUNT-1].limit) {
        return;
    }
    unsigned shift = qemu_plugin_mem_size_shift(info);
    if (shift > 6) {
        skipped++;
        return;
    }
    uint64_t end = begin + (UINT64_C(1) << shift);
    if (end <= regions[0].first) {
        return;
    }
    /* Count the intersection even for a load across two logical parts. */
    for (size_t i = 0; i < COUNT && end > regions[i].first; i++) {
        Bank *r = &regions[i];
        if (begin >= r->limit) {
            continue;
        }
        if (qemu_plugin_mem_is_store(info)) {
            r->stores++;
            continue;
        }
        uint64_t lo = begin > r->first ? begin - r->first : 0;
        uint64_t hi = (end < r->limit ? end : r->limit) - r->first;
        r->reads++;
        r->bytes += hi-lo;
        for (uint64_t k=lo; k<hi; k++) {
            unsigned char *p = r->seen + (k >> 3);
            unsigned bit = 1u << (k & 7);
            if (!(*p & bit)) {
                *p |= bit;
                r->distinct++;
            }
        }
    }
}

static void translate(qemu_plugin_id_t id, struct qemu_plugin_tb *tb)
{
    size_t n = qemu_plugin_tb_n_insns(tb);
    for (size_t i = 0; i < n; ++i) {
        qemu_plugin_register_vcpu_mem_cb(qemu_plugin_tb_get_insn(tb, i),
            access_count, QEMU_PLUGIN_CB_NO_REGS, QEMU_PLUGIN_MEM_RW, NULL);
    }
}

static void finish(qemu_plugin_id_t id, void *opaque)
{
    dprintf(output, "%zu %" PRIu64 "\n", (size_t)COUNT, skipped);
    for (size_t i = 0; i < COUNT; ++i) {
        Bank *r = &regions[i];
        dprintf(output, "%" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 "\n",
                r->reads, r->bytes, r->distinct, r->stores);
        free(r->seen);
    }
    close(output);
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info,
                                           int argc, char **argv)
{
    if (!info->system_emulation || strcmp(info->target_name, "aarch64") ||
        info->version.cur != QEMU_PLUGIN_VERSION || argc != 0) {
        return -1;
    }
    for (size_t i = 0; i < COUNT; ++i) {
        Bank *r = &regions[i];
        if (r->limit <= r->first || (i && r[-1].limit > r->first) ||
            r->limit - r->first > 2097152) {
            return -1;
        }
        r->seen = calloc((r->limit-r->first+7)/8, 1);
        if (!r->seen) {
            return -1;
        }
    }
    output = open("touches.txt", O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW, 0600);
    if (output < 0) {
        return -1;
    }
    qemu_plugin_register_vcpu_tb_trans_cb(id, translate);
    qemu_plugin_register_atexit_cb(id, finish, NULL);
    return 0;
}
