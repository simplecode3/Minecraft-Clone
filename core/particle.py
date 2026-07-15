from OpenGL.GL import *
import random
import core.globals

ATLAS_SIZE = 256
TILE_SIZE = 16

class Particle:
    def __init__(self, x, y, z, tile_x, tile_y, texture, transparent):
        self.x = x
        self.y = y
        self.z = z

        self.texture = texture
        self.transparent = transparent

        self.life = 1.0
        self.size = 0.10

        self.vx = random.uniform(-2.0, 2.0)
        self.vy = random.uniform(1.5, 3.0)
        self.vz = random.uniform(-2.0, 2.0)

        # Random 4x4 piece of the 16x16 texture
        sx = random.randint(0, 3)
        sy = random.randint(0, 3)

        px = tile_x * TILE_SIZE + sx * 4
        py = tile_y * TILE_SIZE + sy * 4

        self.u0 = px / ATLAS_SIZE
        self.u1 = (px + 4) / ATLAS_SIZE

        self.v0 = 1.0 - (py / ATLAS_SIZE)
        self.v1 = 1.0 - ((py + 4) / ATLAS_SIZE)

    def update(self, dt):
        self.life -= dt

        self.vy -= 16.8 * dt

        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt

    def render(self):
        if self.transparent: 
            glEnable(GL_TEXTURE_2D)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glEnable(GL_ALPHA_TEST)
            glAlphaFunc(GL_GREATER, 0.1)
        
        glBindTexture(GL_TEXTURE_2D, self.texture)
        glDisable(GL_CULL_FACE)

        glPushMatrix()

        glTranslatef(self.x, self.y, self.z)

        # Face the camera
        glRotatef(-core.globals.PLAYER_YAW, 0, 1, 0)
        glRotatef(core.globals.PLAYER_PITCH, 1, 0, 0)

        s = self.size

        glBegin(GL_QUADS)

        glTexCoord2f(self.u0, self.v1)
        glVertex3f(-s, -s, 0)

        glTexCoord2f(self.u1, self.v1)
        glVertex3f( s, -s, 0)

        glTexCoord2f(self.u1, self.v0)
        glVertex3f( s,  s, 0)

        glTexCoord2f(self.u0, self.v0)
        glVertex3f(-s,  s, 0)

        glEnd()

        glPopMatrix()
        glEnable(GL_CULL_FACE)