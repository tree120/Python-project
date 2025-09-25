'''

'''

"""
English Multi-language Learning App
Single-file Tkinter app.

Features:
- User chooses to let the app pick a random English context or paste their own context.
- The app converts the context to spoken audio and supports Play / Pause / Replay.
- Search word meaning (fetches definitions from dictionaryapi.dev) and translates meaning to user's preferred language.
- Notes section to write and save personal notes.

Dependencies:
- Python 3.8+
- pip install pyttsx3 pygame requests deep-translator
  (If pyttsx3 doesn't work on your OS, install gTTS and use internet TTS: pip install gTTS)

Run:
python english_learning_app.py

"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import os
import tempfile
import time

# TTS and playback libraries
try:
    import pyttsx3
    TTS_ENGINE = 'pyttsx3'
except Exception:
    pyttsx3 = None
    TTS_ENGINE = None

try:
    from gtts import gTTS
    TTS_ENGINE = TTS_ENGINE or 'gtts'
except Exception:
    gTTS = None

try:
    import pygame
    PYGAME_AVAILABLE = True
except Exception:
    pygame = None
    PYGAME_AVAILABLE = False

import requests
from deep_translator import GoogleTranslator

# ---------------------- Helper functions ----------------------

def ensure_pygame():
    global PYGAME_AVAILABLE
    if not PYGAME_AVAILABLE:
        raise RuntimeError('pygame is required for playback. Please install pygame.')

class TTSPlayer:
    """Generate audio from text and play it, with pause/replay support.
    Uses pyttsx3 (offline) when available, else gTTS (online).
    Playback uses pygame.mixer.
    """
    def __init__(self):
        self.audio_file = None
        self.is_playing = False
        self.lock = threading.Lock()
        if PYGAME_AVAILABLE:
             pygame.mixer.init()

    def generate(self, text, lang='en'):
        """Generate a temporary audio file from text."""
       
        # Prefer pyttsx3 offline
        if pyttsx3 is not None:
            try:
                fd, path = tempfile.mkstemp(suffix='.wav')
                os.close(fd)
                engine = pyttsx3.init()
                engine.save_to_file(text, path)
                engine.runAndWait()
                self.audio_file = path
                return path
            except Exception as e:
                # fallback to gTTS if available
                print('pyttsx3 failed, falling back to gTTS:', e)
        if gTTS is not None:
            fd, path = tempfile.mkstemp(suffix='.mp3')
            os.close(fd)
            tts = gTTS(text=text, lang=lang)
            tts.save(path)
            self.audio_file = path
            return path
        raise RuntimeError('No TTS backend available (install pyttsx3 or gTTS).')

    def play(self):
        ensure_pygame()
        if not self.audio_file or not os.path.exists(self.audio_file):
            raise RuntimeError("No audio file to play. Generate it first.")
        if not PYGAME_AVAILABLE:
            raise RuntimeError("pygame not installed. Install pygame for playback.")
        with self.lock:
            if not self.audio_file:
                raise RuntimeError('No audio file generated yet')
            pygame.mixer.music.load(self.audio_file)
            pygame.mixer.music.play()
            self.is_playing = True

    def pause(self):
        ensure_pygame()
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.pause()
            self.is_playing = False

    def resume(self):
        ensure_pygame()
        pygame.mixer.music.unpause()
        self.is_playing = True

    def stop(self):
        ensure_pygame()
        pygame.mixer.music.stop()
        self.is_playing = False

    def replay(self):
        self.stop()
        self.play()

    def cleanup(self):
        if self.audio_file and os.path.exists(self.audio_file):
            try:
                os.remove(self.audio_file)
            except Exception:
                pass

       

# ---------------------- GUI App ----------------------

class EnglishLearningApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('English Multi-language Learning App')
        self.geometry('900x650')
        self.resizable(True, True)

        self.languages = {
            'English (en)': 'en',
            'Hindi (hi)': 'hi',
            'Spanish (es)': 'es',
            'French (fr)': 'fr',
            'German (de)': 'de',
            'Tamil (ta)': 'ta',
            'Telugu (te)': 'te',
        }

        self.notes_file = os.path.join(os.path.expanduser('~'), 'english_learning_notes.txt')

        # TTS player
        self.player = TTSPlayer()

        # UI layout
        #self._create_widgets()

        # Random contexts
        self.sample_contexts = [
            "Introduce yourself and talk about your hobbies.",
            "Describe your favorite book and why you like it.",
            "Explain how to prepare your favorite vegetarian dish.",
            "Talk about a memorable trip you took.",
            "Describe a daily routine for a student preparing for exams.",
        ]
        self._create_widgets()

    def _create_widgets(self):
        main = ttk.Notebook(self)
        main.pack(fill='both', expand=True, padx=10, pady=10)

        # Tab 1: Context -> audio
        tab1 = ttk.Frame(main)
        main.add(tab1, text='Practice & Audio')

        left = ttk.Frame(tab1)
        left.pack(side='left', fill='both', expand=True, padx=8, pady=8)

        right = ttk.Frame(tab1)
        right.pack(side='right', fill='y', padx=8, pady=8)

        # Context input
        lbl = ttk.Label(left, text='Enter or paste English context (leave blank for random):')
        lbl.pack(anchor='w')
        self.context_text = scrolledtext.ScrolledText(left, height=12, wrap='word')
        self.context_text.pack(fill='both', expand=False)

        # Buttons and language selection
        controls = ttk.Frame(left)
        controls.pack(fill='x', pady=6)

        self.lang_var = tk.StringVar(value='English (en)')
        ttk.Label(controls, text='Translate audio to (for TTS voice lang):').pack(side='left')
        lang_menu = ttk.OptionMenu(controls, self.lang_var, 'English (en)', *self.languages.keys())
        lang_menu.pack(side='left', padx=6)

        gen_btn = ttk.Button(controls, text='Generate & Play Audio', command=self.on_generate_audio)
        gen_btn.pack(side='left', padx=6)

        # Playback controls
        pb = ttk.Frame(left)
        pb.pack(fill='x', pady=4)
        self.play_btn = ttk.Button(pb, text='Play', command=self.on_play, state='disabled')
        self.play_btn.pack(side='left', padx=4)
        self.pause_btn = ttk.Button(pb, text='Pause', command=self.on_pause, state='disabled')
        self.pause_btn.pack(side='left', padx=4)
        self.replay_btn = ttk.Button(pb, text='Replay', command=self.on_replay, state='disabled')
        self.replay_btn.pack(side='left', padx=4)
        self.stop_btn = ttk.Button(pb, text='Stop', command=self.on_stop, state='disabled')
        self.stop_btn.pack(side='left', padx=4)

        # Right pane: quick samples
        ttk.Label(right, text='Quick samples (click to use):').pack(anchor='w')
        for s in self.sample_contexts:
            btn = ttk.Button(right, text=(s if len(s) < 35 else s[:32] + '...'), command=lambda t=s: self.use_sample(t))
            btn.pack(fill='x', pady=3)

        ttk.Separator(self).pack(fill='x')

        # Tab 2: Word lookup
        tab2 = ttk.Frame(main)
        main.add(tab2, text='Search Word Meaning')

        search_row = ttk.Frame(tab2)
        search_row.pack(fill='x', pady=8, padx=8)
        ttk.Label(search_row, text='Word:').pack(side='left')
        self.word_var = tk.StringVar()
        ttk.Entry(search_row, textvariable=self.word_var).pack(side='left', padx=6)
        ttk.Label(search_row, text='Translate to:').pack(side='left', padx=6)
        self.search_lang_var = tk.StringVar(value='English (en)')
        ttk.OptionMenu(search_row, self.search_lang_var, 'English (en)', *self.languages.keys()).pack(side='left')
        ttk.Button(search_row, text='Search', command=self.on_search_word).pack(side='left', padx=6)

        self.meaning_box = scrolledtext.ScrolledText(tab2, height=12, wrap='word')
        self.meaning_box.pack(fill='both', expand=True, padx=8, pady=6)

        # Tab 3: Notes
        tab3 = ttk.Frame(main)
        main.add(tab3, text='Notes')
        ttk.Label(tab3, text='Write sentences, save and load your notes:').pack(anchor='w', padx=8, pady=6)
        self.notes_area = scrolledtext.ScrolledText(tab3, height=18)
        self.notes_area.pack(fill='both', expand=True, padx=8, pady=6)
        notes_btns = ttk.Frame(tab3)
        notes_btns.pack(fill='x', padx=8, pady=6)
        ttk.Button(notes_btns, text='Save Notes', command=self.save_notes).pack(side='left', padx=6)
        ttk.Button(notes_btns, text='Load Notes', command=self.load_notes).pack(side='left', padx=6)
        ttk.Button(notes_btns, text='Clear Notes', command=lambda: self.notes_area.delete('1.0', 'end')).pack(side='left', padx=6)
    

    # ------------------ Event handlers ------------------

    def use_sample(self, text):
        self.context_text.delete('1.0', 'end')
        self.context_text.insert('1.0', text)

    def on_generate_audio(self):
        text = self.context_text.get('1.0', 'end').strip()
        if not text:
            import random
            text = random.choice(self.sample_contexts)
            self.context_text.insert('1.0', text)

        # generate in background
        self._set_playback_buttons_state('disabled')
        threading.Thread(target=self._generate_and_play_thread, args=(text,), daemon=True).start()

    def _generate_and_play_thread(self, text):
        try:
            lang_key = self.lang_var.get()
            lang_code = self.languages.get(lang_key, 'en')
            self._set_status('Generating audio...')
            audio_path = self.player.generate(text, lang=lang_code)
            self._set_status('Playing...')
            self.player.play()
            self._enable_playback_buttons()
            # wait until playback ends
            while pygame.mixer.music.get_busy():
                time.sleep(0.2)
            self._set_status('Ready')
        except Exception as e:
            print('TTS error:', e)
            messagebox.showerror('TTS Error', str(e))
            self._set_playback_buttons_state('disabled')

    def on_play(self):
        try:
            if pygame.mixer.music.get_busy():
                # already playing
                return
            self.player.play()
            self._set_status('Playing')
        except Exception as e:
            messagebox.showerror('Play Error', str(e))

    def on_pause(self):
        try:
            if self.player.is_playing:
                self.player.pause()
                self.pause_btn.config(text='Resume')
                self._set_status('Paused')
            else:
                self.player.resume()
                self.pause_btn.config(text='Pause')
                self._set_status('Playing')
        except Exception as e:
            messagebox.showerror('Pause Error', str(e))

    def on_replay(self):
        try:
            self.player.replay()
            self._set_status('Playing')
        except Exception as e:
            messagebox.showerror('Replay Error', str(e))

    def on_stop(self):
        try:
            self.player.stop()
            self._set_status('Stopped')
        except Exception as e:
            messagebox.showerror('Stop Error', str(e))

    def _set_status(self, text):
        # place a small status label at bottom
        if not hasattr(self, 'status_lbl'):
            self.status_lbl = ttk.Label(self, text='')
            self.status_lbl.pack(side='bottom', fill='x')
        self.status_lbl.config(text=text)

    def _enable_playback_buttons(self):
        self._set_playback_buttons_state('normal')
        self.pause_btn.config(text='Pause')

    def _set_playback_buttons_state(self, state):
        for b in (self.play_btn, self.pause_btn, self.replay_btn, self.stop_btn):
            b.config(state=state)

    # ------------------ Word lookup ------------------

    def on_search_word(self):
        word = self.word_var.get().strip()
        if not word:
            messagebox.showinfo('Input required', 'Please type a word to search for meaning.')
            return
        threading.Thread(target=self._fetch_meaning_thread, args=(word,), daemon=True).start()

    def _fetch_meaning_thread(self, word):
        try:
            self.meaning_box.delete('1.0', 'end')
            self.meaning_box.insert('1.0', f'Searching meaning for "{word}"...\n')
            # Use free dictionary API
            url = f'https://api.dictionaryapi.dev/api/v2/entries/en/{word}'
            resp = requests.get(url, timeout=8)
            if resp.status_code != 200:
                self.meaning_box.insert('end', f'No definition found for "{word}".\n')
                return
            data = resp.json()
            out_lines = []
            for entry in data:
                word_title = entry.get('word')
                out_lines.append(f'Word: {word_title}\n')
                for meaning in entry.get('meanings', []):
                    part = meaning.get('partOfSpeech')
                    out_lines.append(f'Part of speech: {part}')
                    for d in meaning.get('definitions', []):
                        definition = d.get('definition')
                        example = d.get('example')
                        out_lines.append(f' - Definition: {definition}')
                        if example:
                            out_lines.append(f'   Example: {example}')
                    out_lines.append('\n')
            full_text = '\n'.join(out_lines)
            # translate
            target_key = self.search_lang_var.get()
            target_code = self.languages.get(target_key, 'en')
            if target_code != 'en':
                try:
                    translator = GoogleTranslator(source='auto', target=target_code)
                    translated = translator.translate(full_text)
                    full_text = '--- Original (English) ---\n' + full_text + '\n\n--- Translated ---\n' + translated
                except Exception as e:
                    full_text += f'\n\n(Translation failed: {e})'

            self.meaning_box.delete('1.0', 'end')
            self.meaning_box.insert('1.0', full_text)
        except Exception as e:
            print('Meaning lookup error:', e)
            self.meaning_box.insert('end', f'Error: {e}')

    # ------------------ Notes ------------------

    def save_notes(self):
        text = self.notes_area.get('1.0', 'end').strip()
        if not text:
            messagebox.showinfo('No notes', 'There is nothing to save.')
            return
        try:
            with open(self.notes_file, 'w', encoding='utf-8') as f:
                f.write(text)
            messagebox.showinfo('Saved', f'Notes saved to {self.notes_file}')
        except Exception as e:
            messagebox.showerror('Save Error', str(e))

    def load_notes(self):
        if not os.path.exists(self.notes_file):
            messagebox.showinfo('No notes file', 'No saved notes found.')
            return
        try:
            with open(self.notes_file, 'r', encoding='utf-8') as f:
                data = f.read()
            self.notes_area.delete('1.0', 'end')
            self.notes_area.insert('1.0', data)
            messagebox.showinfo('Loaded', f'Notes loaded from {self.notes_file}')
        except Exception as e:
            messagebox.showerror('Load Error', str(e))

    # ------------------ Cleanup ------------------

    def on_close(self):
        try:
            self.player.cleanup()
            if PYGAME_AVAILABLE:
                pygame.mixer.quit()
        except Exception:
            pass
        self.destroy()

# ---------------------- Run App ----------------------

if __name__ == '__main__':
    app = EnglishLearningApp()
    app.protocol('WM_DELETE_WINDOW', app.on_close)
    app.mainloop()
