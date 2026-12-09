from .font import draw_text_centered
from .screen import Screen, Event, Color
from .widgets import  ButtonList, Button
import os
import json
from ..Highscore_system.get_highscore import HighScore

YELLOW: Color = (255, 255, 0)
GREY: Color = (150, 150, 150)

class Hightscores:
    def __init__(self, screen):
        self.screen = screen
        self.scores = {"no scores founded": 0}
        if os.path.exists("scores.json"):
            with open("scores.json", "r") as file:
                self.scores = json.load(file)
        self.center = screen.width // 2
        self.buttons = ButtonList([
            Button("MENU", "BACK", screen.width // 2, 630),
            Button("PLAY", "PLAY", screen.width // 2, 700)
        ])
    def clicked(self, events, state="NONE"):
        "what is the action" 
        return self.buttons.clicked(events, state)
    def draw(self):
        self.screen.clear()
        scale = 40
        base = 180
        draw_text_centered(
            self.screen,
              "HIGHSCORES OF THE GAME",
              self.center,
              100,
              YELLOW,
              6
              )
        i = 1
        for name, score in self.scores.items():
            draw_text_centered(
                self.screen,
                f"{i} {name.upper()} : {score}",
                self.center,
                base,
                (255, 255, 255),
                3
                )
            base += scale
            i += 1
                
            
        self.buttons.draw(self.screen)


