# CLI English Dictionary

A Python and Bash toolset for looking up definitions in the terminal with support for abbreviation expansion and text-to-speech.

## Files
* `define.py`: Core Python script for parsing and formatting dictionary entries.
* `dict.sh`: Bash wrapper to simplify command execution.

## Installation

1. Place `define.py`, `dict.sh`, and the dictionary file in the same directory.
2. Grant execution permissions:
   ```bash
   chmod +x define.py dict.sh
   ```
3. Add the following to your `.bashrc` or `.zshrc`:
   ```bash
   source /path/to/dict.sh
   ```

## Usage

### Command Syntax
```bash
define <word> [index] [-s]
```

### Examples
* **Basic lookup:** `define apple`
* **Specific entry:** `define light 2` (useful for words with multiple parts of speech)
* **Specific definition:** `define school 3` (filters to the third numbered definition)
* **Speak word:** `define focus -s`

## Features
* **Abbreviation Expansion:** Converts dictionary shorthand (e.g., *n.*, *v. t.*, *Geom.*) into full, color-coded text.
* **Fuzzy Search:** Provides suggestions if the exact term is not found.
* **TTS Support:** Uses `say` (macOS), `espeak`/`festival` (Linux), or `PowerShell` (Windows).
* **Formatting:** Wraps text based on terminal width and handles complex entry structures.

## Requirements
* Python 3.x
* A formatted Webster's dictionary text file named `Websters_English_Dictionary_normalized_headwords.txt`.

