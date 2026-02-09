"""
Módulo de lógica do Sudoku: geração, validação e resolução.
"""

import random
from copy import deepcopy
from typing import Optional


def is_valid(board: list[list[int]], row: int, col: int, num: int) -> bool:
    """Verifica se é válido colocar `num` na posição (row, col)."""
    # Verifica linha
    if num in board[row]:
        return False
    # Verifica coluna
    if num in [board[r][col] for r in range(9)]:
        return False
    # Verifica caixa 3x3
    box_r, box_c = 3 * (row // 3), 3 * (col // 3)
    for r in range(box_r, box_r + 3):
        for c in range(box_c, box_c + 3):
            if board[r][c] == num:
                return False
    return True


def find_empty(board: list[list[int]]) -> Optional[tuple[int, int]]:
    """Retorna a primeira célula vazia (0) ou None."""
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                return (r, c)
    return None


def solve(board: list[list[int]]) -> bool:
    """Resolve o tabuleiro in-place com backtracking. Retorna True se houver solução."""
    pos = find_empty(board)
    if pos is None:
        return True
    row, col = pos
    for num in range(1, 10):
        if is_valid(board, row, col, num):
            board[row][col] = num
            if solve(board):
                return True
            board[row][col] = 0
    return False


def generate_full_board() -> list[list[int]]:
    """Gera um tabuleiro 9x9 completo e válido (preenchido)."""
    board = [[0] * 9 for _ in range(9)]
    _fill_diagonal_boxes(board)
    solve(board)
    return board


def _fill_diagonal_boxes(board: list[list[int]]) -> None:
    """Preenche as 3 caixas diagonais 3x3 (garante base válida para o solver)."""
    for box in range(0, 9, 3):
        nums = list(range(1, 10))
        random.shuffle(nums)
        for i in range(3):
            for j in range(3):
                board[box + i][box + j] = nums[i * 3 + j]


# Dificuldades ao estilo Sudoku.com: Fácil, Média, Difícil, Especialista, Mestra, Génio
DIFFICULTY_CELLS = {
    "fácil": 40,
    "média": 44,
    "difícil": 48,
    "especialista": 52,
    "mestra": 55,
    "génio": 58,
}


def create_puzzle(full_board: list[list[int]], difficulty: str = "média") -> list[list[int]]:
    """
    Cria um puzzle removendo células do tabuleiro completo.
    difficulty: 'fácil', 'média', 'difícil', 'especialista', 'mestra', 'génio'
    """
    puzzle = deepcopy(full_board)
    cells = [(r, c) for r in range(9) for c in range(9)]
    random.shuffle(cells)

    n_remove = DIFFICULTY_CELLS.get(difficulty.lower(), 48)
    removed = 0
    for r, c in cells:
        if removed >= n_remove:
            break
        old = puzzle[r][c]
        puzzle[r][c] = 0
        if _has_unique_solution(deepcopy(puzzle)):
            removed += 1
        else:
            puzzle[r][c] = old
    return puzzle


def _has_unique_solution(board: list[list[int]]) -> bool:
    """Verifica se o tabuleiro tem exatamente uma solução (contando soluções)."""
    count = [0]

    def count_solutions(b: list[list[int]]) -> bool:
        pos = find_empty(b)
        if pos is None:
            count[0] += 1
            return count[0] > 1
        row, col = pos
        for num in range(1, 10):
            if count[0] > 1:
                return True
            if is_valid(b, row, col, num):
                b[row][col] = num
                if count_solutions(b):
                    return True
                b[row][col] = 0
        return False

    count_solutions(board)
    return count[0] == 1


def check_board(current: list[list[int]], solution: list[list[int]]) -> tuple[bool, list[tuple[int, int]]]:
    """
    Compara o tabuleiro atual com a solução.
    Retorna (tudo_correto, lista de (row,col) com erros).
    """
    errors = []
    for r in range(9):
        for c in range(9):
            if current[r][c] != 0 and current[r][c] != solution[r][c]:
                errors.append((r, c))
    return (len(errors) == 0, errors)


def is_complete(board: list[list[int]]) -> bool:
    """Verifica se não há mais células vazias."""
    return find_empty(board) is None


def get_empty_cells(board: list[list[int]]) -> list[tuple[int, int]]:
    """Retorna lista de (row, col) de células vazias."""
    return [(r, c) for r in range(9) for c in range(9) if board[r][c] == 0]


def get_hint_cell(
    current: list[list[int]], solution: list[list[int]]
) -> Optional[tuple[int, int, int]]:
    """
    Retorna uma célula vazia e o valor correto para dica: (row, col, value)
    ou None se não houver células vazias.
    """
    empty = get_empty_cells(current)
    if not empty:
        return None
    r, c = random.choice(empty)
    return (r, c, solution[r][c])
