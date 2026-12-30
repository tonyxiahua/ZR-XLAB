# Compile and inspect only. No executable, device access or installation target.
# From the directory containing dev/: make -f dev/c200/integrated/build.mk
CLANGXX ?= clang++
CLANGCC ?= clang
ARCHIVER ?= llvm-ar
LLD ?= ld.lld
NM_TOOL ?= llvm-nm
OUT ?= build/zr-integrated
MOD := dev/c200/integrated
COLOUR := dev/c200/color
CAPTURE := dev/c200/capture
COMMON := --target=aarch64-none-elf -mgeneral-regs-only -ffreestanding -Wall -Wextra \
          -Werror -Wconversion -Wshadow -pedantic-errors -fno-stack-protector \
          -fno-unwind-tables -fno-asynchronous-unwind-tables -O2
CPPFLAGS_ZR := $(COMMON) -std=c++17 -fno-exceptions -fno-rtti
PARTS := zr_log zr_frame zr_preroll zr_gain zr_share zr_text zr_iso zr_control zr_burst zr_sequence10
OBJECTS := $(addprefix $(OUT)/,$(addsuffix .o,$(PARTS)))
LIBRARY := $(OUT)/libzr_c200_features.a
HEADERS := $(COLOUR)/zr_log.h $(wildcard $(CAPTURE)/*.h $(CAPTURE)/*.inc $(MOD)/*.h $(MOD)/*.inc)
vpath %.cpp $(COLOUR) $(CAPTURE) $(MOD)

.PHONY: all verify headers colour-check
all: verify

$(OUT):
	mkdir -p "$@"

$(OUT)/%.o: %.cpp $(HEADERS) $(MOD)/build.mk | $(OUT)
	$(CLANGXX) $(CPPFLAGS_ZR) -c "$<" -o "$@"

headers:
	$(CLANGCC) $(COMMON) -std=c11 -x c -fsyntax-only "$(MOD)/zr_control.h" "$(MOD)/zr_bayer.h" "$(MOD)/zr_pair10.h" "$(MOD)/zr_scale10.h" "$(MOD)/zr_burst.h" "$(MOD)/zr_cine.h" "$(MOD)/zr_native_menu.h" "$(MOD)/zr_record10.h" "$(MOD)/zr_sequence10.h" "$(MOD)/zr_language_names.h"

$(LIBRARY): $(OBJECTS)
	test ! -e "$@.tmp"
	$(ARCHIVER) rcsD "$@.tmp" $(OBJECTS)
	mv -f "$@.tmp" "$@"

# Make internal constexpr implementations visible to the compiler only.
# This translation unit is neither emitted nor linked into the library.
colour-check: $(COLOUR)/zr_log.cpp $(MOD)/zr_gain.cpp $(MOD)/zr_control.cpp \
              $(MOD)/zr_colour_check.inc $(MOD)/zr_gain_colour_check.inc \
              $(MOD)/zr_bayer_colour_check.inc $(MOD)/zr_pair10_colour_check.inc \
              $(MOD)/zr_scale10_colour_check.inc $(MOD)/zr_cine_colour_check.inc | $(OUT)
	cat $^ > "$(OUT)/colour-check.cpp"
	$(CLANGXX) $(CPPFLAGS_ZR) -DZR_SCALE_EXTENDED_CHECKS -fconstexpr-steps=12000000 \
	          -I$(COLOUR) -I$(MOD) -fsyntax-only "$(OUT)/colour-check.cpp"

verify: headers colour-check $(LIBRARY)
	$(LLD) -r --fatal-warnings --whole-archive "$(LIBRARY)" --no-whole-archive -o "$(OUT)/combined.o"
	$(NM_TOOL) --undefined-only "$(OUT)/combined.o" > "$(OUT)/undefined.txt"
	test ! -s "$(OUT)/undefined.txt"
	$(CLANGCC) $(COMMON) -std=c11 -I$(MOD) -c "$(MOD)/zr_abi_refs.c" -o "$(OUT)/abi-refs.o"
	$(LLD) -r --fatal-warnings "$(OUT)/abi-refs.o" "$(LIBRARY)" -o "$(OUT)/abi-checked.o"
	$(NM_TOOL) --undefined-only "$(OUT)/abi-checked.o" > "$(OUT)/abi-unknown.txt"
	test ! -s "$(OUT)/abi-unknown.txt"
