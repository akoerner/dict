#!/usr/bin/env bash

if [ -n "$BASH_VERSION" ]; then
    _DEFINE_SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
elif [ -n "$ZSH_VERSION" ]; then
    _DEFINE_SCRIPT_DIR="$( cd "$( dirname "${(%):-%x}" )" &> /dev/null && pwd )"
fi

define() {
    local SCRIPT_DIRECTORY="$_DEFINE_SCRIPT_DIR"
    local PY_SCRIPT="$SCRIPT_DIRECTORY/define.py"
    local DICT_FILE="$SCRIPT_DIRECTORY/Websters_English_Dictionary_normalized_headwords.txt"

    if [[ ! -f "$PY_SCRIPT" ]]; then
        echo "Error: define.py not found in $SCRIPT_DIRECTORY"
        return 1
    fi

    if [[ ! -f "$DICT_FILE" ]]; then
        echo "Error: Dictionary file not found in $SCRIPT_DIRECTORY"
        return 1
    fi

    if [[ -z "$1" ]]; then
        echo "Usage: define <word>"
        return 1
    fi

    python3 "$PY_SCRIPT" "$DICT_FILE" "$@"
}
