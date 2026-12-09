/* The simulator dumps this range with --signature. Keep it outside .bss so
   exporting results does not add a zero-initialization loop at startup, and
   before .dram so the runtime's _edram heap boundary includes this buffer. */
SECTIONS {
    .results (NOLOAD) : ALIGN(8) {
        begin_signature = .;
        KEEP(*(.results))
        end_signature = .;
    } >L3
} INSERT BEFORE .dram;
