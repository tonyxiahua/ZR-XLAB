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
PARTS := zr_log zr_frame zr_preroll zr_gain zr_share zr_text zr_iso zr_control
OBJECTS := $(addprefix $(OUT)/,$(addsuffix .o,$(PARTS)))
LIBRARY := $(OUT)/libzr_c200_features.a
HEADERS := $(COLOUR)/zr_log.h $(wildcard $(CAPTURE)/*.h $(MOD)/*.h $(MOD)/*.inc)
vpath %.cpp $(COLOUR) $(CAPTURE) $(MOD)

.PHONY: all verify headers colour-check
all: verify

$(OUT):
	mkdir -p "$@"

$(OUT)/%.o: %.cpp $(HEADERS) $(MOD)/build.mk | $(OUT)
	$(CLANGXX) $(CPPFLAGS_ZR) -c "$<" -o "$@"

headers:
	$(CLANGCC) $(COMMON) -std=c11 -x c -fsyntax-only "$(MOD)/zr_control.h"

$(LIBRARY): $(OBJECTS)
	test ! -e "$@.tmp"
	$(ARCHIVER) rcsD "$@.tmp" $(OBJECTS)
	mv -f "$@.tmp" "$@"

# Make both internal constexpr implementations visible to the compiler only.
# This translation unit is neither emitted nor linked into the library.
colour-check: $(COLOUR)/zr_log.cpp $(MOD)/zr_control.cpp $(MOD)/zr_colour_check.inc | $(OUT)
	cat $^ > "$(OUT)/colour-check.cpp"
	$(CLANGXX) $(CPPFLAGS_ZR) -I$(COLOUR) -I$(MOD) -fsyntax-only "$(OUT)/colour-check.cpp"

verify: headers colour-check $(LIBRARY)
	$(LLD) -r --fatal-warnings --whole-archive "$(LIBRARY)" --no-whole-archive -o "$(OUT)/combined.o"
	$(NM_TOOL) --undefined-only "$(OUT)/combined.o" > "$(OUT)/undefined.txt"
	test ! -s "$(OUT)/undefined.txt"
