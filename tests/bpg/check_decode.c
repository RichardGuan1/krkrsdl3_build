/* Exercise the bundled decoder with libbpg 0.9.8's own clock.bpg.
 * Use explicit checks since Release builds disable assert(). */
#include <stdio.h>
#include <libbpg.h>

int main(int argc, char **argv)
{
    unsigned char data[16384], row[150 * 4];
    BPGImageInfo info;
    BPGDecoderContext *decoder;
    FILE *input;
    int size, ok, y;
    if (argc != 2 || !(input = fopen(argv[1], "rb")))
        return 1;
    size = (int)fread(data, 1, sizeof(data), input);
    ok = feof(input) && !ferror(input) && size > BPG_DECODER_INFO_BUF_SIZE;
    fclose(input);
    if (!ok)
        return 2;

    decoder = bpg_decoder_open();
    if (!decoder)
        return 3;
    ok = bpg_decoder_decode(decoder, data, size) == 0 &&
         bpg_decoder_get_info(decoder, &info) == 0 &&
         info.width == 150 && info.height == 150 &&
         bpg_decoder_start(decoder, BPG_OUTPUT_FORMAT_RGBA32) == 0;
    for (y = 0; ok && y < 150; ++y)
        ok = bpg_decoder_get_line(decoder, row) == 0;
    bpg_decoder_close(decoder);
    if (!ok)
        return 4;

    decoder = bpg_decoder_open();
    if (!decoder)
        return 5;
    ok = bpg_decoder_decode(decoder, data, BPG_DECODER_INFO_BUF_SIZE) < 0;
    bpg_decoder_close(decoder);
    if (!ok)
        return 6;
    puts("BPG: decoded 150x150 RGBA, rejected truncated frame");
    return 0;
}
