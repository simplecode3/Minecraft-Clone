# Note: Some codes of this file edited by AI for optimiztion

import pygame
import threading
import time
import core.globals
from queue import Queue
from OpenGL.GL import *
from OpenGL.GLU import *
from core.settings import *
from core.frustum import Frustum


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

        self.frustum = Frustum()
        self.CHUNK_SIZE = CHUNK_SIZE

        # Cache of the chunk pointer list for the current player chunk so we
        # don't redo the (RENDER_DISTANCE*2+1)^3 dict-lookup loop every
        # single frame when the player hasn't crossed into a new chunk.
        self._cached_player_chunk = None
        self._cached_chunk_list = []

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
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        player_chunk = self.level.world_to_chunk(player_position[0], player_position[1], player_position[2])

        # Only redo the (2*RENDER_DISTANCE+1)^3 dict-lookup sweep when the
        # player has actually stepped into a new chunk. This was previously
        # done unconditionally every single frame.
        if player_chunk != self._cached_player_chunk:
            self._cached_player_chunk = player_chunk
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
            self._cached_chunk_list = visible_chunks
        else:
            visible_chunks = self._cached_chunk_list

        # Dirty chunks can appear anywhere in range at any time (block
        # placed/broken nearby). Debounce the actual rebuild: a chunk has
        # to stay dirty for REBUILD_DEBOUNCE seconds with no further
        # changes before it's queued. Without this, mining several blocks
        # in the same chunk within a fraction of a second triggers a full
        # from-scratch chunk remesh (expensive pure-Python face+AO pass)
        # for *each* break as soon as the previous one finishes, and that
        # CPU-heavy background thread work steals GIL time from the main
        # render thread every time. Debouncing coalesces a mining burst
        # into a single rebuild once things settle down.
        now = time.perf_counter()
        for chunk in visible_chunks:
            if chunk.dirty and not chunk.building:
                if chunk.dirty_since is None:
                    chunk.dirty_since = now
                elif now - chunk.dirty_since >= REBUILD_DEBOUNCE:
                    chunk.dirty = False
                    chunk.dirty_since = None
                    chunk.building = True
                    self.build_queue.put(chunk)

        chunks_loaded = 0
        while not self.chunk_meshes.empty() and chunks_loaded < CHUNKS_PER_FRAME:
            chunk, vertices = self.chunk_meshes.get()
            chunk.upload_mesh(vertices)
            chunks_loaded += 1

        # Frustum cull: build the actual draw list from chunks whose AABB
        # intersects the camera frustum. This is normally the single
        # biggest FPS win in a voxel engine - it directly cuts the number
        # of glDrawArrays calls and VBO binds issued per frame, which is
        # far more expensive than the cheap CPU-side plane test.
        self.frustum.update()
        size = self.CHUNK_SIZE
        aabb_visible = self.frustum.aabb_visible
        draw_list = []
        for chunk in visible_chunks:
            cx, cy, cz = chunk.position
            min_x, min_y, min_z = cx * size, cy * size, cz * size
            if aabb_visible(min_x, min_y, min_z, min_x + size, min_y + size, min_z + size):
                draw_list.append(chunk)

        # Opaque pass - enable vertex/texcoord/color state once for the
        # whole pass instead of once per chunk (was ~N x glEnableClientState
        # calls per frame; now a constant 3).
        glDisable(GL_BLEND)
        glDepthMask(GL_TRUE)

        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_TEXTURE_COORD_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)

        for chunk in draw_list:
            chunk.render()

        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_TEXTURE_COORD_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)

        # Transparent pass
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)

        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_TEXTURE_COORD_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)

        for chunk in draw_list:
            chunk.render_transparent()

        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_TEXTURE_COORD_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)

        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)