# Offline, single-file viewer. Compile and check syntax without opening the UI.
# From dev/c200/menu-review: make -f build.mk OUT="$(mktemp -d)"
TSC ?= tsc
NODE ?= node
OUT ?= build
SOURCES := capture.ts review.ts screen.ts
FLAGS := --strict --noUncheckedIndexedAccess --noImplicitReturns --noUnusedLocals \
         --noUnusedParameters --exactOptionalPropertyTypes --noFallthroughCasesInSwitch \
         --noEmitOnError --newLine lf --target ES2022 --lib DOM,DOM.Iterable,ES2022 --module none

.PHONY: all
all: $(OUT)/review.html

$(OUT):
	mkdir -p "$@"

$(OUT)/review.js: $(SOURCES) build.mk | $(OUT)
	$(TSC) $(FLAGS) --outFile "$@" $(SOURCES)
	$(NODE) --check "$@"

$(OUT)/review.html: index.html review.css $(OUT)/review.js build.mk
	@set -eu; \
	test ! -e "$@.new"; \
	! grep -Eiq '</script' "$(OUT)/review.js" || exit 1; \
	! grep -Eiq '</style' review.css || exit 1; \
	css=$$(openssl dgst -sha256 -binary review.css | openssl base64 -A); \
	js=$$(openssl dgst -sha256 -binary "$(OUT)/review.js" | openssl base64 -A); \
	test "$${#css}" = 44 && test "$${#js}" = 44 || exit 1; \
	{ sed -e '/<link rel="stylesheet"/,$$d' \
	      -e "s|style-src 'self'|style-src 'sha256-$$css'|" \
	      -e "s|script-src 'self'|script-src 'sha256-$$js'|" index.html; \
	  printf '  <style>'; cat review.css; printf '</style>\n'; \
	  sed -n '/<\/head>/,/<\/body>/p' index.html | sed '$$d'; \
	  printf '  <script>'; cat "$(OUT)/review.js"; printf '</script>\n</body>\n</html>\n'; \
	} >"$@.new"; \
	grep -q "script-src 'sha256-$$js'" "$@.new"; \
	grep -q "style-src 'sha256-$$css'" "$@.new"; \
	grep -q '<main>' "$@.new"; \
	mv "$@.new" "$@"
