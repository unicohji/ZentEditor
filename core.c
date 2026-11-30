#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int patch_qoi_slot(const char *file_path, long offset, size_t max_slot_size,
                   const unsigned char *new_data, size_t new_len) {
    if (new_len > max_slot_size) return -3;
    FILE *f = fopen(file_path, "rb+");
    if (!f) return -1;

    unsigned char *slot_buf = (unsigned char *)calloc(max_slot_size, 1);
    if (!slot_buf) {
        fclose(f);
        return -1;
    }
    memcpy(slot_buf, new_data, new_len);

    if (fseek(f, offset, SEEK_SET) != 0 || fwrite(slot_buf, 1, max_slot_size, f) != max_slot_size) {
        free(slot_buf);
        fclose(f);
        return -2;
    }

    free(slot_buf);
    fclose(f);
    return 0;
}
