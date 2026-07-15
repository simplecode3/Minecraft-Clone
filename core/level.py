import pickle
import lzma
import os
import core.globals
from core.chunk import *
from core.settings import *

class Level:
    level = {}
    attrs = {}

    def __init__(self, blocks):
        global CHUNK_SIZE
        self.CHUNK_SIZE = CHUNK_SIZE
        self.blocks = blocks
    def check_chunk(self, x, y, z):
        if (x, y, z) in self.level:
            return True
        else:
            return False
    def world_to_chunk(self, x, y, z):
        chunk_x = x // self.CHUNK_SIZE
        chunk_y = y // self.CHUNK_SIZE
        chunk_z = z // self.CHUNK_SIZE

        local_x = x % self.CHUNK_SIZE
        local_y = y % self.CHUNK_SIZE
        local_z = z % self.CHUNK_SIZE

        return chunk_x, chunk_y, chunk_z, local_x, local_y, local_z


    def chunk_to_world(self, chunk_x, chunk_y, chunk_z, local_x, local_y, local_z):
        world_x = chunk_x * self.CHUNK_SIZE + local_x
        world_y = chunk_y * self.CHUNK_SIZE + local_y
        world_z = chunk_z * self.CHUNK_SIZE + local_z

        return world_x, world_y, world_z
    def get_block(self, x, y, z):
        chunk_x, chunk_y, chunk_z, local_x, local_y, local_z = self.world_to_chunk(x, y, z)
        if self.check_chunk(chunk_x, chunk_y, chunk_z):
            return self.level[(chunk_x, chunk_y, chunk_z)].get_block(local_x, local_y, local_z)
        else:
            return None
    
    def near_chunks_update(self, chunk_x, chunk_y, chunk_z, local_x, local_y, local_z):
        x = 0
        if local_x == 0: # X-
            chunk = self.get_chunk(chunk_x - 1, chunk_y, chunk_z)
            if chunk:
                chunk.dirty = True
        if local_x == CHUNK_SIZE - 1: # X+
            chunk = self.get_chunk(chunk_x + 1, chunk_y, chunk_z)
            if chunk:
                chunk.dirty = True
        if local_y == 0: # Y-
            chunk = self.get_chunk(chunk_x, chunk_y - 1, chunk_z)
            if chunk:
                chunk.dirty = True
        if local_y == CHUNK_HEIGHT - 1: # Y+
            chunk = self.get_chunk(chunk_x, chunk_y + 1, chunk_z)
            if chunk:
                chunk.dirty = True
        if local_z == 0: # Z-
            chunk = self.get_chunk(chunk_x, chunk_y, chunk_z - 1)
            if chunk:
                chunk.dirty = True
        if local_z == CHUNK_SIZE - 1: # Z+
            chunk = self.get_chunk(chunk_x, chunk_y, chunk_z + 1)
            if chunk:
                chunk.dirty = True
    def set_block(self, x, y, z, tile, LOAD_WORLD = False):
        chunk_x, chunk_y, chunk_z, local_x, local_y, local_z = self.world_to_chunk(x, y, z)
        if self.check_chunk(chunk_x, chunk_y, chunk_z):
            self.level[(chunk_x, chunk_y, chunk_z)].set_block(x, y, z, tile)
        else:
            self.level[(chunk_x, chunk_y, chunk_z)] = Chunk((chunk_x, chunk_y, chunk_z), self.get_block, self.blocks)
            self.level[(chunk_x, chunk_y, chunk_z)].set_block(x, y, z, tile)
        if not LOAD_WORLD: self.near_chunks_update(chunk_x, chunk_y, chunk_z, local_x, local_y, local_z)
    def destroy_block(self, x, y, z, LOAD_WORLD = False):
        chunk_x, chunk_y, chunk_z, local_x, local_y, local_z = self.world_to_chunk(x, y, z)
        if self.check_chunk(chunk_x, chunk_y, chunk_z): 
            self.level[(chunk_x, chunk_y, chunk_z)].destroy_block(local_x, local_y, local_z)
            if not LOAD_WORLD: self.near_chunks_update(chunk_x, chunk_y, chunk_z, local_x, local_y, local_z)
    def get_chunk(self, x, y, z):
        if self.check_chunk(x, y, z):
            return self.level[(x, y, z)]
        else:
            return None
    def all_blocks(self):
        out = {}
        for chunk in self.level:
            for block in self.level[chunk].blocks:
                y = block[1]
                x, z = self.chunk_to_world(chunk[0], chunk[1], block[0], block[2])
                out[(x, y, z)] = self.level[chunk].blocks[block]
        return out
    
    def saveWorld(self, filename = "level.ls"):
        try:
            glevel = {}
            for chunk in self.level: glevel[chunk] = self.level[chunk].blocks
            attrs = {"player_pos": core.globals.PLAYER_POS, "player_rotate": (core.globals.PLAYER_YAW, core.globals.PLAYER_PITCH)}
            level = pickle.dumps(glevel)
            attrs = pickle.dumps(attrs)
            result = lzma.compress(level + LEVEL_SAVE_SPLIT + attrs)
            if os.path.isdir(SAVE_DIR): file = os.path.join(SAVE_DIR, filename)
            else: file = filename
            with open(file, 'wb') as f:
                f.write(result)
                f.close()
            return True
        except Exception as e:
            print(f"Error while save level: {e}")
        return False

    def loadWorld(self, filename = "level.ls"):
        if os.path.isdir(SAVE_DIR): file = os.path.join(SAVE_DIR, filename)
        else: file = filename
        if os.path.isfile(file):
            try:
                raw_level = lzma.decompress(open(file, 'rb').read()).split(LEVEL_SAVE_SPLIT)
                level = pickle.loads(raw_level[0])
                attrs = pickle.loads(raw_level[1])
                for chunk in level: 
                    self.level[chunk] = Chunk(chunk, self.get_block, self.blocks)
                    self.level[chunk].blocks = level[chunk]
                if attrs.get("player_pos"): core.globals.PLAYER_POS = attrs["player_pos"]
                if attrs.get("player_rotate"): 
                    core.globals.PLAYER_YAW = attrs["player_rotate"][0]
                    core.globals.PLAYER_PITCH = attrs["player_rotate"][1]
                return True
            except Exception as e:
                print(f"Error while load level: {e}")
        return False
    def random_tick(self):
        player_chunk = self.world_to_chunk(core.globals.PLAYER_POS[0], core.globals.PLAYER_POS[1], core.globals.PLAYER_POS[2])
        for _ in range(RANDOM_TICK_SPEED):
            for dx in range(-SUMULATION_DISTANCE, SUMULATION_DISTANCE + 1):
                for dz in range(-SUMULATION_DISTANCE, SUMULATION_DISTANCE + 1):
                    for dy in range(-SUMULATION_DISTANCE, SUMULATION_DISTANCE + 1):

                        cx = player_chunk[0] + dx
                        cy = player_chunk[1] + dy
                        cz = player_chunk[2] + dz

                        chunk = self.get_chunk(cx, cy, cz)
                        if chunk is None:
                            continue
                        bx, by, bz = (
                            random.randint(0, (CHUNK_SIZE - 1)),
                            random.randint(0, (CHUNK_HEIGHT - 1)),
                            random.randint(0, (CHUNK_SIZE - 1))
                        )
                        block = chunk.get_block(bx, by, bz)
                        if block is None:
                            continue
                        
                        gblocks = core.globals.blocks.blocks
                        block = gblocks[block]
                        
                        # block.tick(self)
