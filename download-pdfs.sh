#!/bin/bash
# Downloads all Metal Build PDFs using the names from pdfs.json
# Usage: ./download-pdfs.sh [output_directory]

OUTPUT_DIR="${1:-downloaded-pdfs}"
JSON_FILE="$(dirname "$0")/pdfs.json"

mkdir -p "$OUTPUT_DIR"

echo "Downloading Metal Build PDFs to: $OUTPUT_DIR"
echo "============================================="

# Count total
TOTAL=$(python3 -c "import json, sys; data=json.load(open(sys.argv[1])); print(len(data))" "$JSON_FILE")
COUNT=0
SKIPPED=0
FAILED=0

while IFS=$'\t' read -r NAME URL; do
    COUNT=$((COUNT + 1))

    # Sanitize filename: replace problematic chars with underscores
    SAFE_NAME=$(echo "$NAME" | sed 's/[\/\\:*?"<>|]/_/g')
    FILENAME="${SAFE_NAME}.pdf"
    FILEPATH="$OUTPUT_DIR/$FILENAME"

    # Skip local paths, and plain http, which anyone on the way can change
    if [[ "$URL" != https://* ]]; then
        echo "[$COUNT/$TOTAL] SKIP (not an https address): $NAME"
        SKIPPED=$((SKIPPED + 1))
        continue
    fi

    # Skip if already downloaded
    if [[ -f "$FILEPATH" ]]; then
        echo "[$COUNT/$TOTAL] EXISTS: $FILENAME"
        continue
    fi

    echo "[$COUNT/$TOTAL] Downloading: $NAME"
    # Save under a temporary name, so an interrupted download or an error page
    # is never taken for a finished PDF
    if curl -fsSL --proto "=https" --proto-redir "=https" --connect-timeout 20 --retry 2 --max-filesize 200M \
        -o "$FILEPATH.part" -- "$URL" && [[ "$(head -c 4 "$FILEPATH.part")" == "%PDF" ]]; then
        mv "$FILEPATH.part" "$FILEPATH"
        echo "         -> Saved: $FILENAME"
    else
        echo "         -> FAILED: $NAME"
        rm -f "$FILEPATH.part"
        FAILED=$((FAILED + 1))
    fi

    # Small delay to be polite to the server
    sleep 0.5
done < <(python3 -c "
import json, sys
for item in json.load(open(sys.argv[1])):
    print(item['name'] + '\t' + item['pdf'])
" "$JSON_FILE")

echo ""
echo "============================================="
echo "Done: $SKIPPED skipped, $FAILED failed"
[[ $FAILED -eq 0 ]]
