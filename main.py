# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Tuple
import random

from solver import solve_kenken

app = FastAPI()

# CORS para Angular
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200", "http://127.0.0.1:4200", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----- Modelos -----
class Pos(BaseModel):
    r: int
    c: int

class Cage(BaseModel):
    id: str
    target: int
    op: str              # '+', '-', '×', '÷', '='
    cells: List[Pos]

class BoardState(BaseModel):
    size: int
    values: List[List[int]]
    cages: List[Cage]


# ----- Helpers -----
def latin_square(n: int) -> List[List[int]]:
    # Solución base: (r+c) mod n + 1
    return [[(r + c) % n + 1 for c in range(n)] for r in range(n)]

def neighbors4(r: int, c: int, n: int):
    for dr, dc in ((-1,0), (1,0), (0,-1), (0,1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < n and 0 <= nc < n:
            yield nr, nc

def build_random_cages_from_solution(sol: List[List[int]]) -> List[dict]:
    n = len(sol)
    unused = {(r, c) for r in range(n) for c in range(n)}
    cages: List[dict] = []
    cage_id = 1

    while unused:
        r, c = random.choice(tuple(unused))
        unused.remove((r, c))
        cells: List[Tuple[int, int]] = [(r, c)]

        # tamaño objetivo 1..3, pero adecuamos si no hay espacio
        want = random.randint(1, 3)
        frontier = set(neighbors4(r, c, n)) & unused
        while len(cells) < want and frontier:
            nr, nc = random.choice(tuple(frontier))
            frontier.remove((nr, nc))
            if (nr, nc) in unused:
                unused.remove((nr, nc))
                cells.append((nr, nc))
                for v in neighbors4(nr, nc, n):
                    if v in unused:
                        frontier.add(v)

        # Decide operación según tamaño y valores reales de la solución
        vals = [sol[rr][cc] for rr, cc in cells]
        if len(cells) == 1:
            op = "="
            target = vals[0]
        elif len(cells) == 2:
            a, b = vals
            # Intentar ÷ si es exacta, si no intentar -, si no fallback a +
            if max(a, b) % min(a, b) == 0 and random.random() < 0.5:
                op = "÷"
                target = max(a, b) // min(a, b)
            elif random.random() < 0.5:
                op = "-"
                target = abs(a - b)
            else:
                # a veces suma, a veces multiplicación
                if random.random() < 0.6:
                    op = "+"
                    target = a + b
                else:
                    op = "×"
                    target = a * b
        else:
            # Para 3+ celdas solo + o ×
            if random.random() < 0.7:
                op = "+"
                target = sum(vals)
            else:
                op = "×"
                prod = 1
                for v in vals:
                    prod *= v
                target = prod

        cages.append({
            "id": f"C{cage_id}",
            "target": int(target),
            "op": op,
            "cells": [{"r": rr, "c": cc} for rr, cc in cells]
        })
        cage_id += 1

    return cages


# ----- Endpoints -----
@app.get("/random/{size}")
def random_cages(size: int):
    """Genera cages contiguos y targets consistentes con una solución latina (siempre resoluble)."""
    sol = latin_square(size)
    cages = build_random_cages_from_solution(sol)
    return cages

@app.post("/solve")
def solve(board: BoardState):
    solution = solve_kenken(
        board.size,
        [c.dict() for c in board.cages],
        board.values
    )
    return {"solution": solution}

@app.post("/validate")
def validate(board: BoardState):
    # TODO: validar filas/columnas/cages
    return {"valid": True, "conflicts": []}
