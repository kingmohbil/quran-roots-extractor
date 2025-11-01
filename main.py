import threading
from typing import Dict, List

from google import genai
from dotenv import dotenv_values
import json

from tqdm import tqdm

env = dotenv_values()

number_of_threads = 8

processed_chunks = []


def clean_response(text: str) -> Dict[str, str]:
    return json.loads(text.replace('```', '').replace('json', '').strip())


def safe_json_loads(s, default=None):
    try:
        return json.loads(s)
    except (json.JSONDecodeError, TypeError):
        return default


def worker(_id: str, words_split: List[str], progress_bar, result):
    for split in words_split:
        try:
            response = client.models.generate_content(
                model='gemini-2.0-flash', contents=[system_prompt, split]
            )

            result[_id] = result.get(_id, {}) | clean_response(response.text)
            progress_bar.update(1)
        except Exception():
            failed_chunks.append(split)
            print("Failed to process chunks")


system_prompt = """
In the following chat you will be asked about the root of the word in arabic
you will be given a verse and you will have to answer the root of each word there
the response should be in arabic and in json format like this:
if the word duplicates you should not repeat it again in the response    
{
    "<the word>": "<the root>"
}
"""

client = genai.Client(
    api_key=env.get("GOOGLE_API_KEY")
)

file = open("./quran.json", "r+", encoding="utf-8")

quran = json.load(file)

file.close()

failed_chunks_file = open("./failed.json", "r+", encoding="utf-8")

failed_chunks = safe_json_loads(failed_chunks_file, [])

number_of_sura = len(quran['quran']['sura'])

roots_file = open("./roots.json", "w+", encoding="utf-8")

roots = safe_json_loads(roots_file, {})

quran_merged = ''
number_of_aya = 0
for sura in quran['quran']['sura']:
    for aya in sura['aya']:
        number_of_aya += 1
        quran_merged += aya['_text'] + '\n'


def split_by_words(text, chunk_size=100):
    words = text.split()
    return [' '.join(words[idx:idx + chunk_size]) for idx in range(0, len(words), chunk_size)]


quran_splits = failed_chunks if len(failed_chunks) > 0 else split_by_words(quran_merged)

# Clear failed chunks after passing them to the splits
failed_chunks = []

pbar = tqdm(total=len(quran_splits))


def split_array(data, num_chunks):
    k, m = divmod(len(data), num_chunks)
    return [data[idx * k + min(idx, m):(idx + 1) * k + min(idx + 1, m)] for idx in range(num_chunks)]


thread_splits = split_array(quran_splits, number_of_threads)

threads = []

for i in range(number_of_threads):
    thread = threading.Thread(target=worker, args=(str(i), thread_splits[i], pbar, roots))
    thread.start()
    threads.append(thread)

for thread in threads:
    thread.join()

merged = {k: v for d in roots.values() for k, v in d.items()}

json.dump(merged, roots_file, ensure_ascii=False)

json.dump(failed_chunks, failed_chunks_file, ensure_ascii=False)
