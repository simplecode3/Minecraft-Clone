import pygame
import threading
import core.globals
from queue import Queue
from OpenGL.GL import *
from OpenGL.GLU import *
from core.settings import *


class Render:
    level = None
    chunk_meshes = Queue()

    def __init__(self, atlas_file, level, display):
        global TILE_SIZE, ATLAS_SIZE
        self.TILE_SIZE = TILE_SIZE
        self.ATLAS_SIZE = ATLAS_SIZE
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45, display[0] / display[1], 0.1, 100.0)

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        glClearColor(
            135 / 255,
            206 / 255,
            235 / 255,
            1
        )

        # # FOG SETUP
        if FOG:
            glEnable(GL_FOG)
            glFogi(GL_FOG_MODE, GL_LINEAR)
            glFogfv(GL_FOG_COLOR, (135 / 255, 206 / 255, 235 / 255, 1))  # Sky color

            view = RENDER_DISTANCE * CHUNK_SIZE
            glFogf(GL_FOG_START, view - CHUNK_SIZE)
            glFogf(GL_FOG_END, view)
            glHint(GL_FOG_HINT, GL_NICEST)

        self.texture = self.load_texture(atlas_file)
        core.globals.texture = self.texture
        self.level = level
        self.vbo = glGenBuffers(1)
        self.bind()

        self.build_queue = Queue()
        for _ in range(10):
            threading.Thread(
                target=self.worker_loop,
                daemon=True
            ).start()
        pass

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

    def bind(self):
        glBindTexture(GL_TEXTURE_2D, self.texture)

    def get_uv(self, tile_x, tile_y):
        atlas_w = self.ATLAS_SIZE
        atlas_h = self.ATLAS_SIZE

        px = tile_x * self.TILE_SIZE
        py = tile_y * self.TILE_SIZE

        u0 = px / atlas_w
        u1 = (px + self.TILE_SIZE) / atlas_w

        v0 = 1.0 - (py / atlas_h)
        v1 = 1.0 - ((py + self.TILE_SIZE) / atlas_h)

        return u0, u1, v0, v1

    def block(self, x, y, z, tile): 
        self.level.set_block(x, y, z, tile)
    
    def worker(self, chunk):
        vertices = chunk.build_mesh()
        self.chunk_meshes.put((chunk, vertices))
        chunk.building = False

    def worker_loop(self):
        while True:
                chunk = self.build_queue.get()
                vertices = chunk.build_mesh()
                self.chunk_meshes.put((chunk, vertices))
                chunk.building = False

    def update(self, player_position):
        self.bind()
        render_distance = RENDER_DISTANCE
        level = self.level
        get_chunk = level.get_chunk
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        player_chunk = self.level.world_to_chunk(player_position[0], player_position[1], player_position[2])
        visible_chunks = []
        for dx in range(-RENDER_DISTANCE, RENDER_DISTANCE + 1):
            for dz in range(-RENDER_DISTANCE, RENDER_DISTANCE + 1):
                for dy in range(-RENDER_DISTANCE, RENDER_DISTANCE + 1):

                    cx = player_chunk[0] + dx
                    cy = player_chunk[1] + dy
                    cz = player_chunk[2] + dz

                    chunk = self.level.get_chunk(cx, cy, cz)
                    if chunk is None:
                        continue
                    visible_chunks.append(chunk)


                    if chunk.dirty and not chunk.building:
                        chunk.dirty = False
                        chunk.building = True
                        self.build_queue.put(chunk)

        chunks_loaded = 0
        while not self.chunk_meshes.empty() and chunks_loaded < CHUNKS_PER_FRAME:
            chunk, vertices = self.chunk_meshes.get()
            chunk.upload_mesh(vertices)
            chunks_loaded += 1
                
        # Opaque pass
        glDisable(GL_BLEND)
        glDepthMask(GL_TRUE)

        for chunk in visible_chunks:
            if chunk is not None:
                chunk.render()

        # Transparent pass
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)

        for chunk in visible_chunks:
            if chunk is not None:
                chunk.render_transparent()

        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)