# arabic_roots

A small Python project that extracts Arabic trilateral (and other) roots for words from the Qur'an using the Google GenAI model (gemini-2.0-flash). The script reads Quran verses from `quran.json`, sends text chunks to the GenAI model, and writes a mapping of words to their roots into `roots.json`. Any chunks that fail processing are stored in `failed.json` for retrying.

---

## Table of contents

- Summary
- Requirements
- Installation
- Configuration
- Usage
- How it works (high level)
- Files in this repository
- Data / format expectations
- Output
- Troubleshooting & notes
- Suggested improvements

---

## Summary

This repository contains a single-run script, `main.py`, that:

- Loads verses from `quran.json`.
- Splits the combined Qur'an text into chunks (by words).
- Sends each chunk to the Google GenAI model to ask for the root of each word.
- Aggregates and writes the resulting mapping to `roots.json`.
- Records chunks that failed during processing to `failed.json` for later retry.

The script uses multithreading to process chunks in parallel.

---

## Requirements

Make sure you have Python 3.10+ and pip. Install the project's Python dependencies with:

```bash
pip install -r requirements.txt
```

The main dependency used to call GenAI is `google-genai` (and supporting libraries listed in `requirements.txt`).

---

## Configuration

- The script expects a Google GenAI API key available in the environment variable `GOOGLE_API_KEY`. You can set this in a `.env` file at the project root or export it in your shell session.

Example `.env`:

```ini
GOOGLE_API_KEY=ya29.XXXX....
```

Or export in your shell (macOS / zsh):

```bash
export GOOGLE_API_KEY="ya29.XXXX...."
```

---

## Usage

From the project root run:

```bash
python main.py
```

What the script does on run:

- Loads `quran.json` (expected Qur'an structure, see below).
- Uses `failed.json` contents as an override for `quran` splits if any previously failed chunks exist.
- Splits the Qur'an text into chunks of words (default chunk size used in the script is 100 words per chunk).
- Fires multiple threads (controlled by `number_of_threads` in `main.py`) that call the GenAI model with a static system prompt and the text chunk.
- Aggregates results into `roots.json` and writes failed chunks back to `failed.json`.

Notes:
- The script prints a progress bar using `tqdm`.
- Keep an eye on API quotas and costs when running; the script will make many model calls.

---

## How it works (high level)

- The `system_prompt` variable in `main.py` instructs the model to return a JSON mapping where each word maps to its root. The prompt requests Arabic output and JSON formatting.
- The text is split into word-based chunks and processed in parallel by worker threads.
- Each worker calls the GenAI client and expects a JSON payload in the response text, which the script parses and merges into a global `roots` mapping.

---

## Files in this repository

- `main.py` - Main script that orchestrates reading, sending requests to the model, and writing results.
- `quran.json` - Input file containing Qur'an text. Expected to follow the structure used in the script: it accesses `quran['quran']['sura'][...]['aya'][...]['_text']`.
- `roots.json` - Output file produced by `main.py`, containing a JSON object that maps words to their roots. Created or overwritten by the script.
- `failed.json` - Contains a JSON array of text chunks that failed to process. If non-empty on next run, the script uses these chunks as the `quran_splits` to retry them first.
- `requirements.txt` - Python dependencies.

---

## Data / format expectations

- `quran.json` is expected to be a JSON object with a nested structure like:

```json
{
  "quran": {
    "sura": [
      {
        "aya": [
          {"_text": "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ"},
          {"_text": "الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ"}
        ]
      }
    ]
  }
}
```

- The script iterates all suras and ayas and concatenates all `_text` values with newlines.

---

## Output

- `roots.json` will contain a flat mapping of words to roots. Example:

```json
{
  "الْحَمْدُ": "حمد",
  "لِلَّهِ": "الله",
  "رَبِّ": "ربب"
}
```

- `failed.json` will be a JSON array of chunk strings that failed during the processing pipeline. The script will attempt to re-process these chunks first on the next run.


