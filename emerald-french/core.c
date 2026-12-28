/* libretro wrapper around the installed mGBA core, for French Emerald and Korean FireRed. After each frame it looks at the game's text printers and sends the
 * message being typed to Dual Screen (UDP 127.0.0.1:51867). It only reads: nothing in the game or save is changed.
 * Built without the NDK, so the few bionic functions used are declared here. */
#include "../mario64-stats/libretro.h"
void *dlopen(const char *, int); void *dlsym(void *, const char *); char *dlerror(void);
int socket(int, int, int); int close(int); long sendto(int, const void *, size_t, int, const void *, unsigned);
int __android_log_print(int, const char *, const char *, ...); void abort(void) __attribute__((noreturn));
void *memcpy(void *, const void *, size_t); int memcmp(const void *, const void *, size_t); void *memset(void *, int, size_t);

static void *core;
static int sender = -1;
static unsigned quiet, frames, printers; /* printers: where sTextPrinters is in EWRAM */
static uint8_t game; /* as in GAMES in Pokemon.java */
static struct { const uint8_t *data; size_t size; } ewram, iwram, rom, palette;

static void *original(const char *name)
{
    if (!core) core = dlopen("/data/user/0/com.retroarch.aarch64/cores/mgba_libretro_android.so", 2);
    void *symbol = core ? dlsym(core, name) : NULL;
    if (!symbol) { __android_log_print(6, "EmeraldText", "%s: %s", name, dlerror()); abort(); }
    return symbol;
}

#define FORWARD(result, name, parameters, arguments) \
    result name parameters { \
        static __typeof__(&name) invoke; \
        if (!invoke) invoke = (__typeof__(invoke)) original(#name); \
        return invoke arguments; \
    }
FORWARD(void, retro_set_video_refresh, (retro_video_refresh_t cb), (cb))
FORWARD(void, retro_set_audio_sample, (retro_audio_sample_t cb), (cb))
FORWARD(void, retro_set_audio_sample_batch, (retro_audio_sample_batch_t cb), (cb))
FORWARD(void, retro_set_input_poll, (retro_input_poll_t cb), (cb))
FORWARD(void, retro_set_input_state, (retro_input_state_t cb), (cb))
FORWARD(void, retro_init, (void), ())
FORWARD(void, retro_deinit, (void), ())
FORWARD(unsigned, retro_api_version, (void), ())
FORWARD(void, retro_get_system_info, (struct retro_system_info *info), (info))
FORWARD(void, retro_get_system_av_info, (struct retro_system_av_info *info), (info))
FORWARD(void, retro_set_controller_port_device, (unsigned port, unsigned device), (port, device))
FORWARD(void, retro_reset, (void), ())
FORWARD(size_t, retro_serialize_size, (void), ())
FORWARD(bool, retro_serialize, (void *data, size_t len), (data, len))
FORWARD(bool, retro_unserialize, (const void *data, size_t len), (data, len))
FORWARD(void, retro_cheat_reset, (void), ())
FORWARD(void, retro_cheat_set, (unsigned index, bool enabled, const char *code), (index, enabled, code))
FORWARD(bool, retro_load_game_special, (unsigned type, const struct retro_game_info *info, size_t count), (type, info, count))
FORWARD(unsigned, retro_get_region, (void), ())
FORWARD(void *, retro_get_memory_data, (unsigned id), (id))
FORWARD(size_t, retro_get_memory_size, (unsigned id), (id))

/* mGBA tells the frontend where the GBA's memory is. Listen in on that. */
static retro_environment_t frontend;
static bool environment(unsigned command, void *data)
{
    if (command == RETRO_ENVIRONMENT_SET_MEMORY_MAPS && data) {
        const struct retro_memory_map *map = data;
        for (unsigned i = 0; i < map->num_descriptors; i++) {
            const struct retro_memory_descriptor *d = &map->descriptors[i];
            const uint8_t *p = d->ptr ? (const uint8_t *) d->ptr + d->offset : NULL;
            if (d->start == 0x02000000) { ewram.data = p; ewram.size = d->len; }
            if (d->start == 0x03000000) { iwram.data = p; iwram.size = d->len; }
            if (d->start == 0x05000000) { palette.data = p; palette.size = d->len; }
            if (d->start == 0x08000000) { rom.data = p; rom.size = d->len; }
        }
    }
    return frontend(command, data);
}
void retro_set_environment(retro_environment_t cb)
{
    void (*set)(retro_environment_t) = original("retro_set_environment");
    frontend = cb;
    set(environment);
}

enum { PRINTERS = 32, SIZE = 0x24, BEFORE = 8, LONGEST = 1200 };
static struct { uint32_t start, last; } seen[PRINTERS];

bool retro_load_game(const struct retro_game_info *game)
{
    bool (*load)(const struct retro_game_info *) = original("retro_load_game");
    memset(&ewram, 0, sizeof ewram); memset(&iwram, 0, sizeof iwram); memset(&rom, 0, sizeof rom); memset(&palette, 0, sizeof palette);
    memset(seen, 0, sizeof seen);
    if (!load(game)) return false;
    frames = 0;
    return true;
}

void retro_unload_game(void)
{
    if (sender >= 0) close(sender);
    sender = -1;
    void (*unload)(void) = original("retro_unload_game");
    unload();
}

/* mGBA only announces its memory once the game is running. */
static void begin(void)
{
    static const uint8_t oak[] = {0x3d, 0x72, 0x00, 0x3b, 0xc8, 0x37, 0x48, 0x3c, 0xd8, 0x38, 0xab, 0xff}; /* Korean text in a ROM whose header still says US FireRed 1.1 */
    bool french = rom.size > 0xb0 && !memcmp(rom.data + 0xac, "BPEF", 4);
    bool korean = rom.size > 0xa373ac + sizeof oak && !memcmp(rom.data + 0xac, "BPRE", 4) && rom.data[0xbc] == 1 && !memcmp(rom.data + 0xa373ac, oak, sizeof oak);
    game = korean; printers = korean ? 0x20034 : 0x201b0;
    if ((french || korean) && ewram.data && ewram.size >= 0x40000 && iwram.data && iwram.size >= 0x8000) sender = socket(2, 2 | 02000000, 0); /* AF_INET, SOCK_DGRAM | SOCK_CLOEXEC */
    __android_log_print(4, "EmeraldText", "french=%d korean=%d ewram=%d rom=%d socket=%d", french, korean, (int) ewram.size, (int) rom.size, sender);
}

/* Host pointer for a GBA address, and how many bytes follow it. */
static const uint8_t *at(uint32_t address, size_t *left)
{
    uint32_t offset = address & 0xffffff;
    const uint8_t *data = NULL; size_t size = 0;
    if (address >> 24 == 2) { data = ewram.data; size = ewram.size; }
    if (address >> 24 == 3) { data = iwram.data; size = iwram.size; }
    if (address >> 24 == 8) { data = rom.data; size = rom.size; }
    if (!data || offset < BEFORE || offset >= size) return NULL;
    *left = size - offset;
    return data + offset;
}

/* The window frame chosen in the game's options, 0 being the first. In FireRed, +128 when the message box is a signpost. */
static uint8_t frame(void)
{
    uint32_t save; size_t left;
    memcpy(&save, iwram.data + (game ? 0x500c : 0x5d90), 4); /* gSaveBlock2Ptr */
    const uint8_t *options = at(save + 0x14, &left);
    uint8_t chosen = options ? options[0] >> 3 : 0;
    /* colours 11 to 15 of the message box in use: the signpost's, or the usual ones? */
    bool sign = game && palette.data && palette.size >= 0x200 && !memcmp(palette.data + 0x1f6, rom.data + 0x471e82, 10);
    return chosen + 128 * sign;
}

/* "PKFR", version, game, position in the text (big-endian 16), frame, the 8 bytes before the text, the text up to its 0xFF. */
static void send_text(uint32_t start, unsigned position)
{
    static uint8_t packet[9 + BEFORE + LONGEST] = {'P', 'K', 'F', 'R', 2};
    static const uint8_t local[16] = {2, 0, 51867 >> 8, 51867 & 255, 127, 0, 0, 1}; /* sockaddr_in */
    size_t length = 9, left;
    const uint8_t *text = start ? at(start, &left) : NULL;
    packet[5] = game; packet[6] = position >> 8; packet[7] = position; packet[8] = frame();
    if (text) {
        memcpy(packet + length, text - BEFORE, BEFORE); length += BEFORE;
        for (size_t i = 0; i < left && i < LONGEST; i++) if ((packet[length++] = text[i]) == 0xff) break;
    }
    sendto(sender, packet, length, 0x40, local, sizeof local); /* MSG_DONTWAIT */
    quiet = 0;
}

void retro_run(void)
{
    static void (*run)(void);
    if (!run) run = original("retro_run");
    run();
    if (++frames == 10) begin();
    if (sender < 0) return;
    quiet++;
    for (int i = 0; i < PRINTERS; i++) {
        const uint8_t *printer = ewram.data + printers + i * SIZE;
        uint32_t now; memcpy(&now, printer, 4);
        size_t left;
        if (printer[0x1b] != 1 || !at(now, &left)) { seen[i].start = 0; continue; }
        bool fresh = !seen[i].start || now < seen[i].last || now > seen[i].last + 64;
        if (fresh) seen[i].start = now;
        bool moved = now != seen[i].last;
        seen[i].last = now;
        /* state 2: waiting for a button before clearing the box. The position is already past the page mark. */
        unsigned position = now - seen[i].start - (printer[0x1c] == 2 && now > seen[i].start);
        if (fresh || moved || quiet >= 30) send_text(seen[i].start, position);
    }
    if (quiet >= 60) send_text(0, 0); /* the game is open, nothing is being typed */
}
