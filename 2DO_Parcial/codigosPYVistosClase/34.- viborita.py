import pygame
import random
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from collections import deque

# Inicializar Pygame
pygame.init()


# Constantes de configuración
BLOCK_SIZE = 50
SPEED = 7500000  # Velocidad de los fotogramas (a mayor número, más rápido entrena)
MAX_MEMORY = 100_000
BATCH_SIZE = 1000
LR = 0.001


class SnakeGameAI:
    def __init__(self, w=640, h=480):
        self.w = w
        self.h = h
        self.display = pygame.display.set_mode((self.w, self.h))
        pygame.display.set_caption('Snake AI - Aprendiendo...')
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont('arial', 25)
        self.reset()

    def reset(self):
        self.direction = 1  # 1: Derecha, 2: Abajo, 3: Izquierda, 4: Arriba
        self.head = {'x': self.w / 2, 'y': self.h / 2}
        self.snake = [self.head,
                      {'x': self.head['x'] - BLOCK_SIZE, 'y': self.head['y']},
                      {'x': self.head['x'] - (2 * BLOCK_SIZE), 'y': self.head['y']}]
        self.score = 0
        self.food = None
        self._place_food()
        self.frame_iteration = 0

    def _place_food(self):
        x = random.randint(0, (self.w - BLOCK_SIZE) // BLOCK_SIZE) * BLOCK_SIZE
        y = random.randint(0, (self.h - BLOCK_SIZE) // BLOCK_SIZE) * BLOCK_SIZE
        self.food = {'x': x, 'y': y}
        if self.food in self.snake:
            self._place_food()

    def play_step(self, action):
        self.frame_iteration += 1
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                quit()

        # 1. Mover
        self._move(action)
        self.snake.insert(0, self.head)

        # 2. Comprobar si el juego terminó
        reward = 0
        game_over = False
        if self.is_collision() or self.frame_iteration > 100 * len(self.snake):
            game_over = True
            reward = -10
            return reward, game_over, self.score

        # 3. Comer comida o seguir moviéndose
        if self.head['x'] == self.food['x'] and self.head['y'] == self.food['y']:
            self.score += 1
            reward = 10
            self._place_food()
        else:
            self.snake.pop()

        # 4. Actualizar interfaz visual y reloj
        self._update_ui()
        self.clock.tick(SPEED)

        return reward, game_over, self.score

    def is_collision(self, pt=None):
        if pt is None:
            pt = self.head
        # Choca con las paredes
        if pt['x'] > self.w - BLOCK_SIZE or pt['x'] < 0 or pt['y'] > self.h - BLOCK_SIZE or pt['y'] < 0:
            return True
        # Choca consigo misma
        if pt in self.snake[1:]:
            return True
        return False

    def _update_ui(self):
        self.display.fill((0, 0, 0))
        for pt in self.snake:
            pygame.draw.rect(self.display, (0, 255, 0), pygame.Rect(pt['x'], pt['y'], BLOCK_SIZE, BLOCK_SIZE))
            pygame.draw.rect(self.display, (0, 100, 0), pygame.Rect(pt['x'] + 4, pt['y'] + 4, 12, 12))
        pygame.draw.rect(self.display, (255, 0, 0), pygame.Rect(self.food['x'], self.food['y'], BLOCK_SIZE, BLOCK_SIZE))
        text = self.font.render(f"Puntuación: {self.score}", True, (255, 255, 255))
        self.display.blit(text, [0, 0])
        pygame.display.flip()

    def _move(self, action):
        # [recto, derecha, izquierda]
        clock_wise = [1, 2, 3, 4]  # Derecha, Abajo, Izquierda, Arriba
        idx = clock_wise.index(self.direction)

        if np.array_equal(action, [1, 0, 0]):
            new_dir = clock_wise[idx]  # Sin cambio
        elif np.array_equal(action, [0, 1, 0]):
            next_idx = (idx + 1) % 4
            new_dir = clock_wise[next_idx]  # Giro a la derecha
        else:  # [0, 0, 1]
            next_idx = (idx - 1) % 4
            new_dir = clock_wise[next_idx]  # Giro a la izquierda

        self.direction = new_dir

        x = self.head['x']
        y = self.head['y']
        if self.direction == 1:
            x += BLOCK_SIZE
        elif self.direction == 2:
            y += BLOCK_SIZE
        elif self.direction == 3:
            x -= BLOCK_SIZE
        elif self.direction == 4:
            y -= BLOCK_SIZE

        self.head = {'x': x, 'y': y}


# Red Neuronal para DQN
class Linear_QNet(nn.Module):
    def __init__(self, input_size, hidden_size, output_size):
        super().__init__()
        self.linear1 = nn.Linear(input_size, hidden_size)
        self.linear2 = nn.Linear(hidden_size, output_size)

    def forward(self, x):
        x = torch.relu(self.linear1(x))
        x = self.linear2(x)
        return x

    def save(self, file_name='model.pth'):
        torch.save(self.state_dict(), file_name)


class QTrainer:
    def __init__(self, model, lr, gamma):
        self.lr = lr
        self.gamma = gamma
        self.model = model
        self.optimizer = optim.Adam(model.parameters(), lr=self.lr)
        self.criterion = nn.MSELoss()

    def train_step(self, state, action, reward, next_state, done):
        state = torch.tensor(np.array(state), dtype=torch.float)
        next_state = torch.tensor(np.array(next_state), dtype=torch.float)
        action = torch.tensor(np.array(action), dtype=torch.long)
        reward = torch.tensor(np.array(reward), dtype=torch.float)

        if len(state.shape) == 1:
            state = torch.unsqueeze(state, 0)
            next_state = torch.unsqueeze(next_state, 0)
            action = torch.unsqueeze(action, 0)
            reward = torch.unsqueeze(reward, 0)
            done = (done,)

        # 1. Predicción Q con el modelo actual
        pred = self.model(state)

        target = pred.clone()
        for idx in range(len(done)):
            Q_new = reward[idx]
            if not done[idx]:
                Q_new = reward[idx] + self.gamma * torch.max(self.model(next_state[idx]))

            target[idx][torch.argmax(action[idx]).item()] = Q_new

        self.optimizer.zero_grad()
        loss = self.criterion(target, pred)
        loss.backward()

        self.optimizer.step()


class Agent:
    def __init__(self):
        self.n_games = 0
        self.epsilon = 0  # Aleatoriedad
        self.gamma = 0.9  # Tasa de descuento
        self.memory = deque(maxlen=MAX_MEMORY)
        self.model = Linear_QNet(11, 256, 3)
        self.trainer = QTrainer(self.model, lr=LR, gamma=self.gamma)

    def get_state(self, game):
        head = game.snake[0]
        point_l = {'x': head['x'] - BLOCK_SIZE, 'y': head['y']}
        point_r = {'x': head['x'] + BLOCK_SIZE, 'y': head['y']}
        point_u = {'x': head['x'], 'y': head['y'] - BLOCK_SIZE}
        point_d = {'x': head['x'], 'y': head['y'] + BLOCK_SIZE}

        dir_l = game.direction == 3
        dir_r = game.direction == 1
        dir_u = game.direction == 4
        dir_d = game.direction == 2

        state = [
            # Peligro recto
            (dir_r and game.is_collision(point_r)) or
            (dir_l and game.is_collision(point_l)) or
            (dir_u and game.is_collision(point_u)) or
            (dir_d and game.is_collision(point_d)),

            # Peligro a la derecha
            (dir_u and game.is_collision(point_r)) or
            (dir_d and game.is_collision(point_l)) or
            (dir_l and game.is_collision(point_u)) or
            (dir_r and game.is_collision(point_d)),

            # Peligro a la izquierda
            (dir_d and game.is_collision(point_r)) or
            (dir_u and game.is_collision(point_l)) or
            (dir_r and game.is_collision(point_u)) or
            (dir_l and game.is_collision(point_d)),

            # Dirección de movimiento
            dir_l,
            dir_r,
            dir_u,
            dir_d,

            # Ubicación de la comida
            game.food['x'] < head['x'],  # Comida a la izquierda
            game.food['x'] > head['x'],  # Comida a la derecha
            game.food['y'] < head['y'],  # Comida arriba
            game.food['y'] > head['y']  # Comida abajo
        ]

        return np.array(state, dtype=int)

    def remember(self, state, action, reward, next_state, done):
        self.memory.append((state, action, reward, next_state, done))

    def train_long_memory(self):
        if len(self.memory) > BATCH_SIZE:
            mini_sample = random.sample(self.memory, BATCH_SIZE)
        else:
            mini_sample = self.memory

        states, actions, rewards, next_states, dones = zip(*mini_sample)
        self.trainer.train_step(states, actions, rewards, next_states, dones)

    def train_short_memory(self, state, action, reward, next_state, done):
        self.trainer.train_step(state, action, reward, next_state, done)

    def get_action(self, state):
        # Movimiento aleatorio vs decisión de la red neuronal (Exploración / Explotación)
        self.epsilon = 80 - self.n_games
        final_action = [0, 0, 0]
        if random.randint(0, 200) < self.epsilon:
            move = random.randint(0, 2)
            final_action[move] = 1
        else:
            state0 = torch.tensor(state, dtype=torch.float)
            prediction = self.model(state0)
            move = torch.argmax(prediction).item()
            final_action[move] = 1

        return final_action


# Bucle Principal de Entrenamiento
def train():
    plot_scores = []
    plot_mean_scores = []
    total_score = 0
    record = 0
    agent = Agent()
    game = SnakeGameAI()

    while True:
        # 1. Obtener estado actual
        state_old = agent.get_state(game)

        # 2. Obtener acción basada en el estado
        final_action = agent.get_action(state_old)

        # 3. Realizar movimiento y obtener nuevo estado
        reward, done, score = game.play_step(final_action)
        state_new = agent.get_state(game)

        # 4. Entrenar la memoria a corto plazo (un solo paso)
        agent.train_short_memory(state_old, final_action, reward, state_new, done)

        # 5. Guardar en memoria general
        agent.remember(state_old, final_action, reward, state_new, done)

        if done:
            # Entrenar memoria a largo plazo (Experiencia pasada) cuando la serpiente muere
            game.reset()
            agent.n_games += 1
            agent.train_long_memory()

            if score > record:
                record = score
                agent.model.save()

            print(f'Juego: {agent.n_games} | Puntuación: {score} | Récord: {record}')


if __name__ == '__main__':
    train()