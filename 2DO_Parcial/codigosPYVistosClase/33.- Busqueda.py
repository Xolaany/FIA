from collections import deque
from matplotlib import pyplot as plt
import numpy as np

# 1. Matriz sintética (0: Obstáculos, 1: Espacio libre)
grid = np.array([
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
    [1, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1],
    [1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 0],
    [0, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0],
    [1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 0],
    [1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 1],
    [1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 0],
    [1, 1, 1, 0, 1, 1, 1, 1, 0, 1, 0],
])

start = (0, 0)
goal = (6, 9)

# Activar el modo interactivo de Matplotlib para la animación
plt.ion()
fig, ax = plt.subplots(figsize=(6, 6))


def bfs_animated(grid_map, start, goal):
  rows, cols = grid_map.shape
  queue = deque([start])
  visited = np.zeros((rows, cols), dtype=bool)
  visited[start] = True
  parent = {start: None}

  directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
  found = False

  # Crear la imagen visual base en RGB
  img_vis = np.stack(
      (grid_map * 255, grid_map * 255, grid_map * 255), axis=-1
  ).astype(np.uint8)

  im_plot = ax.imshow(img_vis, interpolation='nearest')
  ax.set_title('BFS: Expandiendo nodos en tiempo real...')
  plt.draw()

  while queue:
    current = queue.popleft()

    # Pintar nodos visitados (Gris claro) conforme avanza la exploración
    if current != start and current != goal:
      img_vis[current] = [200, 200, 200]

    if current == goal:
      found = True
      break

    for dr, dc in directions:
      neighbor = (current[0] + dr, current[1] + dc)
      if (
          0 <= neighbor[0] < rows
          and 0 <= neighbor[1] < cols
          and grid_map[neighbor] == 1
          and not visited[neighbor]
      ):
        visited[neighbor] = True
        parent[neighbor] = current
        queue.append(neighbor)
        if neighbor != goal:
          img_vis[neighbor] = [220, 220, 250]  # Azul muy claro (en proceso)

    # Actualizar la visualización dinámicamente en cada iteración
    im_plot.set_data(img_vis)
    plt.pause(
        0.01
    )  # Controla la velocidad de la animación (bájaslo o súbelo si quieres)

  # Reconstruir y animar el camino final si se encontró
  if found:
    curr = goal
    path = []
    while curr is not None:
      path.append(curr)
      curr = parent[curr]
    path.reverse()

    # Pintar la ruta final de color azul intenso
    for r, c in path:
      if (r, c) != start and (r, c) != goal:
        img_vis[r, c] = [0, 0, 255]
      im_plot.set_data(img_vis)
      plt.pause(0.01)

  # Marcar Inicio (Verde) y Meta (Rojo) fijos al terminar
  img_vis[start] = [0, 255, 0]
  img_vis[goal] = [255, 0, 0]
  im_plot.set_data(img_vis)
  ax.set_title(
      '¡Ruta Encontrada con Éxito!' if found else 'Meta no alcanzada'
  )
  plt.ioff()  # Desactivar modo interactivo al terminar
  plt.show()


# Ejecutar la animación
bfs_animated(grid, start, goal)
