#!/bin/sh
# Builds emerald_text_libretro_android.so with devkitA64 (no NDK here). The stubs only name the Android libraries to load.
set -e
cd "$(dirname "$0")"
CC="C:/devkitPro/devkitA64/bin/aarch64-none-elf-gcc"
O="-O2 -Wall -fPIC -ffixed-x18 -fno-stack-protector -fvisibility=default -nostdlib -shared -Wl,-z,max-page-size=16384,--hash-style=both,-soname"
mkdir -p out
echo 'void *memcpy(){return 0;} int memcmp(){return 0;} void *memset(){return 0;} int socket(){return 0;} int close(){return 0;} long sendto(){return 0;} void abort(){for(;;);}' > out/c.c
echo 'void *dlopen(){return 0;} void *dlsym(){return 0;} char *dlerror(){return 0;}' > out/dl.c
echo 'int __android_log_print(){return 0;}' > out/log.c
for l in c dl log; do $CC $O,lib$l.so -fno-builtin -w -o out/lib$l.so out/$l.c; done
$CC $O,emerald_text_libretro_android.so -s -Wl,--no-undefined,--build-id=none -o emerald_text_libretro_android.so core.c -Lout -lc -ldl -llog
rm -rf out; ls -l emerald_text_libretro_android.so
