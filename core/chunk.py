from OpenGL.GL import *
import numpy as np
import ctypes
from core.settings import *
from core.blocks import *
from core.particle import *
import core.globals

class Chunk:
    FACE_DATA = {
        "top": (
            (0, 1, 0),
            [
                (0,1,1), (1,1,1), (1,1,0),
                (0,1,1), (1,1,0), (0,1,0),
            ],
            "texture_top"
        ),
        "bottom": (
            (0,-1,0),
            [
                (0,0,0), (1,0,0), (1,0,1),
                (0,0,0), (1,0,1), (0,0,1),
            ],
            "texture_bottom"
        ),
        "north": (
            (0,0,-1),
            [
                (0,0,0), (0,1,0), (1,1,0),
                (0,0,0), (1,1,0), (1,0,0),
            ],
            "texture_north"
        ),
        "south": (
            (0,0,1),
            [
                (1,0,1), (1,1,1), (0,1,1),
                (1,0,1), (0,1,1), (0,0,1),
            ],
            "texture_south"
        ),
        "west": (
            (-1,0,0),
            [
                (0,0,1), (0,1,1), (0,1,0),
                (0,0,1), (0,1,0), (0,0,0),
            ],
            "texture_west"
        ),
        "east": (
            (1,0,0),
            [
                (1,0,0), (1,1,0), (1,1,1),
                (1,0,0), (1,1,1), (1,0,1),
            ],
            "texture_east"
        )
    }

    UV = (
        (0,1),
        (0,0),
        (1,0),
        (0,1),
        (1,0),
        (1,1),
    )
    def __init__(self, position, level_block, blocks):
        global CHUNK_SIZE, TILE_SIZE, ATLAS_SIZE
        self.size = CHUNK_SIZE
        self.ATLAS_SIZE = ATLAS_SIZE
        self.TILE_SIZE = TILE_SIZE
        self.blocks = {}
        self.gblocks = blocks
        self.building = False
        self.queue = False
        self.vertices = []
        self.texture = core.globals.texture
    
        self.vbo = glGenBuffers(1)
        self.transparent_vbo = glGenBuffers(1)

        self.vertex_count = 0
        self.transparent_vertex_count = 0

        self.dirty = True
        self.position = position
        self.level_block = level_block
    def __getstate__(self):
        state = self.__dict__.copy()
        state.pop("vbo", None)
        state.pop("gblocks", None)
        return state

    def __setstate__(self, state):
        self.__dict__.update(state)

        self.vbo = glGenBuffers(1)
        self.vertex_count = 0
        self.dirty = True
    def get_block(self, x, y, z):
        if (x, y, z) in self.blocks:
            return self.blocks[(x, y, z)]
        else:
            return None
    def set_block(self, x, y, z, tile):
        local_x = x % self.size
        local_y = y % self.size
        local_z = z % self.size
        block = self.gblocks[tile]
        block.sound_place.play()
        self.blocks[(local_x, local_y, local_z)] = tile
        self.dirty = True
    def destroy_block(self, x, y, z):
        local_x = x % self.size
        local_y = y % self.size
        local_z = z % self.size

        try:
            block_id = self.blocks[(local_x, local_y, local_z)]
            block = self.gblocks[block_id]
            if not block.unbreakable:

                block.sound_break.play()

                # World position
                world_x = self.position[0] * self.size + local_x
                world_y = self.position[1] * self.size + local_y
                world_z = self.position[2] * self.size + local_z

                # Spawn particles
                

                tx, ty = block.texture_north
                transparent = block.transparent
                block = self.blocks.pop((local_x, local_y, local_z))

                for _ in range(32):
                    core.globals.particles.append(
                        Particle(
                            world_x + 0.5,
                            world_y + 0.5,
                            world_z + 0.5,
                            tx,
                            ty,
                            self.texture,
                            transparent
                        )
                    )

                self.dirty = True

        except KeyError:
            pass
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
    def add_face(self, verts, u0, u1, v0, v1):
        uv = [
            (u0, v1),
            (u1, v1),
            (u1, v0),

            (u0, v1),
            (u1, v0),
            (u0, v0),
        ]

        for (x, y, z), (u, v) in zip(verts, uv):
            self.vertices.extend([
                x,
                y,
                z,
                u,
                v
        ])
    def chunk_to_world(self, chunk_x, chunk_y, chunk_z, local_x, local_y, local_z):
        world_x = chunk_x * self.size + local_x
        world_y = chunk_y * self.size + local_y
        world_z = chunk_z * self.size + local_z

        return world_x, world_y, world_z
    
    def build_mesh(self):
        opaque = []
        transparent = []

        chunk_x = self.position[0] * self.size
        chunk_y = self.position[1] * self.size
        chunk_z = self.position[2] * self.size

        level_block = self.level_block

        for (lx, y, lz), block_id in self.blocks.items():

            block = self.gblocks.get(block_id)
            if block is None:
                continue

            wx = chunk_x + lx
            wy = chunk_y + y
            wz = chunk_z + lz

            mesh = transparent if getattr(block, "transparent", False) else opaque

            for (dx, dy, dz), verts, tex_name in self.FACE_DATA.values():

                if not (lx == 0 or lx == self.size-1 or
                        y == 0 or y == self.size-1 or
                        lz == 0 or lz == self.size-1):

                    nb = self.get_block(lx+dx, y+dy, lz+dz)

                else:

                    nb = level_block(wx+dx, wy+dy, wz+dz)

                # Hide face only if neighbour is opaque
                if nb is not None:
                    nblock = self.gblocks.get(nb)
                    if nblock and not getattr(nblock, "transparent", False):
                        continue

                tx, ty = getattr(block, tex_name)

                u0, u1, v0, v1 = self.get_uv(tx, ty)

                for (vx, vy, vz), (uu, vv) in zip(verts, self.UV):
                    mesh.extend((
                        wx + vx,
                        wy + vy,
                        wz + vz,
                        u0 if uu == 0 else u1,
                        v1 if vv == 1 else v0
                    ))

        return opaque, transparent
    def upload_mesh(self, meshes):

        opaque, transparent = meshes

        data = np.array(opaque, np.float32)

        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(
            GL_ARRAY_BUFFER,
            data.nbytes,
            data,
            GL_STATIC_DRAW
        )

        self.vertex_count = len(data) // 5

        data = np.array(transparent, np.float32)

        glBindBuffer(GL_ARRAY_BUFFER, self.transparent_vbo)
        glBufferData(
            GL_ARRAY_BUFFER,
            data.nbytes,
            data,
            GL_STATIC_DRAW
        )

        self.transparent_vertex_count = len(data) // 5

        self.dirty = False
    def render(self):
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_TEXTURE_COORD_ARRAY)
        stride = 5 * 4
        glVertexPointer(
            3,
            GL_FLOAT,
            stride,
            ctypes.c_void_p(0)
        )
        glTexCoordPointer(
            2,
            GL_FLOAT,
            stride,
            ctypes.c_void_p(12)
        )
        glDrawArrays(
            GL_TRIANGLES,
            0,
            self.vertex_count
        )
        glDisableClientState(GL_VERTEX_ARRAY)
        glDisableClientState(GL_TEXTURE_COORD_ARRAY)
    def render_transparent(self):
        if self.transparent_vertex_count == 0:
            return

        glBindBuffer(GL_ARRAY_BUFFER, self.transparent_vbo)

        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_TEXTURE_COORD_ARRAY)

        stride = 20

        glVertexPointer(3, GL_FLOAT, stride, ctypes.c_void_p(0))
        glTexCoordPointer(2, GL_FLOAT, stride, ctypes.c_void_p(12))

        glDrawArrays(GL_TRIANGLES, 0, self.transparent_vertex_count)

        glDisableClientState(GL_VERTEX_ARRAY)
        glDisableClientState(GL_TEXTURE_COORD_ARRAY)