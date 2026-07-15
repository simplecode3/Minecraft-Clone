from OpenGL.GL import *
from core.settings import *
from core.blocks import *
import pygame
import core.globals

class GUI:
    def __init__(self, display):
        self.display = display
        self.blocks = core.globals.blocks
        self.gui_texture = self.load_texture(GUI_SRC)
        self.terrain_texture = self.load_texture(TEXTURE_SRC)
        self.font = pygame.font.Font("assets/font.ttf", 18)
        self.bind(self.gui_texture)
        
    def load_texture(self, filename):
        surface = pygame.image.load(filename)
        image = pygame.image.tostring(surface, "RGBA", True)
        width, height = surface.get_size()

        texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, texture)

        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            GL_RGBA,
            width,
            height,
            0,
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            image
        )

        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)

        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)

        return texture

    def bind(self, texture): glBindTexture(GL_TEXTURE_2D, texture)
    def get_uv(self, x, y, w, h, for_block = False):
        if not for_block:
            u0 = x / GUI_ATLAS_W
            v0 = y / GUI_ATLAS_H

            u1 = (x + w) / GUI_ATLAS_W
            v1 = (y + h) / GUI_ATLAS_H
        else:
            u0 = x / ATLAS_SIZE
            v0 = y / ATLAS_SIZE

            u1 = (x + w) / ATLAS_SIZE
            v1 = (y + h) / ATLAS_SIZE

        return (
            u0,
            1 - v1,
            u1,
            1 - v0
        )
    def draw_crosshair(self):
        width, height = self.display

        # Scale based on the smaller screen dimension
        scale = min(width, height) / 720.0

        cross_size = max(6, int(CROSSHAIR_SIZE * scale))
        line_width = max(1, int(CROSSHAIR_WIDTH * scale))

        cx = width // 2
        cy = height // 2

        glDisable(GL_TEXTURE_2D)
        glDisable(GL_DEPTH_TEST)

        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, width, height, 0, -1, 1)

        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        glColor3f(1.0, 1.0, 1.0)
        glLineWidth(line_width)

        glBegin(GL_LINES)
        # Horizontal
        glVertex2f(cx - cross_size, cy)
        glVertex2f(cx + cross_size, cy)

        # Vertical
        glVertex2f(cx, cy - cross_size)
        glVertex2f(cx, cy + cross_size)
        glEnd()

        glPopMatrix()

        glMatrixMode(GL_PROJECTION)
        glPopMatrix()

        glMatrixMode(GL_MODELVIEW)

        glEnable(GL_DEPTH_TEST)
        glEnable(GL_TEXTURE_2D)
    def draw(self, x, y, w, h, u0, v0, u1, v1, is_block = False):
        glDisable(GL_DEPTH_TEST)

        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, self.display[0], self.display[1], 0, -1, 1)

        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        if not is_block: self.bind(self.gui_texture)
        else: self.bind(self.terrain_texture)
        glDisable(GL_CULL_FACE)

        glBegin(GL_QUADS)

        glTexCoord2f(u0, v1)
        glVertex2f(x, y)

        glTexCoord2f(u1, v1)
        glVertex2f(x + w, y)

        glTexCoord2f(u1, v0)
        glVertex2f(x + w, y + h)

        glTexCoord2f(u0, v0)
        glVertex2f(x, y + h)

        glEnd()

        glPopMatrix()

        glMatrixMode(GL_PROJECTION)
        glPopMatrix()

        glMatrixMode(GL_MODELVIEW)

        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE)
    def draw_outline(self, x,y,z):
        e = 0.002  # Slightly larger than the block

        vertices = [
            (x-e,   y-e,   z-e),
            (x+1+e, y-e,   z-e),
            (x+1+e, y+1+e, z-e),
            (x-e,   y+1+e, z-e),

            (x-e,   y-e,   z+1+e),
            (x+1+e, y-e,   z+1+e),
            (x+1+e, y+1+e, z+1+e),
            (x-e,   y+1+e, z+1+e),
        ]

        edges = (
            (0,1), (1,2), (2,3), (3,0),
            (4,5), (5,6), (6,7), (7,4),
            (0,4), (1,5), (2,6), (3,7)
        )

        glDisable(GL_TEXTURE_2D)
        glDisable(GL_CULL_FACE)

        glLineWidth(2.0)
        glColor3f(0.0, 0.0, 0.0)

        glBegin(GL_LINES)
        for a, b in edges:
            glVertex3fv(vertices[a])
            glVertex3fv(vertices[b])
        glEnd()

        glLineWidth(1.0)
        
        glEnable(GL_CULL_FACE)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)
    def draw_hotbar(self):
        HOTBAR_UV = (0, 0, 181.5, 5.5)
        HOTBAR_SIZE = (182, 22)
        width, height = self.display
        HOTBAR_SCALE = min(width / 1280, height / 720) * GUI_SCALE

        atlas_x, atlas_y, atlas_w, atlas_h = HOTBAR_UV
        draw_w = HOTBAR_SIZE[0] * HOTBAR_SCALE
        draw_h = HOTBAR_SIZE[1] * HOTBAR_SCALE
        # Center horizontally, 10 px from bottom
        x = (self.display[0] - draw_w) // 2
        y = self.display[1] - draw_h - 10

        u0, v0, u1, v1 = self.get_uv(
            atlas_x,
            atlas_y,
            atlas_w,
            atlas_h
        )

        self.draw(x, y, draw_w, draw_h, u0, v0, u1, v1)
    def draw_selected_slot(self, slot):
        width, height = self.display
        scale = min(width / 1280, height / 720) * GUI_SCALE

        # UV in atlas
        atlas_x = 0
        atlas_y = 5.5
        atlas_w = 22
        atlas_h = 6

        u0, v0, u1, v1 = self.get_uv(
            atlas_x,
            atlas_y,
            atlas_w,
            atlas_h
        )

        draw_w = 22 * scale
        draw_h = 22 * scale

        # Hotbar position (same as draw_hotbar)
        hotbar_x = (self.display[0] - (183 * scale)) // 2
        hotbar_y = self.display[1] - (22 * scale) - 10

        # Width of each slot on the hotbar
        slot_spacing = 20 * scale

        x = hotbar_x + slot * slot_spacing
        y = hotbar_y
    
        self.draw(x, y, draw_w, draw_h, u0, v0, u1, v1)

    def get_uv_block(self, tile_x, tile_y):
        atlas_w = ATLAS_SIZE
        atlas_h = ATLAS_SIZE
        px = tile_x * TILE_SIZE
        py = tile_y * TILE_SIZE
        u0 = px / atlas_w
        u1 = (px + TILE_SIZE) / atlas_w
        v0 = 1.0 - (py / atlas_h)
        v1 = 1.0 - ((py + TILE_SIZE) / atlas_h)
        return u0, v0, u1, v1
    
    def draw_block_icon(self, slot, block_id):
        width, height = self.display
        scale = min(width / 1280, height / 720) * GUI_SCALE

        try:
            block = self.blocks.blocks[block_id]
            tx, ty = block.texture_north
        except: 
            tx, ty = (1, 0)

        u0, v1, u1, v0 = self.get_uv_block(tx, ty)

        draw_w = 12 * scale
        draw_h = 12 * scale

        # Hotbar position (same as draw_hotbar)
        hotbar_x = (self.display[0] - (172 * scale)) // 2
        hotbar_y = self.display[1] - (17 * scale) - 10

        # Width of each slot on the hotbar
        slot_spacing = 20 * scale

        x = hotbar_x + slot * slot_spacing
        y = hotbar_y

        self.draw(x, y, draw_w, draw_h, u0, v0, u1, v1, True)
    
    def draw_text_box(
            self,
            text,
            x,
            y,
            padding=4,
            line_spacing=2,
            bg_color=(0, 0, 0, 100),
            text_color=(255, 255, 255, 255),
    ):
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        # Accept string or list
        if isinstance(text, str):
            lines = [text]
        else:
            lines = text

        # Render all lines
        surfaces = [
            self.font.render(line, True, text_color)
            for line in lines
        ]

        width = max(s.get_width() for s in surfaces)
        height = sum(s.get_height() for s in surfaces)
        height += line_spacing * (len(surfaces) - 1)

        # Background
        box = pygame.Surface(
            (width + padding * 2, height + padding * 2),
            pygame.SRCALPHA
        )
        box.fill(bg_color)

        # Draw text
        py = padding
        for surf in surfaces:
            box.blit(surf, (padding, py))
            py += surf.get_height() + line_spacing

        # Upload to OpenGL
        data = pygame.image.tostring(box, "RGBA", True)

        glDisable(GL_TEXTURE_2D)
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_CULL_FACE)

        glColor4f(1.0, 1.0, 1.0, 1.0)

        glRasterPos2i(0, 0)
        glWindowPos2i(x, y)

        glDrawPixels(
            box.get_width(),
            box.get_height(),
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            data,
        )

        glEnable(GL_TEXTURE_2D)
        glEnable(GL_DEPTH_TEST)
        glDisable(GL_BLEND)
        glEnable(GL_CULL_FACE)
    def update(self, w, h, look_pos):
        if OUTLINED_BLOCK:
            if look_pos[0] != None:
                self.draw_outline(look_pos[0][0], look_pos[0][1], look_pos[0][2])
        if not CLEAR_SCREEN:
            if core.globals.PLAYER_FACE != None:
                self.draw_text_box(
                    [
                        f"{int(core.globals.PLAYER_POS[0])}, {int(core.globals.PLAYER_POS[1])}, {int(core.globals.PLAYER_POS[2])}",
                        f"Facing: {core.globals.PLAYER_FACE}", 
                        f"FPS: {core.globals.fps}"
                    ], 10, 10
                )
            else:
                self.draw_text_box(
                    [
                        f"{int(core.globals.PLAYER_POS[0])}, {int(core.globals.PLAYER_POS[1])}, {int(core.globals.PLAYER_POS[2])}",
                        f"FPS: {core.globals.fps}"
                    ], 10, 10
                )
            self.draw_crosshair()
            self.draw_hotbar()
            self.draw_selected_slot(core.globals.active_slot)

            self.inv = self.blocks.inv
            for num in self.inv: 
                self.draw_block_icon(int(num), self.inv[num])
        
        self.display = core.globals.display