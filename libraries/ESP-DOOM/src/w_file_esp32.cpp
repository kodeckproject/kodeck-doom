#include "w_file_esp32.h"

#include <Arduino.h>
#include <FS.h>
#include <esp_partition.h>
#include <cstring>
#include <new>

extern "C"
{
#include "z_zone.h"
}

extern fs::FS* DG_FS;

typedef struct
{
    wad_file_t wad;
    File file;
    const esp_partition_t *flash = nullptr;
} esp32_wad_file_t;

namespace {
const esp_partition_t *g_flash_wad = nullptr;
constexpr size_t SHAREWARE_IWAD_BYTES = 4196020;
uint32_t ReadLE32(const uint8_t *p) {
    return uint32_t(p[0]) | (uint32_t(p[1]) << 8) | (uint32_t(p[2]) << 16) | (uint32_t(p[3]) << 24);
}
bool FlashWadPath(const char *p) { return p && std::strcmp(p, "/doom1.wad") == 0; }
const char *FSPath(const char *path) {
    // M_FileExists uses the Arduino fs interface, whose paths are relative to its mount.
    if (path && std::strncmp(path, "/doom/", 6) == 0) return path + 5;
    return path;
}
}
extern "C"
{
int DG_InitFlashWad(void)
{
    g_flash_wad = nullptr;
    auto *part = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, (esp_partition_subtype_t)0x40, "doomwad");
    if (!part || part->size < SHAREWARE_IWAD_BYTES) return 0;
    uint8_t hdr[12];
    if (esp_partition_read(part, 0, hdr, sizeof(hdr)) != ESP_OK || std::memcmp(hdr, "IWAD", 4) != 0) return 0;
    uint32_t count = ReadLE32(hdr + 4), directory = ReadLE32(hdr + 8);
    if (!count || directory < sizeof(hdr) || uint64_t(directory) + uint64_t(count) * 16 != SHAREWARE_IWAD_BYTES) return 0;
    g_flash_wad = part;
    return 1;
}

int DG_FileExists(const char *path)
{
    if (FlashWadPath(path)) return g_flash_wad != nullptr;
    return DG_FS && path && DG_FS->exists(FSPath(path));
}

void *DG_FileOpen(const char *path)
{
    if (!DG_FS || !path) return nullptr;
    File *f = new (std::nothrow) File(DG_FS->open(FSPath(path)));
    if (!f) return nullptr;

    if (!(*f))
    {
        delete f;
        return NULL;
    }

    return f;
}

void DG_FileClose(void *handle)
{
    File *f = (File *)handle;

    f->close();

    delete f;
}

size_t DG_FileRead(void *handle, void *buffer, size_t len)
{
    return ((File *)handle)->read((uint8_t *)buffer, len);
}

int DG_FileSeek(void *handle, unsigned int offset)
{
    return ((File *)handle)->seek(offset);
}

unsigned int DG_FileSize(void *handle)
{
    return ((File *)handle)->size();
}

}

static wad_file_t* W_ESP32_OpenFile(char* path)
{
    if (FlashWadPath(path) && g_flash_wad)
    {
        auto *result = new (std::nothrow) esp32_wad_file_t();
        if (!result) return nullptr;
        result->wad.file_class = &esp32_wad_file;
        // Let DOOM retain mutable copies of cached data rather than expose flash-mapped bytes.
        result->wad.mapped = nullptr;
        result->wad.length = SHAREWARE_IWAD_BYTES;
        result->flash = g_flash_wad;
        return &result->wad;
    }
    if (DG_FS == nullptr)
    {
        Serial.println("DG_FS == NULL");
        return nullptr;
    }

    File file = DG_FS->open(FSPath(path));
    if (!file)
    {
        Serial.println("OPEN FAILED");
        return nullptr;
    }
    
    esp32_wad_file_t *result = new (std::nothrow) esp32_wad_file_t();

    if (!result)
    {
        Serial.println("malloc failed");
        return nullptr;
    }

    result->wad.file_class = &esp32_wad_file;
    result->wad.mapped = NULL;
    result->wad.length = file.size();
    result->file = file;

    Serial.printf("OK (%u bytes)\n", result->wad.length);

    return &result->wad;
}

static void W_ESP32_CloseFile(wad_file_t* wad)
{
    esp32_wad_file_t *f = (esp32_wad_file_t *)wad;

    f->file.close();

    delete f;
}

static size_t W_ESP32_Read(
    wad_file_t* wad,
    unsigned int offset,
    void* buffer,
    size_t len)
{
    esp32_wad_file_t* f = (esp32_wad_file_t*)wad;

    if (offset >= wad->length) return 0;
    if (len > wad->length - offset) len = wad->length - offset;
    if (f->flash) return esp_partition_read(f->flash, offset, buffer, len) == ESP_OK ? len : 0;
    if (!f->file.seek(offset)) return 0;

    return f->file.read((uint8_t*)buffer, len);
}

extern "C"
{

wad_file_class_t esp32_wad_file =
{
    W_ESP32_OpenFile,
    W_ESP32_CloseFile,
    W_ESP32_Read
};

}