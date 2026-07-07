import threading
import tkinter.messagebox as messagebox
import customtkinter as ctk

from src.core.llm_client import ask_llm
from src.voice.listener import listen_once
from src.voice.speaker import speak, create_engine
from src.memory.db import (
    init_db,
    list_conversations,
    get_or_create_conversation,
    save_message,
    load_history,
    delete_conversation,
)
from src.files.reader import extract_file_content

ctk.set_appearance_mode("light")

# --- Palette officielle du design Aura AI (thème clair) ---
COLOR_BG_MAIN = "#F7F9FB"          # background
COLOR_BG_SIDEBAR = "#FFFFFF"       # surface-container-lowest
COLOR_SURFACE_LOW = "#F2F4F6"      # surface-container-low
COLOR_SURFACE = "#ECEEF0"          # surface-container
COLOR_BORDER = "#E0E3E5"           # surface-variant / outline-variant clair
COLOR_ACCENT = "#4648D4"           # primary
COLOR_ACCENT_HOVER = "#3739B0"
COLOR_ACCENT_LIGHT = "#E1E0FF"     # primary-fixed (fond léger sélection)
COLOR_TERTIARY = "#8127CF"
COLOR_USER_BUBBLE = "#4648D4"
COLOR_BOT_BUBBLE = "#ECEEF0"
COLOR_TEXT = "#191C1E"             # on-surface
COLOR_TEXT_MUTED = "#5B5A6B"       # on-surface-variant
COLOR_TEXT_ON_ACCENT = "#FFFFFF"


class AtlasApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Atlas AI")
        self.geometry("1150x720")
        self.minsize(850, 560)
        self.configure(fg_color=COLOR_BG_MAIN)

        init_db()

        self.conv_id = None
        self.conv_name = None
        self.history = []
        self.voice_enabled = True
        self.speaking_engine = None
        self.speaking_button = None

        self._build_layout()
        self._refresh_conversation_list()

        existing = list_conversations()
        start_name = existing[0] if existing else self._generate_unique_name()
        self._open_conversation(start_name)

    # ---------- Construction de l'interface ----------

    def _build_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Sidebar ---
        self.sidebar = ctk.CTkFrame(self, width=260, corner_radius=0, fg_color=COLOR_BG_SIDEBAR,
                                     border_width=0)
        self.sidebar.grid(row=0, column=0, sticky="nswe")
        self.sidebar.grid_rowconfigure(2, weight=1)
        self.sidebar.grid_propagate(False)

        # séparateur visuel à droite de la sidebar
        separator = ctk.CTkFrame(self, width=1, fg_color=COLOR_BORDER)
        separator.place(x=260, y=0, relheight=1)

        title_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        title_frame.grid(row=0, column=0, padx=20, pady=(24, 16), sticky="w")

        logo_badge = ctk.CTkLabel(
            title_frame, text="⚡", width=36, height=36, corner_radius=10,
            fg_color=COLOR_ACCENT, text_color="#FFFFFF", font=ctk.CTkFont(size=16, weight="bold"),
        )
        logo_badge.grid(row=0, column=0, rowspan=2, padx=(0, 10))

        ctk.CTkLabel(
            title_frame, text="Atlas AI", font=ctk.CTkFont(size=19, weight="bold"), text_color=COLOR_TEXT
        ).grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(
            title_frame, text="Assistant local", font=ctk.CTkFont(size=12), text_color=COLOR_TEXT_MUTED
        ).grid(row=1, column=1, sticky="w")

        self.new_conv_btn = ctk.CTkButton(
            self.sidebar,
            text="+  Nouvelle discussion",
            command=self._new_conversation_dialog,
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            text_color="#FFFFFF",
            corner_radius=10,
            height=42,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.new_conv_btn.grid(row=1, column=0, padx=16, pady=(0, 16), sticky="we")

        self.conv_list_frame = ctk.CTkScrollableFrame(
            self.sidebar, label_text="Discussions", fg_color="transparent",
            label_text_color=COLOR_TEXT_MUTED,
        )
        self.conv_list_frame.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="nswe")

        self.voice_toggle_btn = ctk.CTkButton(
            self.sidebar,
            text="🔊  Lecture vocale : ON",
            command=self._toggle_voice,
            fg_color=COLOR_SURFACE,
            hover_color=COLOR_BORDER,
            text_color=COLOR_TEXT,
            corner_radius=10,
            height=38,
        )
        self.voice_toggle_btn.grid(row=3, column=0, padx=16, pady=16, sticky="we")

        # --- Zone principale ---
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color=COLOR_BG_MAIN)
        self.main_frame.grid(row=0, column=1, sticky="nswe")
        self.main_frame.grid_rowconfigure(1, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        header_frame.grid(row=0, column=0, padx=28, pady=(20, 8), sticky="we")

        self.header_label = ctk.CTkLabel(
            header_frame, text="", font=ctk.CTkFont(size=19, weight="bold"), text_color=COLOR_TEXT
        )
        self.header_label.pack(side="left")

        self.chat_frame = ctk.CTkScrollableFrame(self.main_frame, fg_color="transparent")
        self.chat_frame.grid(row=1, column=0, padx=28, pady=10, sticky="nswe")
        self.chat_frame.grid_columnconfigure(0, weight=1)

        # --- Zone de saisie (bas) ---
        input_bar = ctk.CTkFrame(self.main_frame, fg_color=COLOR_BG_SIDEBAR, corner_radius=24,
                                  border_width=1, border_color=COLOR_BORDER)
        input_bar.grid(row=2, column=0, padx=28, pady=(0, 28), sticky="we")
        input_bar.grid_columnconfigure(0, weight=1)

        self.entry = ctk.CTkEntry(
            input_bar,
            placeholder_text="Écris ton message...",
            height=46,
            fg_color="transparent",
            border_width=0,
            text_color=COLOR_TEXT,
            placeholder_text_color=COLOR_TEXT_MUTED,
            font=ctk.CTkFont(size=14),
        )
        self.entry.grid(row=0, column=0, sticky="we", padx=(16, 8), pady=8)
        self.entry.bind("<Return>", lambda event: self._send_text_message())

        self.mic_btn = ctk.CTkButton(
            input_bar, text="🎤", width=44, height=44, corner_radius=22,
            fg_color=COLOR_SURFACE, hover_color=COLOR_BORDER, text_color=COLOR_TEXT,
            command=self._start_mic,
        )
        self.mic_btn.grid(row=0, column=1, padx=4, pady=6)

        self.file_btn = ctk.CTkButton(
            input_bar, text="📎", width=44, height=44, corner_radius=22,
            fg_color=COLOR_SURFACE, hover_color=COLOR_BORDER, text_color=COLOR_TEXT,
            command=self._attach_file,
        )
        self.file_btn.grid(row=0, column=2, padx=4, pady=6)

        self.send_btn = ctk.CTkButton(
            input_bar, text="➤", width=44, height=44, corner_radius=22,
            fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER, text_color="#FFFFFF",
            font=ctk.CTkFont(size=16, weight="bold"), command=self._send_text_message,
        )
        self.send_btn.grid(row=0, column=3, padx=(4, 8), pady=6)

    # ---------- Gestion des discussions ----------

    def _generate_unique_name(self) -> str:
        existing = set(list_conversations())
        i = 1
        while f"Discussion {i}" in existing:
            i += 1
        return f"Discussion {i}"

    def _refresh_conversation_list(self):
        for widget in self.conv_list_frame.winfo_children():
            widget.destroy()

        for name in list_conversations():
            row = ctk.CTkFrame(self.conv_list_frame, fg_color="transparent")
            row.pack(fill="x", pady=2)
            row.grid_columnconfigure(0, weight=1)

            is_active = name == self.conv_name
            btn = ctk.CTkButton(
                row,
                text=name,
                fg_color=COLOR_ACCENT_LIGHT if is_active else "transparent",
                hover_color=COLOR_SURFACE_LOW,
                text_color=COLOR_ACCENT if is_active else COLOR_TEXT,
                anchor="w",
                corner_radius=8,
                font=ctk.CTkFont(size=13, weight="bold" if is_active else "normal"),
                command=lambda n=name: self._open_conversation(n),
            )
            btn.grid(row=0, column=0, sticky="we")

            del_btn = ctk.CTkButton(
                row,
                text="🗑",
                width=28,
                height=28,
                fg_color="transparent",
                text_color=COLOR_TEXT_MUTED,
                hover_color="#FFDAD6",
                command=lambda n=name: self._delete_conversation(n),
            )
            del_btn.grid(row=0, column=1, padx=(4, 0))

    def _delete_conversation(self, name: str):
        confirm = messagebox.askyesno(
            "Supprimer la discussion",
            f"Supprimer définitivement '{name}' et tous ses messages ?",
        )
        if not confirm:
            return

        conv_id = get_or_create_conversation(name)
        delete_conversation(conv_id)

        remaining = list_conversations()

        if name == self.conv_name:
            next_name = remaining[0] if remaining else self._generate_unique_name()
            self._open_conversation(next_name)
        else:
            self._refresh_conversation_list()

    def _new_conversation_dialog(self):
        dialog = ctk.CTkInputDialog(text="Nom de la nouvelle discussion :", title="Nouvelle discussion")
        name = dialog.get_input()
        if name and name.strip():
            self._open_conversation(name.strip())

    def _open_conversation(self, name: str):
        self.conv_id = get_or_create_conversation(name)
        self.conv_name = name
        self.history = load_history(self.conv_id)

        self.header_label.configure(text=name)
        self._clear_chat_display()

        if not self.history:
            self._show_welcome_screen()
        else:
            for msg in self.history:
                self._display_message(msg["role"], msg["content"])

        self._refresh_conversation_list()

    # ---------- Écran d'accueil (discussion vide) ----------

    def _show_welcome_screen(self):
        wrap = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        wrap.pack(expand=True, fill="both", pady=60)

        ctk.CTkLabel(
            wrap, text="Bonjour, comment puis-je vous aider aujourd'hui ?",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=COLOR_TEXT,
        ).pack(pady=(0, 6))
        ctk.CTkLabel(
            wrap, text="Propulsé par Atlas AI • Assistant local et gratuit",
            font=ctk.CTkFont(size=13), text_color=COLOR_TEXT_MUTED,
        ).pack(pady=(0, 30))

        suggestions_frame = ctk.CTkFrame(wrap, fg_color="transparent")
        suggestions_frame.pack()

        suggestions = [
            ("💻", "Aide-moi à coder", "Génère un script Python pour automatiser une tâche."),
            ("📄", "Analyse un fichier", "Résume un PDF, Word ou Excel que tu m'envoies."),
            ("💡", "Idées créatives", "Trouve des concepts pour mon prochain projet."),
        ]

        for i, (icon, title_text, subtitle) in enumerate(suggestions):
            card = ctk.CTkFrame(
                suggestions_frame, fg_color=COLOR_BG_SIDEBAR, corner_radius=14,
                border_width=1, border_color=COLOR_BORDER, width=220, height=140,
            )
            card.grid(row=0, column=i, padx=8)
            card.grid_propagate(False)

            ctk.CTkLabel(card, text=icon, font=ctk.CTkFont(size=20)).pack(anchor="w", padx=16, pady=(16, 4))
            ctk.CTkLabel(
                card, text=title_text, font=ctk.CTkFont(size=13, weight="bold"),
                text_color=COLOR_TEXT, justify="left",
            ).pack(anchor="w", padx=16)
            ctk.CTkLabel(
                card, text=subtitle, font=ctk.CTkFont(size=11), text_color=COLOR_TEXT_MUTED,
                justify="left", wraplength=190,
            ).pack(anchor="w", padx=16, pady=(4, 0))

            card.bind("<Button-1>", lambda e, t=title_text: self._prefill_entry(t))
            for child in card.winfo_children():
                child.bind("<Button-1>", lambda e, t=title_text: self._prefill_entry(t))

    def _prefill_entry(self, text: str):
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        self.entry.focus()

    # ---------- Affichage des messages ----------

    def _clear_chat_display(self):
        self.chat_frame.destroy()
        self.chat_frame = ctk.CTkScrollableFrame(self.main_frame, fg_color="transparent")
        self.chat_frame.grid(row=1, column=0, padx=28, pady=10, sticky="nswe")
        self.chat_frame.grid_columnconfigure(0, weight=1)

    def _display_message(self, role: str, content: str):
        is_user = role == "user"

        bubble_color = COLOR_USER_BUBBLE if is_user else COLOR_BOT_BUBBLE
        text_color = "#FFFFFF" if is_user else COLOR_TEXT
        anchor_side = "right" if is_user else "left"

        display_text = content
        if len(display_text) > 6000:
            display_text = display_text[:6000] + "\n\n[... message tronqué dans l'affichage (trop long) ...]"

        row = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        row.pack(fill="x", pady=8)

        col_wrap = ctk.CTkFrame(row, fg_color="transparent")
        col_wrap.pack(side=anchor_side, padx=10)

        content_row = ctk.CTkFrame(col_wrap, fg_color="transparent")
        content_row.pack(anchor=("e" if is_user else "w"))

        if not is_user:
            avatar = ctk.CTkLabel(
                content_row, text="⚡", width=28, height=28, corner_radius=8,
                fg_color=COLOR_ACCENT, text_color="#FFFFFF", font=ctk.CTkFont(size=13),
            )
            avatar.pack(side="left", padx=(0, 8), anchor="n")

        bubble = ctk.CTkLabel(
            content_row,
            text=display_text,
            fg_color=bubble_color,
            text_color=text_color,
            corner_radius=16,
            justify="left",
            wraplength=560,
            padx=14,
            pady=10,
            font=ctk.CTkFont(size=13),
        )
        bubble.pack(side="left")

        # ligne de boutons secondaires (copier + écouter)
        actions_row = ctk.CTkFrame(col_wrap, fg_color="transparent")
        actions_row.pack(anchor="e" if is_user else "w", pady=(2, 0),
                          padx=(0, 0) if is_user else (36, 0))

        copy_btn = ctk.CTkButton(
            actions_row, text="📋 Copier", width=80, height=24,
            fg_color="transparent", hover_color=COLOR_SURFACE_LOW,
            text_color=COLOR_TEXT_MUTED, font=ctk.CTkFont(size=11),
        )
        copy_btn.configure(command=lambda t=content, b=copy_btn: self._copy_to_clipboard(t, b))
        copy_btn.pack(side="left", padx=(0, 4))

        if not is_user:
            speak_btn = ctk.CTkButton(
                actions_row, text="🔊 Écouter", width=90, height=24,
                fg_color="transparent", hover_color=COLOR_SURFACE_LOW,
                text_color=COLOR_TEXT_MUTED, font=ctk.CTkFont(size=11),
            )
            speak_btn.configure(command=lambda t=content, b=speak_btn: self._toggle_speech(t, b))
            speak_btn.pack(side="left")

        self.chat_frame.update_idletasks()
        self.after(50, lambda: self.chat_frame._parent_canvas.yview_moveto(1.0))

    # ---------- Envoi de message texte ----------

    def _send_text_message(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self._handle_user_message(text)

    def _handle_user_message(self, text: str):
        if not self.history:
            self._clear_chat_display()

        self._display_message("user", text)
        self.send_btn.configure(state="disabled")
        self._show_typing_indicator()

        thread = threading.Thread(target=self._get_response_async, args=(text,))
        thread.start()

    def _show_typing_indicator(self):
        self.typing_row = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        self.typing_row.pack(fill="x", pady=6)
        self.typing_label = ctk.CTkLabel(
            self.typing_row,
            text="Atlas réfléchit",
            fg_color=COLOR_BOT_BUBBLE,
            text_color=COLOR_TEXT_MUTED,
            corner_radius=16,
            padx=14,
            pady=10,
            font=ctk.CTkFont(size=13, slant="italic"),
        )
        self.typing_label.pack(side="left", padx=10)
        self._typing_dots = 0
        self._animate_typing()
        self.after(50, lambda: self.chat_frame._parent_canvas.yview_moveto(1.0))

    def _animate_typing(self):
        if not hasattr(self, "typing_row") or not self.typing_row.winfo_exists():
            return
        self._typing_dots = (self._typing_dots + 1) % 4
        self.typing_label.configure(text="Atlas réfléchit" + "." * self._typing_dots)
        self.after(400, self._animate_typing)

    def _hide_typing_indicator(self):
        if hasattr(self, "typing_row") and self.typing_row.winfo_exists():
            self.typing_row.destroy()

    def _get_response_async(self, text: str):
        response = ask_llm(text, self.history)

        self.history.append({"role": "user", "content": text})
        self.history.append({"role": "assistant", "content": response})

        save_message(self.conv_id, "user", text)
        save_message(self.conv_id, "assistant", response)

        self.after(0, lambda: self._on_response_ready(response))

    def _on_response_ready(self, response: str):
        self._hide_typing_indicator()
        self._display_message("assistant", response)
        self.send_btn.configure(state="normal")

    # ---------- Micro ----------

    def _start_mic(self):
        self.mic_btn.configure(state="disabled", text="...")
        threading.Thread(target=self._listen_async).start()

    def _listen_async(self):
        text = listen_once()
        self.after(0, lambda: self._on_mic_result(text))

    def _on_mic_result(self, text: str):
        self.mic_btn.configure(state="normal", text="🎤")
        if text:
            self._handle_user_message(text)

    # ---------- Fichiers ----------

    def _attach_file(self):
        file_path = ctk.filedialog.askopenfilename(
            title="Choisir un fichier",
            filetypes=[
                ("Documents", "*.pdf *.docx *.xlsx *.xlsm *.png *.jpg *.jpeg *.webp *.bmp"),
                ("Tous les fichiers", "*.*"),
            ],
        )
        if not file_path:
            return

        if not self.history:
            self._clear_chat_display()

        self._display_message("user", f"📎 Fichier envoyé : {file_path.split('/')[-1]}")
        self.file_btn.configure(state="disabled")
        self._show_typing_indicator()

        threading.Thread(target=self._read_file_async, args=(file_path,)).start()

    def _read_file_async(self, file_path: str):
        content = extract_file_content(file_path)

        context_message = (
            f"Voici le contenu du fichier '{file_path}' que l'utilisateur vient de partager :\n\n"
            f"{content}\n\nTu peux répondre à ses questions à ce sujet."
        )
        ack_message = "J'ai bien lu le fichier, pose-moi tes questions dessus."

        self.history.append({"role": "user", "content": context_message})
        self.history.append({"role": "assistant", "content": ack_message})

        save_message(self.conv_id, "user", context_message)
        save_message(self.conv_id, "assistant", ack_message)

        self.after(0, lambda: self._on_file_ready(ack_message))

    def _on_file_ready(self, ack_message: str):
        self._hide_typing_indicator()
        self._display_message("assistant", ack_message)
        self.file_btn.configure(state="normal")

    # ---------- Réglages ----------

    def _toggle_voice(self):
        self.voice_enabled = not self.voice_enabled
        label = "🔊  Lecture vocale : ON" if self.voice_enabled else "🔇  Lecture vocale : OFF"
        self.voice_toggle_btn.configure(text=label)

    def _toggle_speech(self, text: str, button):
        if not self.voice_enabled:
            return

        if self.speaking_button is button and self.speaking_engine is not None:
            self._stop_speaking()
            return

        if self.speaking_engine is not None:
            self._stop_speaking()

        button.configure(text="⏹ Arrêter")
        self.speaking_button = button
        threading.Thread(target=self._speak_thread, args=(text, button), daemon=True).start()

    def _speak_thread(self, text: str, button):
        engine = create_engine()
        self.speaking_engine = engine
        try:
            engine.say(text)
            engine.runAndWait()
        except Exception:
            pass
        finally:
            self.after(0, lambda: self._on_speech_finished(button))

    def _on_speech_finished(self, button):
        if self.speaking_button is button:
            self.speaking_engine = None
            self.speaking_button = None
        try:
            if button.winfo_exists():
                button.configure(text="🔊 Écouter")
        except Exception:
            pass

    def _stop_speaking(self):
        if self.speaking_engine is not None:
            try:
                self.speaking_engine.stop()
            except Exception:
                pass
        if self.speaking_button is not None:
            try:
                if self.speaking_button.winfo_exists():
                    self.speaking_button.configure(text="🔊 Écouter")
            except Exception:
                pass
        self.speaking_engine = None
        self.speaking_button = None

    def _copy_to_clipboard(self, text: str, button):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()

        original_text = "📋 Copier"
        button.configure(text="✅ Copié !", text_color="#1E8E5A")
        self.after(1200, lambda: self._reset_copy_button(button, original_text))

    def _reset_copy_button(self, button, original_text: str):
        try:
            if button.winfo_exists():
                button.configure(text=original_text, text_color=COLOR_TEXT_MUTED)
        except Exception:
            pass


def run_app():
    app = AtlasApp()
    app.mainloop()


if __name__ == "__main__":
    run_app()