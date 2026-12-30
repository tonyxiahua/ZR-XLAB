/* SPDX-License-Identifier: GPL-2.0-or-later */
/*
 * Private, opt-in input consistency check for the ZR PHOTO menu host.
 * Include from hw/core/loader.c, after the Rom type and its queue.
 * Only loader-owned bytes are read. No guest address is dereferenced.
 */
#ifndef NIKON_XLAB_REGISTRATION_H
#define NIKON_XLAB_REGISTRATION_H

static bool xlab_registered(Object *obj, Error **errp)
{
    /* This read-only instance property is installed only on success. */
    return true;
}

static bool xlab_registration_check(void)
{
    static const char tag[] = "ZR-XLAB-menu-roms/1\n";
    static const char main_sha[] =
        "3816aedfb282d43a789621a7ace741ef3c2696ea318c35a29f2fdac214682978";
    const char *expected = g_getenv("ZR_XLAB_MENU_ROMS");
    const char *kernel;
    const Rom *ordered[11];
    Rom *r;
    Object *machine;
    CPUState *cpu;
    g_autoptr(GChecksum) sum = NULL;
    uint64_t end = 0, resources = 0;
    size_t count = 0, kernels = 0;

    if (!expected) {
        return true;
    }
    machine = qdev_get_machine();
    cpu = first_cpu;
    if (strlen(expected) != 64 || !cpu || !cpu->as ||
        !object_dynamic_cast(machine, MACHINE_TYPE_NAME("nikon-zr-lab"))) {
        return false;
    }
    kernel = MACHINE(machine)->kernel_filename;
    if (!kernel || !g_path_is_absolute(kernel)) {
        return false;
    }

    /* QEMU orders primarily by AddressSpace. Compare the union by address
     * without disturbing its queue or replacing its overlap checks. */
    QTAILQ_FOREACH(r, &roms, next) {
        size_t pos = count;

        if (count == ARRAY_SIZE(ordered) || !r->name || !r->path ||
            !g_path_is_absolute(r->name) || strcmp(r->name, r->path) ||
            r->mr || r->fw_file || r->fw_dir || r->mapped_file ||
            !r->data || !r->datasize || r->datasize != r->romsize ||
            r->addr > UINT64_MAX - r->datasize) {
            return false;
        }
        while (pos && ordered[pos - 1]->addr > r->addr) {
            ordered[pos] = ordered[pos - 1];
            pos--;
        }
        ordered[pos] = r;
        count++;
    }
    if (count != ARRAY_SIZE(ordered)) {
        return false;
    }

    sum = g_checksum_new(G_CHECKSUM_SHA256);
    g_checksum_update(sum, (const guchar *)tag, sizeof(tag) - 1);
    for (size_t i = 0; i < count; i++) {
        const Rom *slot = ordered[i];
        bool main_image = !strcmp(slot->name, kernel);
        g_autofree char *path = NULL;
        g_autofree char *data = NULL;
        g_autofree char *row = NULL;

        if (slot->addr < end) {
            return false;
        }
        end = slot->addr + slot->datasize;
        if (main_image) {
            if (kernels++ || slot->addr != 0x40160000 ||
                slot->datasize != 89067221 || slot->as != &address_space_memory) {
                return false;
            }
        } else {
            if (slot->as != cpu->as || slot->datasize > 7995648) {
                return false;
            }
            resources += slot->datasize;
        }
        path = g_compute_checksum_for_string(G_CHECKSUM_SHA256, slot->name, -1);
        data = g_compute_checksum_for_data(G_CHECKSUM_SHA256, slot->data,
                                           slot->datasize);
        if (main_image && strcmp(data, main_sha)) {
            return false;
        }
        row = g_strdup_printf("%c %016" PRIx64 " %016" PRIx64 " %s %s\n",
                              main_image ? 'K' : 'R', (uint64_t)slot->addr,
                              (uint64_t)slot->datasize, path, data);
        g_checksum_update(sum, (const guchar *)row, strlen(row));
    }
    if (kernels != 1 || resources != 7995648 ||
        strcmp(expected, g_checksum_get_string(sum))) {
        return false;
    }
    object_property_add_bool(machine, "xlab-zr-registered-v1", xlab_registered,
                             NULL);
    return true;
}

#endif
