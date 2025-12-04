# GUI application for exploring movies with TMDb data.
#
# The Movie Night Assistant lets users search TMDb, view detailed metadata,
# generate curated double-feature pairings, and explore random genre picks.
# This file contains the complete Tkinter UI and supporting helper logic.

import io
import tkinter as tk
from tkinter import ttk, messagebox

import requests
from PIL import Image, ImageTk

from client import TMDbClient
from models import Movie


POPULAR_GENRES = [
    "Action",
    "Comedy",
    "Drama",
    "Romance",
    "Science Fiction"
]
# Subset of TMDb genres we highlight inside the random generator dialog.


class MovieApp(tk.Tk):
    # This is our main application window - it handles everything from showing
    # search results to displaying movie details and recommendations.

    def __init__(self):
        # Set up the window, grab our API client, create some caches to make things
        # snappy, and build out all the UI components. We cache genres, recommendations,
        # and poster images so we don't have to keep hitting the API for the same data.
        super().__init__()
        self.title("🎬 Movie Night Assistant")
        self.geometry("1200x700")
        
        self.configure(bg="#f0f2f5")
        self._configure_styles()

        self.client = TMDbClient()
        # Cache everything we can to avoid hammering the API. Genre names don't change often,
        # recommendations for a movie stay the same, and poster images definitely don't need
        # to be re-downloaded every time someone clicks back to a movie they already looked at.
        self.genre_lookup: dict[int, str] = {}
        self.recommendation_cache: dict[int, list[dict]] = {}
        self.poster_cache: dict[str, ImageTk.PhotoImage] = {}
        self._load_genres()
        self.current_movies: list[Movie] = []

        self._build_ui()
        
        self.center_window()

    def _configure_styles(self):
        # Set up some visual styles so everything looks consistent. Buttons, labels,
        # headers - they all get their fonts and colors defined here instead of scattered
        # throughout the code. Makes it way easier to change the look later.
        style = ttk.Style()
        
        style.configure("Search.TButton",
                       padding=(20, 10),
                       font=("Segoe UI", 10, "bold"))
        
        style.configure("Header.TLabel",
                       font=("Segoe UI", 16, "bold"),
                       foreground="#1a202c",
                       background="#f0f2f5")
        
        style.configure("Subtitle.TLabel",
                       font=("Segoe UI", 12),
                       foreground="#2d3748",
                       background="#f0f2f5")
        
        style.configure("MovieTitle.TLabel",
                       font=("Segoe UI", 18, "bold"),
                       foreground="#1a202c",
                       background="#ffffff")
        
        style.configure("Info.TLabel",
                       font=("Segoe UI", 10),
                       foreground="#718096",
                       background="#ffffff")
    
    def center_window(self):
        # Nobody likes when a window spawns in a random corner of the screen.
        # This figures out where the center is and puts the window there.
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")

    def _load_genres(self):
        # Grab the genre list from TMDb once at startup. If something goes wrong,
        # we just won't show genre names - no big deal, the app still works.
        try:
            genres = self.client.get_genre_list()
        except Exception:
            self.genre_lookup = {}
            return
        self.genre_lookup = {g["id"]: g["name"] for g in genres}

    def _genre_label(self, movie: Movie | None) -> str:
        # Look up the genre name for a movie so we can use it in taglines.
        # If we can't find one, just say "movie" instead of crashing.
        if not movie or not movie.genre_ids:
            return "movie"
        genre_id = movie.genre_ids[0]
        return self.genre_lookup.get(genre_id, "movie")

    def _build_ui(self):
        # Build out the entire interface - header, search bar, results list, detail panel.
        # It's a lot of widget setup, but basically: left side shows search results,
        # right side shows details about whatever movie you clicked on.
        # --- Hero Header -------------------------------------------------
        header_frame = tk.Frame(self, bg="#667eea", height=80)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        header_content = tk.Frame(header_frame, bg="#667eea")
        header_content.pack(expand=True, fill=tk.BOTH, padx=30, pady=20)
        
        title_label = tk.Label(header_content, 
                              text="🎬 Movie Night Assistant", 
                              font=("Segoe UI", 24, "bold"),
                              fg="#ffffff", bg="#667eea")
        title_label.pack(side=tk.LEFT, anchor="w")
        
        subtitle_label = tk.Label(header_content,
                                 text="Santino's Movie Database Explorer",
                                 font=("Segoe UI", 11),
                                 fg="#e2e8f0", bg="#667eea")
        subtitle_label.pack(side=tk.LEFT, anchor="w", padx=(20, 0))

        # --- Search / Random Controls -----------------------------------
        # Search bar up top - type a movie name and hit enter or click Search.
        # The Random button lets you pick a genre and get some curated picks.
        search_frame = tk.Frame(self, bg="#f0f2f5")
        search_frame.pack(fill=tk.X, padx=30, pady=30)

        search_container = tk.Frame(search_frame, bg="#ffffff", relief="solid", bd=1)
        search_container.pack(fill=tk.X)
        
        search_inner = tk.Frame(search_container, bg="#ffffff")
        search_inner.pack(fill=tk.X, padx=20, pady=15)

        search_label = tk.Label(search_inner, text="Search for movies", 
                               font=("Segoe UI", 12, "bold"),
                               fg="#1a202c", bg="#ffffff")
        search_label.pack(anchor="w", pady=(0, 8))

        entry_frame = tk.Frame(search_inner, bg="#ffffff")
        entry_frame.pack(fill=tk.X)

        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(entry_frame, 
                                   textvariable=self.search_var,
                                   font=("Segoe UI", 11),
                                   relief="solid", bd=1,
                                   highlightthickness=2,
                                   highlightcolor="#667eea",
                                   highlightbackground="#e2e8f0")
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=8, ipadx=12)
        self.search_entry.bind("<Return>", lambda e: self.on_search())

        search_button = tk.Button(entry_frame, 
                                text="Search",
                                font=("Segoe UI", 11, "bold"),
                                bg="#667eea", fg="#ffffff",
                                relief="flat", bd=0,
                                padx=30, pady=10,
                                cursor="hand2",
                                command=self.on_search)
        search_button.pack(side=tk.RIGHT, padx=(15, 0))

        random_button = tk.Button(entry_frame, 
                                text="🎲 Random",
                                font=("Segoe UI", 11, "bold"),
                                bg="#48bb78", fg="#ffffff",
                                relief="flat", bd=0,
                                padx=25, pady=10,
                                cursor="hand2",
                                command=self.on_random_movies)
        random_button.pack(side=tk.RIGHT, padx=(5, 0))

        # --- Body Layout: results (left) vs details (right) -------------
        # Split the window into two panels - results on the left, details on the right.
        # Click something in the list and the details show up with poster, info, and
        # some movie recommendations you might also like.
        content_frame = tk.Frame(self, bg="#f0f2f5")
        content_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 30))

        left_panel = tk.Frame(content_frame, bg="#ffffff", relief="solid", bd=1)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 15))

        left_header = tk.Frame(left_panel, bg="#ffffff")
        left_header.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        self.results_title = tk.Label(left_header, text="Search Results", 
                               font=("Segoe UI", 14, "bold"),
                               fg="#1a202c", bg="#ffffff")
        self.results_title.pack(anchor="w")

        listbox_frame = tk.Frame(left_panel, bg="#ffffff")
        listbox_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))

        self.results_listbox = tk.Listbox(listbox_frame,
                                        font=("Segoe UI", 10),
                                        selectbackground="#667eea",
                                        selectforeground="#ffffff",
                                        highlightthickness=0,
                                        relief="flat",
                                        bg="#f7fafc",
                                        fg="#2d3748",
                                        activestyle="none",
                                        selectmode=tk.SINGLE,
                                        exportselection=False)

        scrollbar = tk.Scrollbar(listbox_frame, orient="vertical")
        self.results_listbox.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.results_listbox.yview)

        self.results_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        def on_listbox_mousewheel(event):
            self.results_listbox.yview_scroll(int(-1 * (event.delta / 120)), "units")

        # Make the mousewheel work whether you're hovering over the list or just
        # near it - there's nothing worse than scrolling not working for no reason.
        listbox_frame.bind("<MouseWheel>", on_listbox_mousewheel)
        self.results_listbox.bind("<MouseWheel>", on_listbox_mousewheel)

        self.results_listbox.bind("<<ListboxSelect>>", self.on_result_selected)
        self.results_listbox.bind("<Double-Button-1>", self.on_double_click_deselect)
        self.results_listbox.bind("<Button-3>", self.on_right_click_deselect)

        # --- Detailed inspector -----------------------------------------
        # This is where all the good stuff shows up - poster, title, rating,
        # description, and recommendations for movies you might want to watch next.
        right_panel = tk.Frame(content_frame, bg="#ffffff", relief="solid", bd=1)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        right_header = tk.Frame(right_panel, bg="#ffffff")
        right_header.pack(fill=tk.X, padx=25, pady=(25, 15))
        
        details_title = tk.Label(right_header, text="Movie Details", 
                               font=("Segoe UI", 14, "bold"),
                               fg="#1a202c", bg="#ffffff")
        details_title.pack(anchor="w")

        detail_container = tk.Frame(right_panel, bg="#ffffff")
        detail_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 20))

        # Some movie descriptions are really long, so we need a scrollable area.
        # Canvas + Frame is the Tkinter way to do this - a bit awkward but it works.
        self.detail_canvas = tk.Canvas(detail_container, bg="#ffffff", highlightthickness=0)
        detail_scrollbar = tk.Scrollbar(detail_container, orient="vertical", command=self.detail_canvas.yview)
        self.detail_canvas.configure(yscrollcommand=detail_scrollbar.set)

        self.detail_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        detail_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        details_content = tk.Frame(self.detail_canvas, bg="#ffffff")
        detail_window = self.detail_canvas.create_window((0, 0), window=details_content, anchor="nw")

        def _configure_scroll_region(event):
            self.detail_canvas.configure(scrollregion=self.detail_canvas.bbox("all"))

        def _resize_window(event):
            self.detail_canvas.itemconfig(detail_window, width=event.width)

        details_content.bind("<Configure>", _configure_scroll_region)
        self.detail_canvas.bind("<Configure>", _resize_window)

        poster_frame = tk.Frame(details_content, bg="#ffffff")
        poster_frame.pack(fill=tk.X, pady=(0, 15))

        # Start with placeholder text, then swap in the actual poster once it downloads.
        # We cache these so you don't have to wait every time you go back to a movie.
        self.poster_label = tk.Label(poster_frame, bg="#f7fafc", relief="solid", bd=1, justify="center")
        self.poster_label.pack(anchor="w")
        self.poster_image = None

        self.title_label = tk.Label(details_content, text="", 
                                  font=("Segoe UI", 20, "bold"),
                                  fg="#1a202c", bg="#ffffff",
                                  wraplength=400, justify="left")
        self.title_label.pack(anchor="w", pady=(0, 15))

        self.info_label = tk.Label(details_content, text="", 
                                 font=("Segoe UI", 10),
                                 fg="#718096", bg="#ffffff",
                                 justify="left")
        self.info_label.pack(anchor="w", pady=(0, 20))

        overview_label = tk.Label(details_content, text="Overview", 
                    font=("Segoe UI", 12, "bold"),
                    fg="#1a202c", bg="#ffffff")
        overview_label.pack(anchor="w", pady=(0, 8))

        # Movie overview text - wraps at a reasonable width so you don't have to
        # scroll horizontally. If it's super long, you just scroll down instead.
        self.overview_message = tk.Label(details_content,
                         text="",
                         font=("Segoe UI", 10),
                         fg="#2d3748",
                         bg="#f7fafc",
                         justify="left",
                         wraplength=460,
                         anchor="nw",
                         padx=15,
                         pady=15,
                         relief="solid",
                         bd=1)
        self.overview_message.pack(fill=tk.X)

        double_label = tk.Label(details_content, text="Double Feature Pairings",
                    font=("Segoe UI", 12, "bold"),
                    fg="#1a202c", bg="#ffffff")
        double_label.pack(anchor="w", pady=(15, 8))

        # This is where we show the "you might also like" recommendations.
        # We theme them with fun names like "Perfect Pairing" or "Throwback Twist"
        # and let you load them directly without having to search again.
        self.double_feature_container = tk.Frame(details_content, bg="#ffffff")
        self.double_feature_container.pack(fill=tk.X, pady=(0, 10))
        self.show_double_feature_message("Double feature suggestions will appear here after you choose a movie.")

    def on_search(self):
        # Hit the TMDb API with whatever the user typed, then fill the results list.
        # Disable the button briefly so people don't spam-click it while searching.
        query = self.search_var.get().strip()
        if not query:
            messagebox.showwarning("Search Required", "Please enter a movie title to search for.")
            return

        search_button = None
        for widget in self.winfo_children():
            if hasattr(widget, 'winfo_children'):
                for child in widget.winfo_children():
                    if hasattr(child, 'winfo_children'):
                        for grandchild in child.winfo_children():
                            if isinstance(grandchild, tk.Button):
                                search_button = grandchild
                                break

        if search_button:
            search_button.config(state="disabled", text="Searching...")
            self.update()

        try:
            results_data = self.client.search_movies(query)
        except Exception as e:
            messagebox.showerror("Search Error", f"Failed to search movies:\n{str(e)}")
            if search_button:
                search_button.config(state="normal", text="Search")
            return

        if search_button:
            search_button.config(state="normal", text="Search")

        if not results_data:
            messagebox.showinfo("No Results", f"No movies found for '{query}'.\n\nTry different keywords or check spelling.")
            self.current_movies = []
            self.results_listbox.delete(0, tk.END)
            self.clear_details()
            return

        self.current_movies = [Movie(d) for d in results_data]

        self.results_listbox.delete(0, tk.END)
        for movie in self.current_movies:
            display_text = f"{movie.display_title()}"
            if movie.rating:
                display_text += f" ⭐ {movie.rating}"
            self.results_listbox.insert(tk.END, display_text)

        self.clear_details()

    def on_result_selected(self, event):
        # When you click a movie in the list, load up its details on the right side.
        if not self.results_listbox.curselection():
            self.clear_details()
            return
        index = self.results_listbox.curselection()[0]
        movie = self.current_movies[index]
        self.show_movie_details(movie)
    
    def on_double_click_deselect(self, event):
        # Double-click to deselect and clear the detail pane. Quick way to reset.
        self.results_listbox.selection_clear(0, tk.END)
        self.clear_details()
    
    def on_right_click_deselect(self, event):
        # Right-click also clears the selection, just in case that's what you're used to.
        self.results_listbox.selection_clear(0, tk.END)
        self.clear_details()

    def show_movie_details(self, movie: Movie):
        # Load up all the info for a movie - title, rating, poster, description,
        # and some recommendations. Scroll back to the top so you're not confused.
        if hasattr(self, "detail_canvas"):
            self.detail_canvas.yview_moveto(0)
        self.title_label.config(text=movie.display_title())

        rating_stars = "⭐" * min(int(movie.rating // 2), 5) if movie.rating else ""
        rating_text = f"{movie.rating}/10" if movie.rating else "Not rated"
        
        info_lines = [
            f"🎭 Rating: {rating_text} {rating_stars}",
            f"📅 Release Date: {movie.release_date or 'Unknown'}",
            f"🆔 TMDb ID: {movie.id}",
        ]
        self.info_label.config(text="\n".join(info_lines))

        overview = movie.overview or "No overview available for this movie."
        self.overview_message.config(text=overview)

        self.display_poster(movie)
        self.update_double_features(movie)

    def clear_details(self):
        # Reset everything back to the placeholder text when nothing's selected.
        # Better than leaving old movie info sitting there confusing people.
        self.results_title.config(text="Search Results")
        self.title_label.config(text="Select a movie to view details")
        self.info_label.config(text="Movie information will appear here")
        self.overview_message.config(text="Movie overview will be displayed here when you select a movie from the search results.")
        self.poster_label.config(image="", text="Poster preview will appear here", width=40, height=15)
        self.poster_image = None
        self.show_double_feature_message("Double feature suggestions will appear here after you choose a movie.")

    def show_genre_selection_dialog(self):
        # Pop up a window asking what genre you want. Pick one, hit generate,
        # and we'll show you some top-rated movies from that category.
        dialog = tk.Toplevel(self)
        dialog.title("🎭 Select Genre")
        dialog.geometry("400x500")
        dialog.configure(bg="#f0f2f5")
        dialog.transient(self)
        dialog.grab_set()
        
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")
        
        header = tk.Frame(dialog, bg="#667eea", height=60)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        header_content = tk.Frame(header, bg="#667eea")
        header_content.pack(expand=True, fill=tk.BOTH, padx=20, pady=15)
        
        title = tk.Label(header_content, text="What genre are you feeling?", 
                        font=("Segoe UI", 16, "bold"),
                        fg="#ffffff", bg="#667eea")
        title.pack(anchor="w")
        
        content = tk.Frame(dialog, bg="#f0f2f5")
        content.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        try:
            genres = self.client.get_genre_list()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load genres:\n{str(e)}")
            dialog.destroy()
            return

        genre_lookup = {g["name"]: g for g in genres}
        popular_genres = [genre_lookup[name] for name in POPULAR_GENRES if name in genre_lookup]
        if not popular_genres:
            messagebox.showerror("Error", "No popular genres available right now.")
            dialog.destroy()
            return
        
        self.selected_genre = tk.IntVar()
        
        canvas = tk.Canvas(content, bg="#f0f2f5", highlightthickness=0)
        scrollbar = tk.Scrollbar(content, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#f0f2f5")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        frame_id = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        def on_canvas_configure(event):
            canvas.itemconfig(frame_id, width=event.width)
        
        canvas.bind("<Configure>", on_canvas_configure)
        
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        
        def _bind_mousewheel(event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        def _unbind_mousewheel(event):
            canvas.unbind_all("<MouseWheel>")
        
        canvas.bind("<Enter>", _bind_mousewheel)
        canvas.bind("<Leave>", _unbind_mousewheel)
        scrollable_frame.bind("<Enter>", _bind_mousewheel)
        scrollable_frame.bind("<Leave>", _unbind_mousewheel)
        
        for genre in popular_genres:
            genre_frame = tk.Frame(scrollable_frame, bg="#ffffff", relief="solid", bd=1)
            genre_frame.pack(fill=tk.X, pady=5, padx=5)
            
            radio = tk.Radiobutton(genre_frame, 
                                  text=f"🎬 {genre['name']}",
                                  variable=self.selected_genre,
                                  value=genre['id'],
                                  font=("Segoe UI", 11),
                                  bg="#ffffff", fg="#2d3748",
                                  selectcolor="#667eea",
                                  activebackground="#f0f8ff",
                                  relief="flat",
                                  command=lambda f=genre_frame: self.on_genre_selected(f))
            radio.pack(anchor="w", padx=15, pady=10)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        def close_dialog():
            canvas.unbind_all("<MouseWheel>")
            dialog.destroy()
        
        dialog.protocol("WM_DELETE_WINDOW", close_dialog)
        
        button_frame = tk.Frame(dialog, bg="#f0f2f5")
        button_frame.pack(fill=tk.X, padx=20, pady=(0, 20))
        
        def on_generate():
            if not self.selected_genre.get():
                messagebox.showwarning("Selection Required", "Please select a genre first.")
                return
            close_dialog()
            self.generate_random_movies(self.selected_genre.get())
        
        generate_btn = tk.Button(button_frame,
                               text="Generate Top 3 Movies",
                               font=("Segoe UI", 12, "bold"),
                               bg="#48bb78", fg="#ffffff",
                               relief="flat", bd=0,
                               padx=30, pady=12,
                               cursor="hand2",
                               command=on_generate)
        generate_btn.pack(side=tk.RIGHT)
        
        cancel_btn = tk.Button(button_frame,
                     text="Cancel",
                     font=("Segoe UI", 12),
                     bg="#e2e8f0", fg="#2d3748",
                     relief="flat", bd=0,
                     padx=30, pady=12,
                     cursor="hand2",
                     command=close_dialog)
        cancel_btn.pack(side=tk.RIGHT, padx=(0, 10))

    def on_genre_selected(self, selected_frame):
        # Highlight whichever genre is currently selected so it's obvious what you picked.
        parent = selected_frame.master
        for widget in parent.winfo_children():
            widget.config(bg="#ffffff")
            for child in widget.winfo_children():
                child.config(bg="#ffffff")
        selected_frame.config(bg="#e6f3ff")
        for child in selected_frame.winfo_children():
            child.config(bg="#e6f3ff")

    def show_double_feature_message(self, message: str):
        # Show a message in the recommendations area when there's nothing to display.
        # Either a placeholder or an error, depending on what happened.
        for child in self.double_feature_container.winfo_children():
            child.destroy()
        info = tk.Label(self.double_feature_container,
                        text=message,
                        font=("Segoe UI", 10),
                        fg="#7f8c8d",
                        bg="#ffffff",
                        justify="left",
                        wraplength=420)
        info.pack(fill=tk.X, padx=5, pady=5)

    def update_double_features(self, movie: Movie):
        # Get recommendations for this movie and build some themed cards.
        # We theme them based on rating (Perfect Pairing), year (Throwback), and
        # popularity (Wildcard) to give people different vibes to choose from.
        data_list = self.recommendation_cache.get(movie.id)
        if data_list is None:
            try:
                data_list = self.client.get_movie_recommendations(movie.id)
            except Exception as e:
                self.show_double_feature_message(f"Could not load pairings: {e}")
                return
            self.recommendation_cache[movie.id] = data_list

        if not data_list:
            self.show_double_feature_message("No curated pairings available for this movie yet.")
            return

        movie_pairs = [(Movie(data), data) for data in data_list]
        used_ids: set[int] = set()

        suggestions = []

        # Little helper functions to pick movies based on different criteria
        # without writing the same filtering logic over and over.
        def pick_highest(metric):
            candidates = [pair for pair in movie_pairs if pair[0].id not in used_ids]
            if not candidates:
                return None
            return max(candidates, key=lambda pair: metric(pair[0]))

        def pick_lowest(metric):
            candidates = [pair for pair in movie_pairs if pair[0].id not in used_ids]
            if not candidates:
                return None
            return min(candidates, key=lambda pair: metric(pair[0]))

        def rating_metric(mov: Movie):
            return mov.rating or 0

        def popularity_metric(mov: Movie):
            return mov.popularity or 0

        def era_metric(mov: Movie):
            year = mov.year()
            try:
                return int(year) if year != "N/A" else 3000
            except ValueError:
                return 3000

        perfect = pick_highest(rating_metric)
        if perfect:
            used_ids.add(perfect[0].id)
            suggestions.append({
                "theme": "Perfect Pairing",
                "movie": perfect[0],
                "data": perfect[1],
                "tagline": f"Keep the {self._genre_label(movie)} vibes rolling with another fan favorite."
            })

        throwback = pick_lowest(era_metric)
        if throwback:
            used_ids.add(throwback[0].id)
            suggestions.append({
                "theme": "Throwback Twist",
                "movie": throwback[0],
                "data": throwback[1],
                "tagline": f"Jump back to {throwback[0].year()} for a contrasting classic."})

        wildcard = pick_highest(popularity_metric)
        if wildcard and wildcard[0].id not in used_ids:
            used_ids.add(wildcard[0].id)
            suggestions.append({
                "theme": "Wildcard Energy",
                "movie": wildcard[0],
                "data": wildcard[1],
                "tagline": "Switch gears with the buzziest pick on everyone's list."})

        if not suggestions:
            self.show_double_feature_message("No curated pairings available for this movie yet.")
            return

        for child in self.double_feature_container.winfo_children():
            child.destroy()

        for suggestion in suggestions:
            card = tk.Frame(self.double_feature_container,
                            bg="#f7fafc",
                            relief="solid",
                            bd=1)
            card.pack(fill=tk.X, pady=5)

            header = tk.Label(card,
                              text=suggestion["theme"],
                              font=("Segoe UI", 10, "bold"),
                              fg="#2c5282",
                              bg="#f7fafc")
            header.pack(anchor="w", padx=12, pady=(8, 0))

            title = tk.Label(card,
                             text=suggestion["movie"].display_title(),
                             font=("Segoe UI", 12, "bold"),
                             fg="#1a202c",
                             bg="#f7fafc")
            title.pack(anchor="w", padx=12, pady=(2, 0))

            tagline = tk.Label(card,
                               text=suggestion["tagline"],
                               font=("Segoe UI", 10),
                               fg="#4a5568",
                               bg="#f7fafc",
                               wraplength=420,
                               justify="left")
            tagline.pack(anchor="w", padx=12, pady=(2, 8))

            action_btn = tk.Button(card,
                                   text="Load pairing",
                                   font=("Segoe UI", 9, "bold"),
                                   bg="#667eea",
                                   fg="#ffffff",
                                   relief="flat",
                                   cursor="hand2",
                                   command=lambda data=suggestion["data"]: self.show_double_feature_movie(data))
            action_btn.pack(anchor="e", padx=12, pady=(0, 10))

    def show_double_feature_movie(self, movie_data: dict):
        # When someone clicks "Load pairing" on a recommendation card, jump straight
        # to that movie's details without making them search for it.
        movie = Movie(movie_data)
        self.results_title.config(text="🎬 Double Feature Spotlight")
        self.show_movie_details(movie)

    def on_random_movies(self):
        # Random button clicked - show the genre picker so we know what kind
        # of movies to recommend.
        self.show_genre_selection_dialog()
    
    def generate_random_movies(self, genre_id):
        # Grab the top 3 movies for whatever genre they picked and show them.
        # Auto-select the first one so they immediately see details instead of
        # staring at an empty panel.
        try:
            movies_data = self.client.discover_movies_by_genre(genre_id)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to get random movies:\n{str(e)}")
            return
        
        if not movies_data:
            messagebox.showinfo("No Results", "No movies found for the selected genre.")
            return
        
        self.current_movies = [Movie(d) for d in movies_data]
        
        self.results_title.config(text="🎲 Top 3 Random Picks")
        self.results_listbox.delete(0, tk.END)
        for i, movie in enumerate(self.current_movies, 1):
            display_text = f"#{i} {movie.display_title()}"
            if movie.rating:
                display_text += f" ⭐ {movie.rating}"
            self.results_listbox.insert(tk.END, display_text)
        
        if self.current_movies:
            self.results_listbox.selection_set(0)
            self.show_movie_details(self.current_movies[0])

    def display_poster(self, movie: Movie):
        # Download the poster if we don't have it cached already, resize it to fit,
        # and show it. If there's no poster or the download fails, just show placeholder text.
        if not movie.poster_path:
            self.poster_label.config(image="", text="No poster available")
            self.poster_image = None
            return

        cache_key = movie.poster_path
        if cache_key in self.poster_cache:
            # Already got this poster - just reuse it. Keeps things fast and prevents
            # the weird flicker you'd get from re-downloading every time.
            self.poster_image = self.poster_cache[cache_key]
            self.poster_label.config(image=self.poster_image, text="", width=0, height=0)
            return

        image_url = f"https://image.tmdb.org/t/p/w500{movie.poster_path}"
        try:
            response = requests.get(image_url, timeout=10)
            response.raise_for_status()
            image_data = response.content
            poster = Image.open(io.BytesIO(image_data))
            poster.thumbnail((360, 540), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(poster)
            self.poster_cache[cache_key] = photo
            self.poster_image = photo
            self.poster_label.config(image=photo, text="", width=0, height=0)
        except Exception:
            self.poster_label.config(image="", text="Poster unavailable", width=40, height=15)
            self.poster_image = None


if __name__ == "__main__":
    app = MovieApp()
    app.mainloop()

