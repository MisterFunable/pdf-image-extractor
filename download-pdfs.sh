#!/bin/bash
# Downloads all Metal Build PDFs using the names from pdfs.json
# Usage: ./download-pdfs.sh [output_directory]

OUTPUT_DIR="${1:-downloaded-pdfs}"
JSON_FILE="$(dirname "$0")/pdfs.json"

mkdir -p "$OUTPUT_DIR"

echo "Downloading Metal Build PDFs to: $OUTPUT_DIR"
echo "============================================="

# Count total
TOTAL=$(python3 -c "import json; data=json.load(open('$JSON_FILE')); print(len(data))")
COUNT=0
SKIPPED=0
FAILED=0

python3 -c "
import json, sys
data = json.load(open('$JSON_FILE'))
for item in data:
    print(item['name'] + '\t' + item['pdf'])
" | while IFS=$'\t' read -r NAME URL; do
    COUNT=$((COUNT + 1))

    # Sanitize filename: replace problematic chars with underscores
    SAFE_NAME=$(echo "$NAME" | sed 's/[\/\\:*?"<>|]/_/g')
    FILENAME="${SAFE_NAME}.pdf"
    FILEPATH="$OUTPUT_DIR/$FILENAME"

    # Skip local/relative paths
    if [[ "$URL" != http* ]]; then
        echo "[$COUNT/$TOTAL] SKIP (local path): $NAME"
        SKIPPED=$((SKIPPED + 1))
        continue
    fi

    # Skip if already downloaded
    if [[ -f "$FILEPATH" ]]; then
        echo "[$COUNT/$TOTAL] EXISTS: $FILENAME"
        continue
    fi

    echo "[$COUNT/$TOTAL] Downloading: $NAME"
    curl -sS -L -o "$FILEPATH" "$URL"

    if [[ $? -eq 0 && -s "$FILEPATH" ]]; then
        echo "         -> Saved: $FILENAME"
    else
        echo "         -> FAILED: $NAME"
        rm -f "$FILEPATH"
        FAILED=$((FAILED + 1))
    fi

    # Small delay to be polite to the server
    sleep 0.5
done

echo ""
echo "============================================="
echo "Done!"
