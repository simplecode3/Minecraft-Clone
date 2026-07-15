import pygame
import time
import os
import datetime
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *

from core.player import *
from core.render import *
from core.level import *
from core.settings import *
from core.particle import *
from core.gui import *

import core.globals


class App:

    def __init__(self):
        self.running = True

        self.tick_time = 1.0 / TPS
        self.previous = time.perf_counter()
        self.accumulator = 0.0

        self.init()

    # ---------------------------------------------------------
    # Initialization
    # ---------------------------------------------------------

    def init(self):
        pygame.init()
        pygame.mixer.init()

        pygame.mixer.music.load(BACKGROUND_MUSIC)
        pygame.mixer.music.play(-1)
        pygame.mixer.music.set_volume(VOLUMN)

        self.display = (900, 600)

        pygame.display.set_mode(
            self.display,
            DOUBLEBUF | OPENGL | pygame.RESIZABLE,
            vsync=VSYNC
        )

        glEnable(GL_DEPTH_TEST)
        glEnable(GL_TEXTURE_2D)

        self.clock = pygame.time.Clock()

        self.blocks = Blocks()
        self.take_shot = False
        core.globals.blocks = self.blocks

        self.level = Level(self.blocks.blocks)
        self.render = Render(TEXTURE_SRC, self.level, self.display)
        self.gui = GUI(self.display)

        self.inv = self.blocks.inv

        core.globals.display = self.display

        pygame.event.set_grab(True)
        pygame.mouse.set_visible(False)

        self.load_world()

        self.player = Player(self.level)

    # ---------------------------------------------------------
    # World
    # ---------------------------------------------------------

    def load_world(self):

        if self.level.loadWorld():
            return

        tile = 2
        bottom_tile = 1

        level_size = 64
        level_height = 32

        half = level_size // 2

        for x in range(-half, half):
            for z in range(-half, half):
                self.level.set_block(
                    x,
                    level_height,
                    z,
                    tile,
                    True
                )

        for x in range(-half, half):
            for z in range(-half, half):
                for y in range(level_height):
                    self.level.set_block(
                        x,
                        y,
                        z,
                        bottom_tile,
                        True
                    )

    # ---------------------------------------------------------
    # Window
    # ---------------------------------------------------------

    def update_projection(self, width, height):

        glViewport(0, 0, width, height)

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(70, width / height, 0.1, 1000.0)

        glMatrixMode(GL_MODELVIEW)

        core.globals.display = (width, height)

    def toggle_fullscreen(self):

        global FULL_SCREEN, STARTUP_DISPLAY

        FULL_SCREEN = not FULL_SCREEN

        if FULL_SCREEN:

            pygame.display.set_mode(
                (0, 0),
                pygame.OPENGL |
                pygame.DOUBLEBUF |
                pygame.FULLSCREEN
            )

        else:

            pygame.display.set_mode(
                STARTUP_DISPLAY,
                pygame.OPENGL |
                pygame.DOUBLEBUF |
                pygame.RESIZABLE
            )

        width, height = pygame.display.get_window_size()

        self.update_projection(width, height)

    # ---------------------------------------------------------
    # Events
    # ---------------------------------------------------------

    def events(self):

        for event in pygame.event.get():

            if (
                event.type == QUIT or
                (
                    event.type == pygame.KEYDOWN and
                    event.key == pygame.K_ESCAPE
                )
            ):
                self.quit()

            elif (
                event.type == pygame.KEYDOWN and
                event.key == pygame.K_F11
            ):
                self.toggle_fullscreen()

            elif (
                event.type == pygame.WINDOWRESIZED and
                not FULL_SCREEN
            ):

                self.display = (event.x, event.y)

                self.update_projection(event.x, event.y)

            elif event.type == pygame.MOUSEBUTTONDOWN:

                slot = self.inv.get(
                    str(core.globals.active_slot),
                    -1
                )

                if event.button == 1:
                    self.player.mouse_event(0, slot)

                elif event.button == 3:
                    self.player.mouse_event(1, slot)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F2: self.take_shot = True
    # ---------------------------------------------------------
    # Tick
    # ---------------------------------------------------------

    def tick(self):

        current = time.perf_counter()

        delta = current - self.previous

        self.previous = current

        self.accumulator += delta

        while self.accumulator >= self.tick_time:

            self.level.random_tick()

            self.accumulator -= self.tick_time

    # ---------------------------------------------------------
    # Helper Functions
    # ---------------------------------------------------------

    def take_screenshot(self):
        width, height = pygame.display.get_window_size()

        # Read pixels from the OpenGL framebuffer
        pixels = glReadPixels(
            0, 0,
            width, height,
            GL_RGB,
            GL_UNSIGNED_BYTE
        )

        # Create pygame surface
        surface = pygame.image.fromstring(pixels, (width, height), "RGB")

        # OpenGL is upside-down
        surface = pygame.transform.flip(surface, False, True)

        # Create screenshots folder
        os.makedirs("screenshots", exist_ok=True)

        filename = datetime.datetime.now().strftime(
            "Y-%m-%d_%H-%M-%S.png"
        )
        if os.path.isdir(SCREENSHOT_DIR): filename = os.path.join(SCREENSHOT_DIR, filename)

        pygame.image.save(surface, filename)

        print("Saved:", filename)

    # ---------------------------------------------------------
    # Update
    # ---------------------------------------------------------

    def update(self, dt):

        self.player.update(dt)

        for particle in core.globals.particles[:]:

            particle.update(dt)

            if particle.life <= 0:
                core.globals.particles.remove(particle)

    # ---------------------------------------------------------
    # Render
    # ---------------------------------------------------------

    def render_frame(self):

        fps = int(self.clock.get_fps())
        core.globals.fps = fps

        pygame.display.set_caption(
            f"CAVE GAME: PYTHON EDITION (FPS: {fps})"
        )

        glLoadIdentity()

        self.player.apply()

        w, h = pygame.display.get_surface().get_size()

        self.render.update(self.player.position)

        for particle in core.globals.particles:
            particle.render()

        self.gui.update(
            w,
            h,
            self.player.look_at
        )

        if self.take_shot:
            self.take_screenshot()
            self.take_shot = False

        pygame.display.flip()

    # ---------------------------------------------------------
    # Quit
    # ---------------------------------------------------------

    def quit(self):

        if not self.level.saveWorld():
            print("Failed save world")

        self.running = False

    # ---------------------------------------------------------
    # Main Loop
    # ---------------------------------------------------------

    def run(self):

        while self.running:

            dt = self.clock.tick(FPS) / 1000.0

            self.events()

            self.tick()

            if dt < 1:

                self.update(dt)

                self.render_frame()

        pygame.quit()


if __name__ == "__main__":
    App().run()