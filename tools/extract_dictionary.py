"""Extract the SAT 1000 and Barron GRE 3500 word lists into dictionary.txt.

Run from the project folder with both PDFs present there (they are not committed):
    python tools/extract_dictionary.py
The output, dictionary.txt, is raw book text and is not committed either; feed it
to tools/prepare_word_chunks.py.
"""
import pdfplumber
import re
import os

def extract_sat_words(pdf_path):
    print(f"Extracting from {pdf_path}...")
    words = []
    # Regex for standard line: "word (type) definition"
    # Also handles "word 1. (type) def"
    entry_re = re.compile(r"^\s*(\w+)(?:\s+\d+\.)?\s+\(([a-z]+\.?)\)\s+(.*)")
    
    current_word = None
    current_entry = None

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text: continue
            
            lines = text.split('\n')
            for line in lines:
                line = line.strip()
                if not line: continue
                
                # Cleanup artifacts
                # Remove "A SAT Vocabulary", "SAT Vocabulary", "yralubacoV TAS A" (reversed)
                # Check for various artifacts
                if "SAT" in line or "yralubacoV" in line or "TAS" in line:
                    # Robust removal using regex with flexible whitespace
                    line = re.sub(r"A\s+SAT\s+Vocabulary", "", line, flags=re.IGNORECASE)
                    line = re.sub(r"SAT\s+Vocabulary", "", line, flags=re.IGNORECASE)
                    line = re.sub(r"yralubacoV.*", "", line) 
                    line = re.sub(r"TAS\s+A", "", line) # Handle TAS A residue
                    line = re.sub(r"Vocabulary\s+SAT.*", "", line, flags=re.IGNORECASE)
                    line = line.strip()
                
                # Skip headers/footers if any obvious ones (SAT pdf seems cleanish but has page numbers)
                if len(line) < 3 and line.isdigit(): continue
                
                match = entry_re.match(line)
                if match:
                    # Save previous entry if exists
                    if current_entry:
                        words.append(current_entry)
                    
                    word, w_type, definition = match.groups()
                    current_word = word
                    current_entry = {
                        "word": word,
                        "type": w_type,
                        "definition": definition
                    }
                elif current_entry:
                    # Append to current definition if it's a continuation
                    if "SAT Vocabulary" in line or "The 1000 Most" in line:
                         continue
                    
                    current_entry["definition"] += " " + line

    if current_entry:
        words.append(current_entry)
    
    return words

def extract_gre_words(pdf_path):
    print(f"Extracting from {pdf_path} (Zone Strategy)...")
    words_list = []
    
    current_entry = None

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            words = page.extract_words()
            
            # 1. Identify Headwords (x0 < 50) and Content (x0 >= 50)
            headwords = []
            content_words = []
            
            for w in words:
                # Filter headers here to be safe
                if "Barron" in w['text'] and "GRE" in w['text']: continue
                if w['text'] in ["Barron", "GRE", "word", "list", "-"] and w['top'] < 100: continue
                
                if w['x0'] < 50:
                    headwords.append(w)
                else:
                    content_words.append(w)
                    
            # Sort headwords by top
            headwords.sort(key=lambda w: w['top'])
            
            # Create Zones
            # Zone i corresponds to headwords[i]
            # Zone limit is midpoint between headwords[i] bottom and headwords[i+1] top
            
            if not headwords:
                continue
                
            zones = []
            for i in range(len(headwords)):
                hw = headwords[i]
                start_y = 0
                if i > 0:
                    prev_hw = headwords[i-1]
                    # Midpoint
                    start_y = (prev_hw['bottom'] + hw['top']) / 2
                
                end_y = page.height # Default to page end
                if i < len(headwords) - 1:
                    next_hw = headwords[i+1]
                    end_y = (hw['bottom'] + next_hw['top']) / 2
                
                zones.append({
                    "headword": hw,
                    "start": start_y,
                    "end": end_y,
                    "content": []
                })
                
            # Assign content words to zones
            for cw in content_words:
                cw_mid = (cw['top'] + cw['bottom']) / 2
                
                # Find matching zone
                # Optimization: simplistic linear search is fine for 50 zones per page
                for zone in zones:
                    if zone['start'] <= cw_mid < zone['end']:
                        zone['content'].append(cw)
                        break
            
            # Construct entries from zones
            for zone in zones:
                # Reconstruct Headword (could be multiple words on multiple lines? No, assume 1 line headword usually)
                # Actually headwords list implies single word objects.
                # If a headword is multi-word "ab initio", extract_words gives 2 items.
                # My logic split them into separate zones!
                # Ah. If "ab" and "initio" are on same line (top close), they should be ONE headword.
                # My zone logic assumes distinct vertical positions.
                # FIX: Group headwords by line first.
                pass # Logic handled below by refined grouping
                
    # Refined Loop with grouping:
    return extract_gre_words_refined(pdf_path)

def extract_gre_words_refined(pdf_path):
    print(f"Extracting from {pdf_path} (Refined Zone Strategy)...")
    words_list = []

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            words = page.extract_words()
            
            # Filter headers
            filtered_words = []
            for w in words:
                if w['top'] < 50: continue # Skip top header
                if "Barron" in w['text'] and "GRE" in w['text']: continue
                filtered_words.append(w)
            words = filtered_words

            # 1. Group potential headwords (x0 < 50)
            # We need to group words that form a SINGLE head entry (e.g. multi-word phrase on same line)
            # OR phantom headwords?
            
            raw_head_items = [w for w in words if w['x0'] < 50]
            raw_head_items.sort(key=lambda w: w['top'])
            
            # Cluster raw_head_items by line
            head_lines = []
            if raw_head_items:
                current_line = [raw_head_items[0]]
                for w in raw_head_items[1:]:
                    if abs(w['top'] - current_line[0]['top']) < 5:
                        current_line.append(w)
                    else:
                        head_lines.append(current_line)
                        current_line = [w]
                head_lines.append(current_line)
            
            # Sort words within head lines by x0
            for hl in head_lines:
                hl.sort(key=lambda w: w['x0'])
            
            # Define Zones based on head_lines
            content_items = [w for w in words if w['x0'] >= 50]
            
            zones = []
            for i, hl in enumerate(head_lines):
                # Representative y for this head entry
                # Use bottom of the line (maximum bottom)
                hw_top = min(w['top'] for w in hl)
                hw_bottom = max(w['bottom'] for w in hl)
                
                start_y = 0
                if i > 0:
                    prev_zone = zones[-1]
                    start_y = (prev_zone['hw_bottom'] + hw_top) / 2
                
                # Update previous zone end
                if i > 0:
                    zones[-1]['end'] = start_y
                
                zones.append({
                    "head_tokens": hl,
                    "hw_top": hw_top,
                    "hw_bottom": hw_bottom,
                    "start": start_y,
                    "end": page.height, # Will be updated by next iteration
                    "content": []
                })
            
            # Assign content
            for cw in content_items:
                cw_y = (cw['top'] + cw['bottom']) / 2
                for zone in zones:
                    if zone['start'] <= cw_y < zone['end']:
                        zone['content'].append(cw)
                        break
            
            # Build entries
            for zone in zones:
                head_text = " ".join(w['text'] for w in zone['head_tokens'])
                
                # Sort content by top then x0
                # But grouping by line is better for readability
                c_words = zone['content']
                c_words.sort(key=lambda w: (w['top'], w['x0']))
                
                # Group content into lines?
                # Just join with spaces usually works for simple text
                # But to avoid merging end-of-line with start-of-next blindly:
                def_text = ""
                if c_words:
                    last_bottom = c_words[0]['bottom']
                    line_buffer = []
                    current_line_top = c_words[0]['top']
                    
                    for cw in c_words:
                         # Line break detection?
                         # If top changes significantly
                         if abs(cw['top'] - current_line_top) > 5:
                             def_text += " " + " ".join(line_buffer)
                             line_buffer = [cw['text']]
                             current_line_top = cw['top']
                         else:
                             line_buffer.append(cw['text'])
                    def_text += " " + " ".join(line_buffer)
                
                words_list.append({
                    "word": head_text,
                    "type": None,
                    "definition": def_text.strip()
                })

    return words_list

def main():
    sat_path = "The 1000 SAT words.pdf"
    gre_path = "GRE Word list 3500.pdf"
    
    all_words = []
    
    if os.path.exists(sat_path):
        sat_words = extract_sat_words(sat_path)
        print(f"Found {len(sat_words)} SAT words.")
        all_words.extend(sat_words)
    else:
        print(f"Warning: {sat_path} not found.")

    if os.path.exists(gre_path):
        gre_words = extract_gre_words(gre_path)
        print(f"Found {len(gre_words)} GRE words.")
        all_words.extend(gre_words)
    else:
        print(f"Warning: {gre_path} not found.")

    with open("dictionary.txt", "w", encoding="utf-8") as f:
        for entry in all_words:
            line = f"{entry['word']}"
            if entry['type']:
                line += f" ({entry['type']})"
            line += f": {entry['definition']}\n"
            f.write(line)
    
    print(f"Total extracted: {len(all_words)}. Saved to dictionary.txt")

if __name__ == "__main__":
    main()
