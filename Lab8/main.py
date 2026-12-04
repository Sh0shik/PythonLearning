# Разработайте тестовую GUI-программу на тему: Зарубежная эстрада.

from tkinter import *

class Song:
    def __init__(self, name, author, year, duration, genre):
        self.name = name
        self.author = author
        self.year = year
        self.duration = duration
        self.genre = genre

class Application(Frame):
    def __init__(self, master = None):
        super().__init__(master)

    def create_widgets(self):

    def dowload_song(self):
        pass
     
root = Tk()
root.title("Маслакков Савелий Варинат 15 - Зарубежная эстрада")    
root.geometry("600x400")
root.mainloop()
