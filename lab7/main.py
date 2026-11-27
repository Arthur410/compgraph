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
currentProjection = 0  # 0: перспективная, 1: ортогональная
currentReflectionType = 0  # 0: нет, 1: диффузное, 2: зеркальное, 3: фоновое

ambient_light = [0.1, 0.1, 0.1, 1.0]
diffuse_light = [1.0, 1.0, 1.0, 1.0]
specular_light = [1.0, 1.0, 1.0, 1.0]

current_light_index = 0  # Индекс текущего типа освещения: 0 - фон, 1 - диффузное, 2 - зеркальное
light_colors = [
    [ambient_light, "Фоновое освещение"],
    [diffuse_light, "Диффузное освещение"],
    [specular_light, "Зеркальное освещение"]
]

current_light_type = 0  # Индекс текущего типа источника света
light_types = ["Точечный свет", "Прожектор", "Направленный свет"]


def toggle_light_type():
    global current_light_type
    current_light_type = (current_light_type + 1) % 3
    print(f"Текущий тип источника света: {light_types[current_light_type]}")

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
    global gCamAng, gCamHeight, distanceFromOrigin, currentLightModel, currentProjection, currentReflectionType
    global light_colors, current_material_index

    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

    glEnable(GL_DEPTH_TEST)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()

    if currentProjection == 0:
        gluPerspective(distanceFromOrigin, aspect_ratio, 1, 10)  # Перспективная проекция
    else:
        glOrtho(-5 * aspect_ratio, 5 * aspect_ratio, -5, 5, 1, 10)  # Ортогональная проекция

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    gluLookAt(5 * np.sin(gCamAng), gCamHeight, 5 * np.cos(gCamAng), 0, 0, 0, 0, 1, 0)
    drawFrame()
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)
    glEnable(GL_LIGHT1)
    glEnable(GL_LIGHT2)

    # Применяем выбранную модель освещения
    if currentLightModel == 0:
        glLightModeli(GL_LIGHT_MODEL_LOCAL_VIEWER, GL_TRUE)
    elif currentLightModel == 1:
        glLightModeli(GL_LIGHT_MODEL_TWO_SIDE, GL_TRUE)
    elif currentLightModel == 2:
        ambientLight = [0.5, 0.5, 0.5, 1.0]
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, ambientLight)
    elif currentLightModel == 3:
        glLightModeli(GL_LIGHT_MODEL_COLOR_CONTROL, GL_SEPARATE_SPECULAR_COLOR)

    # Позиции и интенсивности освещения
    glPushMatrix()
    apply_light_settings()
    glPopMatrix()

    # Устанавливаем цвета освещения
    glLightfv(GL_LIGHT0, GL_AMBIENT, light_colors[0][0])
    glLightfv(GL_LIGHT0, GL_DIFFUSE, light_colors[1][0])
    glLightfv(GL_LIGHT0, GL_SPECULAR, light_colors[2][0])

    if currentReflectionType == 0:
        glDisable(GL_LIGHTING)
    elif currentReflectionType == 1:
        glEnable(GL_LIGHTING)
        glMaterialfv(GL_FRONT, GL_AMBIENT_AND_DIFFUSE, [1.0, 1.0, 1.0, 1.0])
        glMaterialfv(GL_FRONT, GL_SPECULAR, [0.0, 0.0, 0.0, 1.0])
    elif currentReflectionType == 2:
        glEnable(GL_LIGHTING)
        glMaterialfv(GL_FRONT, GL_AMBIENT_AND_DIFFUSE, [1.0, 1.0, 1.0, 1.0])
        glMaterialfv(GL_FRONT, GL_SPECULAR, [1.0, 1.0, 1.0, 1.0])
        glMaterialf(GL_FRONT, GL_SHININESS, 50)
    elif currentReflectionType == 3:
        glEnable(GL_LIGHTING)
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, [0.2, 0.2, 0.2, 1.0])
        glMaterialfv(GL_FRONT, GL_AMBIENT_AND_DIFFUSE, [1.0, 1.0, 1.0, 1.0])

    # Установка текущего материала
    set_material(current_material_index)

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


def apply_light_settings():
    global current_light_type

    # Общая позиция света
    lightPos0 = (1., 2., 3., 1.)  # x, y, z, w (1 - позиционный источник, 0 - направленный)
    glLightfv(GL_LIGHT0, GL_POSITION, lightPos0)

    if current_light_type == 0:  # Точечный свет
        glLightf(GL_LIGHT0, GL_SPOT_CUTOFF, 180.0)
        glLightf(GL_LIGHT0, GL_CONSTANT_ATTENUATION, 1.0)  # Постоянное затухание
        glLightf(GL_LIGHT0, GL_LINEAR_ATTENUATION, 0.05)  # Линейное затухание
        glLightf(GL_LIGHT0, GL_QUADRATIC_ATTENUATION, 0.0)  # Квадратичное затухание

    elif current_light_type == 1:  # Прожектор
        glLightf(GL_LIGHT0, GL_SPOT_CUTOFF, 45.0)
        glLightf(GL_LIGHT0, GL_SPOT_EXPONENT, 4.0)
        spot_dir = [0.0, -1.0, -1.0]
        glLightfv(GL_LIGHT0, GL_SPOT_DIRECTION, spot_dir)
        glLightf(GL_LIGHT0, GL_CONSTANT_ATTENUATION, 1.0)  # Постоянное затухание
        glLightf(GL_LIGHT0, GL_LINEAR_ATTENUATION, 0.05)  # Линейное затухание
        glLightf(GL_LIGHT0, GL_QUADRATIC_ATTENUATION, 0.0)  # Квадратичное затухание

    elif current_light_type == 2:  # Направленный свет
        lightPos0 = (1., 2., 3., 0.)  # Направленный свет, w = 0
        glLightfv(GL_LIGHT0, GL_POSITION, lightPos0)
        glLightf(GL_LIGHT0, GL_SPOT_CUTOFF, 180.0)
        glLightf(GL_LIGHT0, GL_CONSTANT_ATTENUATION, 1.0)  # Постоянное затухание
        glLightf(GL_LIGHT0, GL_LINEAR_ATTENUATION, 0.0)  # Линейное затухание
        glLightf(GL_LIGHT0, GL_QUADRATIC_ATTENUATION, 0.0)  # Квадратичное затухание

current_material_index = 0  # Индекс текущего материала
materials = [
    {"ambient": [0.2, 0.2, 0.2, 1.0], "diffuse": [0.8, 0.8, 0.8, 1.0], "specular": [0.0, 0.0, 0.0, 1.0], "shininess": 0},
    {"ambient": [0.1, 0.1, 0.1, 1.0], "diffuse": [0.5, 0.2, 0.2, 1.0], "specular": [0.3, 0.3, 0.3, 1.0], "shininess": 10},
    {"ambient": [0.2, 0.2, 0.6, 1.0], "diffuse": [0.3, 0.3, 0.8, 1.0], "specular": [0.9, 0.9, 0.9, 1.0], "shininess": 50},
]
currentLightModel = 0 # Индекс текущей модели освещения

def set_material(index):
    material = materials[index]
    glMaterialfv(GL_FRONT, GL_AMBIENT, material["ambient"])
    glMaterialfv(GL_FRONT, GL_DIFFUSE, material["diffuse"])
    glMaterialfv(GL_FRONT, GL_SPECULAR, material["specular"])
    glMaterialf(GL_FRONT, GL_SHININESS, material["shininess"])

# Функция обработки клавиш
def key_callback(window, key, scancode, action, mods):
    global gCamAng, gCamHeight, modeFlag, currentLightModel, distanceFromOrigin, current_material_index, current_light_index, currentReflectionType, currentProjection
    # Определение шага для изменения размера
    step = 0.1

    if action == glfw.PRESS or action == glfw.REPEAT:
        if key == glfw.KEY_I:
            currentProjection = (currentProjection + 1) % 2
            if currentProjection == 0:
                print('Перспективная проекция')
            else:
                print('Ортогональная проекция')
        elif key == glfw.KEY_H:
            print('Свойства материала были изменены')
            current_material_index = (current_material_index + 1) % 3
        elif key == glfw.KEY_K:
            currentReflectionType = (currentReflectionType + 1) % 4
            if currentReflectionType == 0:
                print('Нет отражения')
            elif currentReflectionType == 1:
                print('Диффузное отражение')
            elif currentReflectionType == 2:
                print('Зеркальное отражение')
            elif currentReflectionType == 3:
                print('Фоновое освещение')
        elif key == glfw.KEY_A:
            gCamAng += np.radians(-10 % 360)
        elif key == glfw.KEY_U:
            toggle_light_type()
        elif key == glfw.KEY_L:
            if action == glfw.PRESS or action == glfw.REPEAT:
                # Изменение модели освещения
                if currentLightModel == 0:
                    glLightModeli(GL_LIGHT_MODEL_LOCAL_VIEWER, GL_TRUE)
                    print('Локальный наблюдатель включен')
                    currentLightModel = 1
                elif currentLightModel == 1:
                    glLightModeli(GL_LIGHT_MODEL_TWO_SIDE, GL_TRUE)
                    print('Освещение двух сторон включено')
                    currentLightModel = 2
                elif currentLightModel == 2:
                    ambientLight = [0.5, 0.5, 0.5, 1.0]
                    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, ambientLight)
                    print('Глобальный фоновый свет изменен')
                    currentLightModel = 3
                elif currentLightModel == 3:
                    glLightModeli(GL_LIGHT_MODEL_COLOR_CONTROL, GL_SEPARATE_SPECULAR_COLOR)
                    print('Отделение зеркальной составляющей цвета включено')
                    currentLightModel = 0
        elif key == glfw.KEY_D:
            gCamAng += np.radians(10 % 360)
        elif key == glfw.KEY_Z:
            if modeFlag == 0:
                glPolygonMode(GL_FRONT_AND_BACK, GL_LINE)
                modeFlag = 1
            else:
                glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)
                modeFlag = 0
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
        elif key == glfw.KEY_C:  # Изменение цвета освещения
            current_light_index = (current_light_index + 1) % 3  # Переключаемся между фоновым, диффузным и зеркальным освещением
            print(f'Изменяем цвет {light_colors[current_light_index][1]}')
        elif key == glfw.KEY_1:
            light_colors[current_light_index][0][0] = min(light_colors[current_light_index][0][0] + step, 1.0)
        elif key == glfw.KEY_2:
            light_colors[current_light_index][0][0] = max(light_colors[current_light_index][0][0] - step, 0.0)
        elif key == glfw.KEY_3:
            light_colors[current_light_index][0][1] = min(light_colors[current_light_index][0][1] + step, 1.0)
        elif key == glfw.KEY_4:
            light_colors[current_light_index][0][1] = max(light_colors[current_light_index][0][1] - step, 0.0)
        elif key == glfw.KEY_5:
            light_colors[current_light_index][0][2] = min(light_colors[current_light_index][0][2] + step, 1.0)
        elif key == glfw.KEY_6:
            light_colors[current_light_index][0][2] = max(light_colors[current_light_index][0][2] - step, 0.0)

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
