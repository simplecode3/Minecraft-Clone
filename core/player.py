import math
import pygame
from OpenGL.GL import *
from core.settings import *
import core.globals
from core.AABB import *
from core.block import *
import random

class Player:
    def __init__(self, level):
        self.position = START_POSITION
        self.bePos = self.position
        self.look_at = [0, 0, 0]
        self.width = 0.6
        self.height = 1.8
        self.eye_height = 1.62
        self.velocity_y = 0.0
        self.gravity = 26.0          # ≈ 32 blocks/
        self.skipTime = False
        self.gblocks = core.globals.blocks
        self.jump_velocity = 8.4
        self.on_ground = False
        self.eye = [self.position[0], self.position[1] + self.eye_height, self.position[2]]

        self.yaw = 0.0
        self.pitch = 0.0
        self.level = level

        self.move_speed = PLAYER_MOVE_SPEED          # Blocks per second
        self.mouse_sensitivity = MOUSE_SENS
    
    def AABB(self):
        x, y, z = self.position

        return AABB(
            x - self.width / 2,
            y,
            z - self.width / 2,

            self.width,
            self.height,
            self.width
        )

    def collides(self):
        player_box = self.AABB()

        x0 = math.floor(player_box.min_x)
        x1 = math.floor(player_box.max_x)

        y0 = math.floor(player_box.min_y)
        y1 = math.floor(player_box.max_y)

        z0 = math.floor(player_box.min_z)
        z1 = math.floor(player_box.max_z)

        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):

                    if self.level.get_block(x, y, z) is None:
                        continue

                    block_box = Block(x, y, z).AABB()

                    if player_box.intersects(block_box):
                        return True

        return False
    def move(self, dx = None, dy = None, dz = None):
        if not core.globals.RUNNING: core.globals.RUNNING = True
        if dx != None:
            self.position[0] += dx
            if self.collides() and not BLINK:
                self.position[0] -= dx
        if dy != None:
            self.position[1] += dy
            if self.collides() and not BLINK:
                self.position[1] -= dy
        if dz != None:
            self.position[2] += dz
            if self.collides() and not BLINK:
                self.position[2] -= dz
        if int(self.position[0]) != self.bePos[0] or int(self.position[1]) != self.bePos[1] or int(self.position[2]) != self.bePos[2]:
            block = self.level.get_block(int(self.position[0]), int(self.position[1]) - 1, int(self.position[2]))
            if block != None:
                if not self.skipTime:
                    self.gblocks.blocks[block].sound_walk.play()
                    self.skipTime = True
                else: self.skipTime = False
    def update(self, dt):
        global PLAYER_REACH
        if self.position != core.globals.PLAYER_POS:
            self.position = core.globals.PLAYER_POS.copy()
        if self.yaw != core.globals.PLAYER_YAW: self.yaw = core.globals.PLAYER_YAW
        if self.pitch != core.globals.PLAYER_PITCH: self.pitch = core.globals.PLAYER_PITCH

        keys = pygame.key.get_pressed()
        mouse = pygame.mouse.get_pressed()

        # Mouse
        mx, my = pygame.mouse.get_rel()

        if INVERT_MOUSE: self.yaw += mx * self.mouse_sensitivity
        else: self.yaw -= mx * self.mouse_sensitivity
        self.pitch -= my * self.mouse_sensitivity

        self.pitch = max(-89.0, min(89.0, self.pitch))

        # RAY CAST BLOCK
        yaw = math.radians(self.yaw)
        pitch = math.radians(self.pitch)

        self.direction = (
            -math.sin(yaw) * math.cos(pitch),
            math.sin(pitch),
            -math.cos(yaw) * math.cos(pitch)
        )

        self.look_at = self.raycast()

        # Movement input
        move_x = 0.0
        move_z = 0.0
        move_y = 0.0

        if keys[pygame.K_w]:
            move_z += 1

        if keys[pygame.K_s]:
            move_z -= 1

        if keys[pygame.K_a]:
            move_x -= 1

        if keys[pygame.K_d]:
            move_x += 1

        if keys[pygame.K_1]: core.globals.active_slot = 0
        if keys[pygame.K_2]: core.globals.active_slot = 1
        if keys[pygame.K_3]: core.globals.active_slot = 2
        if keys[pygame.K_4]: core.globals.active_slot = 3
        if keys[pygame.K_5]: core.globals.active_slot = 4
        if keys[pygame.K_6]: core.globals.active_slot = 5
        if keys[pygame.K_7]: core.globals.active_slot = 6
        if keys[pygame.K_8]: core.globals.active_slot = 7
        if keys[pygame.K_9]: core.globals.active_slot = 8


        if CAN_FLY:
            if keys[pygame.K_SPACE]:
                move_y += 1

            if keys[pygame.K_LSHIFT]:
                move_y -= 1
        else:
            if keys[pygame.K_SPACE] and self.on_ground:
                self.velocity_y = self.jump_velocity
                self.on_ground = False

        
        # Normalize (prevents faster diagonal movement)
        length = math.hypot(move_x, move_z)

        if length > 0:
            move_x /= length
            move_z /= length

        # yaw = math.radians(self.yaw)

        forward_x = -math.sin(yaw)
        forward_z = -math.cos(yaw)

        right_x = math.cos(yaw)
        right_z = -math.sin(yaw)

        # Convert local movement to world movement
        dx = (right_x * move_x + forward_x * move_z)
        dz = (right_z * move_x + forward_z * move_z)
        dy = self.velocity_y * dt
        
        if CAN_FLY:
            self.move(
                dx * self.move_speed * dt,
                move_y * self.move_speed * dt,
                dz * self.move_speed * dt
            )
        else:
            self.move(
                dx=dx * self.move_speed * dt,
                dz=dz * self.move_speed * dt
            )
        
        
        if not CAN_FLY:
            self.velocity_y -= self.gravity * dt
            old_y = self.position[1]
            self.position[1] += dy
            if self.collides():
                self.position[1] = old_y
                self.velocity_y = 0
                if dy < 0:
                    self.on_ground = True
            else:
                self.on_ground = False

        self.eye = [
            self.position[0],
            self.position[1] + self.eye_height,
            self.position[2]
        ]

        core.globals.PLAYER_POS = self.position
        core.globals.PLAYER_YAW = self.yaw
        core.globals.PLAYER_PITCH = self.pitch
        core.globals.PLAYER_FACE = self.look_at[1]
        self.bePos = (int(self.position[0]), int(self.position[1]), int(self.position[2]))

        if keys[pygame.K_r]: 
            core.globals.PLAYER_POS = START_POSITION.copy()



    def apply(self):
        glRotatef(-self.pitch, 1, 0, 0)
        glRotatef(-self.yaw, 0, 1, 0)

        glTranslatef(
            -self.eye[0],
            -self.eye[1],
            -self.eye[2]
        )
    
    def raycast(self):
        global PLAYER_REACH
        ox, oy, oz = self.eye
        dx, dy, dz = self.direction

        # Current voxel
        x = math.floor(ox)
        y = math.floor(oy)
        z = math.floor(oz)

        # Direction of travel
        step_x = 1 if dx > 0 else -1
        step_y = 1 if dy > 0 else -1
        step_z = 1 if dz > 0 else -1

        # Distance to cross one block
        tDeltaX = abs(1 / dx) if dx != 0 else float("inf")
        tDeltaY = abs(1 / dy) if dy != 0 else float("inf")
        tDeltaZ = abs(1 / dz) if dz != 0 else float("inf")

        # Distance to first grid boundary
        if dx > 0:
            tMaxX = (x + 1 - ox) * tDeltaX
        else:
            tMaxX = (ox - x) * tDeltaX

        if dy > 0:
            tMaxY = (y + 1 - oy) * tDeltaY
        else:
            tMaxY = (oy - y) * tDeltaY

        if dz > 0:
            tMaxZ = (z + 1 - oz) * tDeltaZ
        else:
            tMaxZ = (oz - z) * tDeltaZ

        distance = 0.0

        while distance <= PLAYER_REACH:

            if self.level.get_block(x, y, z) is not None:
                try:
                    return (x, y, z), face
                except UnboundLocalError:
                    return (x, y, z), "top"

            if tMaxX < tMaxY:
                if tMaxX < tMaxZ:
                    x += step_x
                    distance = tMaxX
                    tMaxX += tDeltaX
                    face = "west" if step_x > 0 else "east"
                else:
                    z += step_z
                    distance = tMaxZ
                    tMaxZ += tDeltaZ
                    face = "north" if step_z > 0 else "south"
            else:
                if tMaxY < tMaxZ:
                    y += step_y
                    distance = tMaxY
                    tMaxY += tDeltaY
                    face = "bottom" if step_y > 0 else "top"
                else:
                    z += step_z
                    distance = tMaxZ
                    tMaxZ += tDeltaZ
                    face = "north" if step_z > 0 else "south"

        return None, None
    
    def mouse_event(self, click_type, tile):
        block_lookat = self.look_at
        if click_type == 1:
            if block_lookat[0] != None and tile != -1: 
                        face = block_lookat[1]
                        pos = [block_lookat[0][0], block_lookat[0][1], block_lookat[0][2]]
                        if face == "top": pos[1] += 1
                        elif face == "bottom": pos[1] -= 1
                        elif face == "north": pos[2] -= 1
                        elif face == "south":pos[2] += 1
                        elif face == "east": pos[0] += 1
                        elif face == "west": pos[0] -= 1

                        new_box = Block(pos[0], pos[1], pos[2]).AABB()
                        if not self.AABB().intersects(new_box):
                            self.level.set_block(pos[0], pos[1], pos[2], tile)
                        
        else:
            if block_lookat[0] != None: self.level.destroy_block(block_lookat[0][0], block_lookat[0][1], block_lookat[0][2])