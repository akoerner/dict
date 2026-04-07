#!/usr/bin/env python3
import sys
import difflib
import re
import textwrap
import shutil
import subprocess


def speak_word(word):
    """Speak the word using text-to-speech."""
    try:
        if sys.platform == "darwin":
            subprocess.run(["say", word], check=True)
        elif sys.platform.startswith("linux"):
            try:
                subprocess.run(["espeak", word], check=True, stderr=subprocess.DEVNULL)
            except FileNotFoundError:
                try:
                    subprocess.run(["festival", "--tts"], input=word.encode(), check=True)
                except FileNotFoundError:
                    print("(No TTS available - install espeak or festival)")
        elif sys.platform == "win32":
            subprocess.run(
                ["powershell", "-Command", f"Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak('{word}')"],
                check=True
            )
    except Exception as e:
        print(f"(Could not speak word: {e})")

GRAMMAR_MAP = {
    "n.": "Noun", "v. t.": "Verb (trans.)", "v. i.": "Verb (intrans.)",
    "v.": "Verb", "a.": "Adjective", "adv.": "Adverb", "interj.": "Interjection",
    "prep.": "Preposition", "conj.": "Conjunction", "pron.": "Pronoun",
    "imp.": "Imperfect", "p. p.": "Past Participle", "p. pr.": "Present Participle",
    "vb. n.": "Verbal Noun", "p. a.": "Participial Adjective", "pl.": "Plural",
    "sing.": "Singular", "superl.": "Superlative", "compar.": "Comparative",
    "fem.": "Feminine", "masc.": "Masculine", "neut.": "Neuter",
    "obj.": "Objective", "poss.": "Possessive", "nom.": "Nominative",
}

DOMAIN_MAP = {
    "Naut.": "Nautical", "Math.": "Mathematics", "Biol.": "Biology",
    "Geom.": "Geometry", "Gram.": "Grammar", "Bot.": "Botany",
    "Physiol.": "Physiology", "Chem.": "Chemistry", "Med.": "Medicine",
    "Zoöl.": "Zoology", "Zool.": "Zoology", "Anat.": "Anatomy", "Mus.": "Music",
    "Mach.": "Machinery", "Print.": "Printing", "Mech.": "Mechanics",
    "Manuf.": "Manufacturing", "Mil.": "Military", "Arch.": "Architecture",
    "Archæol.": "Archaeology", "Paleon.": "Paleontology", "Min.": "Mineralogy",
    "Opt.": "Optics", "Law": "Law", "Com.": "Commerce", "Fort.": "Fortification",
    "Cookery": "Cookery", "Man.": "Manège", "Physics": "Physics",
    "Meteor.": "Meteorology", "Mining": "Mining", "Her.": "Heraldry",
    "Astron.": "Astronomy", "Eccl.": "Ecclesiastical", "Theol.": "Theology",
    "Rhet.": "Rhetoric", "Log.": "Logic", "Alg.": "Algebra", "Arith.": "Arithmetic",
    "Surg.": "Surgery", "Pharm.": "Pharmacy", "Elec.": "Electricity",
    "Engin.": "Engineering", "Naut.": "Nautical", "Agric.": "Agriculture",
    "Hort.": "Horticulture", "Ornith.": "Ornithology", "Entom.": "Entomology",
    "Ichth.": "Ichthyology", "Conch.": "Conchology", "Palæon.": "Paleontology",
    "Obs.": "Obsolete", "R.": "Rare", "Colloq.": "Colloquial",
    "Prov. Eng.": "Provincial English", "Scot.": "Scottish", "Slang.": "Slang",
    "Prov.": "Provincial", "Dial.": "Dialect", "Fig.": "Figurative",
    "Lit.": "Literal", "Poet.": "Poetic", "Pros.": "Prosody",
}

C_YELLOW = "\033[1;33m"
C_CYAN = "\033[1;36m"
C_MAGENTA = "\033[1;35m"
C_GREEN = "\033[1;32m"
C_BLUE = "\033[1;34m"
C_BOLD = "\033[1m"
C_ITALIC = "\033[3m"
C_UNDERLINE = "\033[4m"
C_RESET = "\033[0m"


def clean_key(text):
    return re.sub(r'["\'*`]', '', text).strip().lower()


def expand_abbrev(text, use_grammar=True, use_domain=True):
    if not text:
        return text
    
    abbrev_map = {}
    if use_grammar:
        abbrev_map.update(GRAMMAR_MAP)
    if use_domain:
        abbrev_map.update(DOMAIN_MAP)
    
    for abbrev, expansion in sorted(abbrev_map.items(), key=lambda x: -len(x[0])):
        pattern = re.compile(r'(?<![a-zA-Z])' + re.escape(abbrev) + r'(?![a-zA-Z])')
        if pattern.search(text):
            color = C_MAGENTA if abbrev in DOMAIN_MAP else C_YELLOW
            text = pattern.sub(f"{color}{expansion}{C_RESET}", text)
    
    return text


def format_domain_markers(text):
    def replace_domain(m):
        inner = m.group(1).strip()
        expanded = expand_abbrev(inner, use_grammar=False)
        return f"({expanded})"
    
    text = re.sub(r'\(([A-Z][a-zöæ]*\.?)\)', replace_domain, text)
    return text


def format_notes(text):
    text = re.sub(r'\bNote:\s*', f'\n      {C_ITALIC}Note:{C_RESET} ', text)
    return text


def format_definition(lines, num, text, wrapper):
    # Extract leading domain marker like (Bot.) or (Zoöl.)
    domain_prefix = ""
    domain_match = re.match(r'^\(([A-Z][a-zöæ]*\.?)\)\s*', text)
    if domain_match:
        domain = expand_abbrev(domain_match.group(1), use_grammar=False)
        domain_prefix = f"({domain}) "
        text = text[domain_match.end():]
    
    text = re.sub(r'^Defn:\s*', '', text)
    text = expand_abbrev(text)
    text = format_domain_markers(text)
    
    if domain_prefix:
        text = domain_prefix + text
    
    sub_parts = re.split(r'\s*\(([a-z])\)\s+', text)
    
    if num:
        prefix = f"  {C_BOLD}{num}.{C_RESET} "
        indent = "     "
    else:
        prefix = "  "
        indent = "  "
    
    if len(sub_parts) > 1:
        main_text = sub_parts[0].strip()
        if main_text:
            wrapped = wrapper.wrap(main_text)
            if wrapped:
                lines.append(prefix + wrapped[0])
                for w in wrapped[1:]:
                    lines.append(indent + w)
        elif num:
            lines.append(prefix.rstrip())
        
        for j in range(1, len(sub_parts), 2):
            letter = sub_parts[j]
            sub_text = sub_parts[j + 1].strip() if j + 1 < len(sub_parts) else ""
            sub_text = format_notes(sub_text)
            wrapped = wrapper.wrap(sub_text)
            sub_prefix = f"{indent}({letter}) "
            sub_indent = indent + "    "
            if wrapped:
                lines.append(sub_prefix + wrapped[0])
                for w in wrapped[1:]:
                    lines.append(sub_indent + w)
        lines.append("")
    else:
        text = format_notes(text)
        wrapped = wrapper.wrap(text)
        if wrapped:
            lines.append(prefix + wrapped[0])
            for w in wrapped[1:]:
                lines.append(indent + w)
        lines.append("")


def split_numbered_definitions(text):
    """Split text on definition numbers, avoiding Bible verse references like 'Is. xlvi. 2'."""
    pattern = r'(?:^|(?<=[.?!\]])\s+)(\d+)\.\s+(?=[A-Z(\[])'
    
    parts = []
    last_end = 0
    
    for m in re.finditer(pattern, text):
        before = text[max(0, m.start()-15):m.start()]
        # Skip if preceded by verse reference pattern: 'word. digit(s) space'
        if re.search(r'[a-z]\.\s+\d+\s*$', before, re.IGNORECASE):
            continue
        
        parts.append(text[last_end:m.start()])
        parts.append(m.group(1))
        last_end = m.end()
    
    parts.append(text[last_end:])
    return parts


def format_entry(raw_text, term_width=80, filter_def_num=None):
    text = " ".join(raw_text.split())
    
    if ":" not in text:
        return text
    
    headword_raw, body = text.split(":", 1)
    body = body.strip()
    
    lines = []
    wrapper = textwrap.TextWrapper(width=term_width - 8, break_long_words=False)
    
    # Parse headword display form and pronunciation
    head_match = re.match(r'^([^,(]+)(?:\s*,)?\s*(\([^)]+\))?\s*,?\s*(.*)$', body)
    if head_match:
        display_form = head_match.group(1).strip()
        pronunciation = head_match.group(2) or ""
        body = head_match.group(3).strip()
        
        header = f"  {C_BOLD}{display_form}{C_RESET}"
        if pronunciation:
            header += f"  {C_ITALIC}{pronunciation}{C_RESET}"
        lines.append(header)
    
    # Extract part of speech
    pos_match = re.match(r'^([a-z]\.\s*(?:[a-z]\.\s*)?(?:&\s*[a-z]\.\s*(?:[a-z]\.\s*)?)?)\s*(.*)$', body, re.IGNORECASE)
    if pos_match:
        pos = expand_abbrev(pos_match.group(1).strip(), use_domain=False)
        lines.append(f"  {pos}")
        body = pos_match.group(2).strip()
    
    # Extract forms like [Compar. Easier; superl. Easiest.]
    forms_match = re.match(r'^\[([^\]]+)\]\s*(.*)$', body)
    if forms_match:
        forms = expand_abbrev(forms_match.group(1), use_domain=False)
        lines.append(f"  {C_ITALIC}[{forms}]{C_RESET}")
        body = forms_match.group(2).strip()
    
    # Extract plural forms
    plural_match = re.match(r'^;\s*pl\.\s+([^.]+(?:\([^)]+\))?\.?)\s*(.*)$', body, re.IGNORECASE)
    if plural_match:
        plural_form = plural_match.group(1).strip()
        lines.append(f"  {C_ITALIC}Plural: {plural_form}{C_RESET}")
        body = plural_match.group(2).strip()
    
    lines.append("")
    
    # Extract etymology
    etym_match = re.search(r'Etym:\s*\[([^\]]+)\]\.?\s*', body)
    if etym_match:
        etym = etym_match.group(1).strip()
        body = body[:etym_match.start()] + body[etym_match.end():]
        lines.append(f"  {C_CYAN}Etymology:{C_RESET} {etym}")
        lines.append("")
    
    # Extract synonyms
    syn_match = re.search(r'Syn\.\s*[-–—]\s*(.+?)(?:\s*$)', body)
    synonyms = None
    if syn_match:
        synonyms = syn_match.group(1).strip()
        body = body[:syn_match.start()].strip()
    
    # Extract "Also written" variants
    also_match = re.search(r'\[Also written[^\]]*\]', body)
    also_written = None
    if also_match:
        also_written = also_match.group(0)
        body = body[:also_match.start()] + body[also_match.end():]
    
    # Process definitions - split on numbered definitions
    # Pattern requires number to be followed by capital letter or paren (start of definition)
    # This avoids splitting on Bible verses like "Gen. ix. 13" or "Is. xlvi. 2"
    numbered_parts = split_numbered_definitions(body.strip())
    
    if len(numbered_parts) > 1:
        preamble = numbered_parts[0].strip()
        if preamble and filter_def_num is None:
            preamble = re.sub(r'^Defn:\s*', '', preamble)
            if preamble:
                preamble = expand_abbrev(preamble)
                preamble = format_domain_markers(preamble)
                wrapped = wrapper.wrap(preamble)
                for w in wrapped:
                    lines.append(f"  {w}")
                lines.append("")
        
        for i in range(1, len(numbered_parts), 2):
            num = numbered_parts[i]
            if filter_def_num is not None and int(num) != filter_def_num:
                continue
            if i + 1 < len(numbered_parts):
                defn_text = numbered_parts[i + 1].strip()
                format_definition(lines, num, defn_text, wrapper)
    else:
        # Extract leading domain marker
        domain_prefix = ""
        domain_match = re.match(r'^\(([A-Z][a-zöæ]*\.?)\)\s*', body)
        if domain_match:
            domain = expand_abbrev(domain_match.group(1), use_grammar=False)
            domain_prefix = f"({domain}) "
            body = body[domain_match.end():]
        
        defn_match = re.search(r'Defn:\s*(.+)', body)
        if defn_match:
            defn_text = domain_prefix + defn_match.group(1).strip()
            format_definition(lines, None, defn_text, wrapper)
        elif body.strip():
            text = domain_prefix + expand_abbrev(body.strip())
            text = format_domain_markers(text)
            wrapped = wrapper.wrap(text)
            for w in wrapped:
                lines.append(f"  {w}")
            lines.append("")
    
    if also_written:
        lines.append(f"  {C_ITALIC}{also_written}{C_RESET}")
        lines.append("")
    
    if synonyms:
        lines.append(f"  {C_GREEN}Synonyms:{C_RESET} {synonyms}")
        lines.append("")
    
    return "\n".join(lines)


def load_dictionary(dictionary_file):
    entries = {}
    try:
        with open(dictionary_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or ":" not in line:
                    continue
                raw_headword = line.split(":", 1)[0]
                headword = clean_key(raw_headword)
                if headword not in entries:
                    entries[headword] = []
                entries[headword].append(line)
    except Exception as e:
        print(f"Error reading dictionary: {e}")
        return None
    return entries


def define(dictionary_file, search_term, index=None, speak=False):
    search_term = search_term.lower().strip()
    entries = load_dictionary(dictionary_file)
    if entries is None:
        return
    
    if search_term in entries:
        best_match = search_term
    else:
        match_keys = difflib.get_close_matches(search_term, entries.keys(), n=5, cutoff=0.5)
        if not match_keys:
            print(f"No results found for '{search_term}'.")
            return
        
        starts_with = [m for m in match_keys if m.startswith(search_term[0])]
        sorted_matches = starts_with + [m for m in match_keys if m not in starts_with]
        
        if len(sorted_matches) == 1:
            best_match = sorted_matches[0]
        else:
            print(f"\nNo exact match for '{search_term}'. Did you mean:\n")
            for i, match in enumerate(sorted_matches, 1):
                print(f"  {C_BOLD}{i}{C_RESET}) {match}")
            print(f"  {C_BOLD}0{C_RESET}) Cancel\n")
            
            try:
                choice = input("Select [1]: ").strip()
                if choice == "" or choice == "1":
                    best_match = sorted_matches[0]
                elif choice == "0":
                    return
                elif choice.isdigit() and 1 <= int(choice) <= len(sorted_matches):
                    best_match = sorted_matches[int(choice) - 1]
                else:
                    print("Invalid selection.")
                    return
            except (KeyboardInterrupt, EOFError):
                print()
                return
    
    matched_entries = entries[best_match]
    total_entries = len(matched_entries)
    
    if speak:
        speak_word(best_match)
    
    if index is not None and total_entries > 1:
        if index < 1 or index > total_entries:
            print(f"Entry index {index} out of range. '{best_match}' has {total_entries} entries (1-{total_entries}).")
            return
        matched_entries = [matched_entries[index - 1]]
        entry_index_shown = index
    else:
        entry_index_shown = None
    
    term_width = shutil.get_terminal_size((80, 20)).columns
    
    print()
    print("═" * term_width)
    header = f"  {C_GREEN}{best_match.upper()}{C_RESET}"
    if total_entries > 1:
        if entry_index_shown:
            header += f"  {C_ITALIC}(entry {entry_index_shown} of {total_entries}){C_RESET}"
        else:
            header += f"  {C_ITALIC}({total_entries} entries){C_RESET}"
    if index is not None and total_entries == 1:
        header += f"  {C_ITALIC}[definition {index}]{C_RESET}"
    print(header)
    print("═" * term_width)
    
    for entry_num, full_text in enumerate(matched_entries, entry_index_shown or 1):
        if total_entries > 1 and entry_index_shown is None:
            print(f"\n{C_BLUE}━━━ Entry {entry_num} ━━━{C_RESET}")
        
        filter_num = index if total_entries == 1 else None
        print(format_entry(full_text, term_width, filter_def_num=filter_num))
    
    print("═" * term_width)
    print()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: define.py <dictionary_file> <search_term> [index] [-s]")
        print()
        print("  index: optional number to filter results")
        print("         - For words with multiple entries: shows that entry")
        print("         - For words with one entry: shows that numbered definition")
        print("  -s:    speak the word aloud")
        sys.exit(1)
    
    dict_file = sys.argv[1]
    args = sys.argv[2:]
    
    speak = "-s" in args
    if speak:
        args.remove("-s")
    
    index = None
    if args and args[-1].isdigit():
        index = int(args[-1])
        args = args[:-1]
    
    search_term = " ".join(args)
    
    if not search_term:
        print("Error: No search term provided.")
        sys.exit(1)
    
    define(dict_file, search_term, index, speak)
