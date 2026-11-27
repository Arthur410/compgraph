import glfw
from OpenGL.GL import *
from OpenGL.GLU import *
import numpy as np
import ctypes

from mesh import load_obj, subdivide

# Глобальные переменные для управления камерой и загруженными данными
gCamAng = 0.
gCamHeight = 3.
modeFlag = 0
distanceFromOrigin = 45
aspect_ratio = 1.0


# Функция обратного вызова для загрузки .obj файла
def dropCallback(window, paths):
    global mesh_buffer
    if not paths:
        return
    try:
        next_mesh = load_obj(paths[0])
    except (OSError, ValueError) as error:
        print(f"Не удалось загрузить OBJ: {error}")
        return
    mesh_buffer = next_mesh
    print(f"Загружено треугольников: {len(mesh_buffer)}")


# Функция для отрисовки сцены
def render():
    global gCamAng, gCamHeight, distanceFromOrigin
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

    glEnable(GL_DEPTH_TEST)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(distanceFromOrigin, aspect_ratio, 1, 10)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    gluLookAt(5 * np.sin(gCamAng), gCamHeight, 5 * np.cos(gCamAng), 0, 0, 0, 0, 1, 0)

    drawFrame()
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)
    glEnable(GL_LIGHT1)
    glEnable(GL_LIGHT2)

    # Позиции и интенсивности освещения
    glPushMatrix()
    lightPos0 = (1., 2., 3., 1.)
    lightPos1 = (3., 2., 1., 1.)
    lightPos2 = (2., 3., 1., 1.)
    glLightfv(GL_LIGHT0, GL_POSITION, lightPos0)
    glLightfv(GL_LIGHT1, GL_POSITION, lightPos1)
    glLightfv(GL_LIGHT2, GL_POSITION, lightPos2)
    glPopMatrix()
    glPolygonMode(GL_FRONT_AND_BACK, GL_LINE)

    # Установка белого цвета для света и материала
    glColor3f(1.0, 1.0, 1.0)
    glMaterialfv(GL_FRONT, GL_AMBIENT_AND_DIFFUSE, [1.0, 1.0, 1.0, 1.0])

    # Отрисовка объекта
    glPushMatrix()
    if mesh_buffer is not None:
        draw_glDrawArray()
    glPopMatrix()

    glDisable(GL_LIGHTING)


# Функция для отрисовки объекта
def draw_glDrawArray():
    varr = mesh_buffer.reshape(-1, 3)
    glEnableClientState(GL_VERTEX_ARRAY)
    glEnableClientState(GL_NORMAL_ARRAY)
    glNormalPointer(GL_FLOAT, 6 * varr.itemsize, varr)
    glVertexPointer(3, GL_FLOAT, 6 * varr.itemsize, ctypes.c_void_p(varr.ctypes.data + 3 * varr.itemsize))
    glDrawArrays(GL_TRIANGLES, 0, len(mesh_buffer) * 3)
    glDisableClientState(GL_NORMAL_ARRAY)
    glDisableClientState(GL_VERTEX_ARRAY)


# Функция для отрисовки координатной оси
def drawFrame():
    glBegin(GL_LINES)
    glColor3ub(255, 0, 0)
    glVertex3fv(np.array([0., 0., 0.]))
    glVertex3fv(np.array([1., 0., 0.]))
    glColor3ub(0, 255, 0)
    glVertex3fv(np.array([0., 0., 0.]))
    glVertex3fv(np.array([0., 1., 0.]))
    glColor3ub(0, 0, 255)
    glVertex3fv(np.array([0., 0., 0]))
    glVertex3fv(np.array([0., 0., 1.]))
    glEnd()


def increase_detail():
    global mesh_buffer
    if mesh_buffer is not None:
        try:
            mesh_buffer = subdivide(mesh_buffer)
        except ValueError as error:
            print(error)


def decrease_detail():
    global mesh_buffer
    if mesh_buffer is not None:
        mesh_buffer = np.ascontiguousarray(mesh_buffer[::2])


# Функция обработки клавиш
def key_callback(window, key, scancode, action, mods):
    global gCamAng, gCamHeight, modeFlag, distanceFromOrigin
    # Определение шага для изменения размера
    step = 0.1

    if action == glfw.PRESS or action == glfw.REPEAT:
        if key == glfw.KEY_A:
            gCamAng += np.radians(-10 % 360)
        elif key == glfw.KEY_D:
            gCamAng += np.radians(10 % 360)
        elif key == glfw.KEY_W:
            if gCamHeight < 9:
                gCamHeight += .1
        elif key == glfw.KEY_S:
            if gCamHeight > -9:
                gCamHeight += -.1
        elif key == glfw.KEY_Q:
            if distanceFromOrigin > 1:
                distanceFromOrigin -= 1
        elif key == glfw.KEY_E:
            if distanceFromOrigin < 179:
                distanceFromOrigin += 1
        elif key == glfw.KEY_V:
            gCamAng = 0.
            gCamHeight = 1.
            distanceFromOrigin = 45
        elif key == glfw.KEY_KP_ADD:  # Увеличение вершин
            increase_detail()
        elif key == glfw.KEY_KP_SUBTRACT:  # Уменьшение вершин
            decrease_detail()


mesh_buffer = None

mouse_button_pressed = False  # переменная для отслеживания состояния нажатия кнопки мыши

def cursor_pos_callback(window, xpos, ypos):
    global gCamAng, mouse_button_pressed
    sensitivity = 0.1
    if mouse_button_pressed:  # проверяем, зажата ли кнопка мыши
        width, height = glfw.get_window_size(window)
        dx = xpos - width / 2  # половина ширины окна
        gCamAng += dx * sensitivity
        glfw.set_cursor_pos(window, width / 2, height / 2)  # сбрасываем положение курсора в центр окна

def mouse_button_callback(window, button, action, mods):
    global mouse_button_pressed
    if button == glfw.MOUSE_BUTTON_RIGHT:
        if action == glfw.PRESS:
            mouse_button_pressed = True
        elif action == glfw.RELEASE:
            mouse_button_pressed = False

def main():
    if not glfw.init():
        return
    window = glfw.create_window(640, 640, '3D Obj File Viewer', None, None)
    if not window:
        glfw.terminate()
        return
    glfw.make_context_current(window)
    framebuffer_size_callback(window, *glfw.get_framebuffer_size(window))
    glfw.set_key_callback(window, key_callback)
    glfw.set_framebuffer_size_callback(window, framebuffer_size_callback)
    glfw.set_drop_callback(window, dropCallback)
    glfw.set_cursor_pos_callback(window, cursor_pos_callback)
    glfw.set_input_mode(window, glfw.CURSOR, glfw.CURSOR_DISABLED)
    glfw.set_mouse_button_callback(window, mouse_button_callback)  # добавляем обратный вызов для отслеживания нажатия кнопки мыши
    glfw.swap_interval(1)
    while not glfw.window_should_close(window):
        glfw.poll_events()
        render()
        glfw.swap_buffers(window)
    glfw.terminate()



# Функция обратного вызова для изменения размера окна
def framebuffer_size_callback(window, width, height):
    global aspect_ratio
    if width > 0 and height > 0:
        aspect_ratio = width / height
        glViewport(0, 0, width, height)


if __name__ == "__main__":
    main()
