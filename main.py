from kivymd.app import MDApp
from kivymd.uix.screen import Screen
from kivymd.uix.button import MDFillRoundFlatButton, MDFlatButton
from kivymd.uix.label import MDLabel
from kivymd.uix.list import MDList, OneLineListItem, OneLineAvatarIconListItem
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.dialog import MDDialog
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.textfield import MDTextField
from kivy.storage.jsonstore import JsonStore
from kivy.uix.widget import Widget
import random
from kivy.core.window import Window
from kivy.graphics.texture import Texture
from kivy.graphics import Rectangle
from kivy.core.text import LabelBase
import os

# ___ Helper Classes ___
class Content(MDBoxLayout):
    """Defines the input box inside the popup"""
    pass

def _create_gradient_texture(height):
    if height <= 0:
        return None
    bottom = (230, 230, 230, 255)   # light grey 
    top = (60, 60, 60, 255)   # dark grey 
    tex = Texture.create(size=(1, int(height)), colorfmt='rgba')
    buf = bytearray()
    h = int(height)
    for y in range(h):
        t = y / (h - 1) if h > 1 else 0
        r = int(bottom[0] + (top[0] - bottom[0]) * t)
        g = int(bottom[1] + (top[1] - bottom[1]) * t)
        b = int(bottom[2] + (top[2] - bottom[2]) * t)
        a = int(bottom[3] + (top[3] - bottom[3]) * t)
        buf.extend((r, g, b, a))
    tex.blit_buffer(bytes(buf), colorfmt='rgba', bufferfmt='ubyte')
    return tex

_gradient_rect = None
_gradient_tex = None

def _update_gradient(*args):
    global _gradient_rect, _gradient_tex
    w, h = Window.size
    tex = _create_gradient_texture(h)
    if not tex:
        return
    _gradient_tex = tex
    Window.canvas.before.clear()
    with Window.canvas.before:
        _gradient_rect = Rectangle(texture=tex, pos=(0, 0), size=(w, h))

# initialize and keep in sync with window size
_update_gradient()
Window.bind(size=_update_gradient)
class NumberGenApp(MDApp):
    dialog = None

    def build(self):
        self.theme_cls.primary_palette = "Indigo"
        # stores structure: {'games': [{'id': 1, 'numbers': [5, 12], 'winner': 'Mister'}, ...]}
        self.store = JsonStore('data/lotto_history.json')
        
        # initializes storage if empty
        if not self.store.exists('games'):
            self.store.put('games', list=[])
            self.current_game_numbers = []
        else:
            # a new game session starts every time app opens, 
            # or loads the last one if it had no winner.
            self.current_game_numbers = []

        screen = Screen()

        # 1: number display
        self.label = MDLabel(
            text="Loto",
            halign="center",
            pos_hint={"center_x": 0.5, "center_y": 0.85},
            font_style="H1",
            theme_text_color="Primary"
        )

        # 2: draw button
        btn_draw = MDFillRoundFlatButton(
            text="DRAW NUMBER",
            font_size=30,
            pos_hint={"center_x": 0.35, "center_y": 0.7},
            on_release=self.draw_number
        )

        # 3: loto (Win) button
        btn_lotto = MDFillRoundFlatButton(
            text="LOTO!",
            font_size=30,
            md_bg_color=(0.25, 0.6, 0.25, 1),
            pos_hint={"center_x": 0.65, "center_y": 0.7},
            on_release=self.show_win_dialog
        )

        # 4: history label
        hist_label = MDLabel(
            text="Current Game History:",
            pos_hint={"center_x": 0.55, "center_y": 0.6},
            font_style="Subtitle1"
        )

        # 5: scrollable list
        scroll = MDScrollView(pos_hint={"center_x": 0.5, "center_y": 0.3}, size_hint=(0.9, 0.5))
        self.history_list = MDList()
        scroll.add_widget(self.history_list)

        # adding all to screen
        screen.add_widget(self.label)
        screen.add_widget(btn_draw)
        screen.add_widget(btn_lotto)
        screen.add_widget(hist_label)
        screen.add_widget(scroll)

        # showoing current game numbers.
        self.update_list_ui()

        return screen

    def draw_number(self, instance):
        # random 1-99 no repeats allowed.
        if len(self.current_game_numbers) >= 99:
            self.label.text = "Full!"
            return

        while True:
            number = random.randint(1, 99)
            if number not in self.current_game_numbers: # no repeats
                break
        
        self.current_game_numbers.insert(0, number)
        self.label.text = str(number)
        self.update_list_ui()

    def update_list_ui(self):
        self.history_list.clear_widgets()
        # showing current numbers
        for num in self.current_game_numbers:
            self.history_list.add_widget(OneLineListItem(text=f"drawn: {num}"))
        
        # addig a simple divider in the page
        self.history_list.add_widget(OneLineListItem(text="____ PREVIOUS GAMES ____"))
        
        # showing old games from storage
        if self.store.exists('games'):
            games = self.store.get('games')['list']
            for g in reversed(games): # showing newest first
                w = g.get('winner', 'No Winner')
                nums = str(g.get('numbers', []))
                self.history_list.add_widget(OneLineListItem(text=f"Winner: {w} | {nums}"))

    def show_win_dialog(self, instance):
        if not self.dialog:
            self.dialog = MDDialog(
                title="We have a winner!",
                type="custom",
                content_cls=MDTextField(hint_text="Enter Name", id="winner_name"),
                buttons=[
                    MDFlatButton(text="CANCEL", on_release=self.close_dialog),
                    MDFlatButton(text="SAVE", on_release=self.save_game),
                ],
            )
        self.dialog.open()

    def close_dialog(self, instance):
        self.dialog.dismiss()

    def save_game(self, instance):
        # 1: getting name from textfield
        winner_name = self.dialog.content_cls.text
        
        if not winner_name:
            winner_name = "Anonymous"

        # 2: saving to JSON
        previous_games = self.store.get('games')['list']
        new_record = {
            'winner': winner_name,
            'numbers': self.current_game_numbers
        }
        previous_games.append(new_record)
        self.store.put('games', list=previous_games)

        # 3: resetting game
        self.current_game_numbers = []
        self.label.text = "Ready"
        self.dialog.content_cls.text = "" # clearing input
        self.dialog.dismiss()
        self.update_list_ui()

NumberGenApp().run()