#!/usr/bin/env python3

import argparse, tempfile, shlex, random, re, ffmpeg
import random
import unicodedata
import re
from pathlib import Path
from ast import literal_eval

# Randomized colour grading
COLOR_FILTERS = [
    'filter_warm',
    'filter_cold',
    'filter_bw',
    'filter_vibrant',
    'filter_none'
]

def slugify(value, allow_unicode=False):
    """
    Taken from https://github.com/django/django/blob/master/django/utils/text.py
    Convert to ASCII if 'allow_unicode' is False. Convert spaces or repeated
    dashes to single dashes. Remove characters that aren't alphanumerics,
    underscores, or hyphens. Convert to lowercase. Also strip leading and
    trailing whitespace, dashes, and underscores.
    """
    value = str(value)
    if allow_unicode:
        value = unicodedata.normalize('NFKC', value)
    else:
        value = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode('ascii')
    value = re.sub(r'[^\w\s-]', '', value.lower())
    return re.sub(r'[-\s]+', '-', value).strip('-_')

def headline(msg: str, type: str = "simple"):
    if type == "full":
        print("\n")
        print("⭐"*len(msg))
        print("="*len(msg))
        print(msg)
        print("="*len(msg))
        print("⭐"*len(msg))
        print("\n")
    else:
        print("\n")
        print("*"*15)
        print(msg)
        print("*"*15)
        print("\n")

def ensure_dir(path):
    Path(path).mkdir(parents=True, exist_ok=True)

def numeric_key(p):
    m = re.search(r'(\d+)', Path(p).name)
    return int(m.group(1)) if m else float('inf')

def filter_none(stream):
    return stream

def filter_warm(stream):
    return (
        stream
        .filter("hue", s=1.3)
        .filter("colorbalance", rs=0.3, gs=-0.1, bs=-0.2)
    )

def filter_cold(stream):
    return (
        stream
        .filter("hue", s=1.1)
        .filter("colorbalance", rs=-0.2, gs=-0.1, bs=0.3)
    )

def filter_bw(stream):
    return stream.filter("hue", s=0)

def filter_vibrant(stream):
    return stream.filter("eq", contrast=1.2, saturation=1.4, brightness=0.02)

def merge_random_clips(
        output_dir: str, 
        output_path: str,
        number_videos_to_merge: int
    ):

    p = Path(output_dir)
    candidates = [str(x.resolve()) for x in p.iterdir() if x.is_file() and x.suffix.lower() == '.mp4' and x.name != Path(output_path).name]
    if not candidates:
        raise RuntimeError(f"No mp4 files found in {output_dir}")

    k = min(number_videos_to_merge, len(candidates))
    selected = random.sample(candidates, k)
    selected = sorted(selected, key=numeric_key)

    selected_list = "\n✨".join(selected)

    msg = f"Selected {len(selected)} videos for merging:"
    headline(msg)

    print(f"✨{selected_list} \n\n")
    
    temporary_concat_file = Path(tempfile.mkstemp(prefix='ff_concat_', suffix='.txt')[1])

    with temporary_concat_file.open('w', encoding='utf-8') as fh:
        for s in selected:
            fh.write(f"file {shlex.quote(s)}\n")

    (
        ffmpeg
        .input(str(temporary_concat_file), format='concat', safe=0)
        .output(str(output_path), preset='medium', c='copy', an=None)
        .run(quiet=True, overwrite_output=True)
    )


def create_clips(
        number_of_clips: int,
        skip_intro: bool,
        skip_outro: bool,
        clips_length: int,
        output_dir: str,
        input_file: str,
        apply_random_filters: bool
    ):  

    for i in range(number_of_clips):

        if skip_intro and i == 0:
            print(f"❌ Skipping intro clip {i+1}")
            continue

        if skip_outro and i == number_of_clips - 1:
            print(f"❌ Skipping outro clip {i+1}")
            continue

        output_file = f"{output_dir}/clip_{i+1:02d}.mp4"

        start = i * clips_length
        stream =  ffmpeg.input(input_file, ss=start, t=clips_length)

        if apply_random_filters:
            chosen_filter = eval(random.choice(COLOR_FILTERS))
        else:
            chosen_filter = filter_none

        stream = chosen_filter(stream)
        
        zoom_rate = 0.05  
        scale_w = f'iw*(1+{zoom_rate}*t)'
        scale_h = f'ih*(1+{zoom_rate}*t)'
        stream.filter('scale', scale_w, scale_h)
        stream.filter('crop', 'iw', 'ih')

        out = stream.output(
            output_file, 
            preset='medium'
        )

        out.run(quiet=True, overwrite_output=True)

        print(f"✅ Created clip: {output_file}")

def run(
        output_dir: str,
        clips_length: int,
        skip_intro: bool,
        skip_outro: bool,
        random_filters: bool,
        clips_limit: int,
        input_file: str
    ):

    slug_name = slugify(input_file[:-4])

    output_dir = f"{output_dir}/{slug_name}"
    ensure_dir(output_dir)

    merge_file = f"{output_dir}/MERGE_{slug_name}.mp4"

    info = ffmpeg.probe(str(input_file))
    duration = float(info['format']['duration'])
    number_of_clips = int(duration // clips_length) + (1 if duration % clips_length else 0)

    delta_skip = 0
    msg_skip_intro = ""
    msg_skip_outro = ""

    if skip_intro:
        msg_skip_intro = "❌ Skip intro clip\n"
        delta_skip += 1
    if skip_outro:
        msg_skip_outro = "❌ Skip outro clip\n"
        delta_skip += 1

    msg = (
        f"🔪 Splitting video\n"
        f"into {number_of_clips - delta_skip}/{number_of_clips} clips of {clips_length} seconds each\n"
        f"{msg_skip_intro}"
        f"{msg_skip_outro}"
        f"⌛ Total duration: {duration:.2f}s"
    )
    headline(msg)

    create_clips(
        number_of_clips,
        skip_intro,
        skip_outro,
        clips_length,
        output_dir,
        input_file,
        random_filters
    )

    merge_random_clips(
        output_dir,
        merge_file,
        clips_limit
    )


def main():
    ap = argparse.ArgumentParser(description="Remix a video using multiple random extracts from the video.")
    
    ap.add_argument(
        "--clips-length", 
        help="This is the length of each clip in seconds.",
        type=int,
        default=5
    )

    ap.add_argument(
        "--clips-limit", 
        help="The number of clips to be merged.",
        type=int,
        default=10
    )

    ap.add_argument(
        "--output-dir", 
        help="Directory to save clips and merged video.",
        type=str,
        default="clips/"
    )

    ap.add_argument(
        "--input-dir", 
        help="Directory to load videos from.",
        type=str,
        default="inputs/"
    )

    ap.add_argument(
        "--random-filters", 
        help="Apply random color filters to each clip.",
        type=literal_eval, 
        choices=[True, False], 
        default=True
    )

    ap.add_argument(
        "--skip-intro",
        help="Exclude the first clip, assuming it\'s an intro.",
        type=literal_eval, 
        choices=[True, False], 
        default=True
    )

    ap.add_argument(
        "--skip-outro",
        help="Exclude the last clip, assuming it\'s an outro.",
        type=literal_eval, 
        choices=[True, False], 
        default=True
    )

    args = ap.parse_args()
    
    output_dir = args.output_dir
    ensure_dir(output_dir)

    input_dir = args.input_dir
    
    p = Path(input_dir)
    candidates = [str(x.resolve()) for x in p.iterdir() if x.is_file() and x.suffix.lower() == '.mp4']
    if not candidates:
        raise RuntimeError(f"No video files found in {output_dir}")

    i = 0
    for input_file in candidates:
        i += 1
        headline(
            f"Processing file ({i}/{len(candidates)}): {input_file}",
            'full'
        )

        run(
            output_dir,
            args.clips_length,
            args.skip_intro,
            args.skip_outro,
            args.random_filters,
            args.clips_limit,
            input_file
        )
    

if __name__ == "__main__":
    main()
