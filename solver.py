# solver.py
from ortools.sat.python import cp_model

def solve_kenken(size, cages, values):
    model = cp_model.CpModel()

    # Variables
    grid = {}
    for r in range(size):
        for c in range(size):
            grid[r, c] = model.NewIntVar(1, size, f"cell_{r}_{c}")

    # Filas y columnas: todos distintos
    for r in range(size):
        model.AddAllDifferent([grid[r, c] for c in range(size)])
    for c in range(size):
        model.AddAllDifferent([grid[r, c] for r in range(size)])

    # Cages
    for cage in cages:
        cells = [grid[p["r"], p["c"]] for p in cage["cells"]]
        target = int(cage["target"])
        op = cage["op"]

        if op == "+":
            model.Add(sum(cells) == target)

        elif op == "×":
            # producto == target
            # Para CP-SAT: usamos una variable producto y AddMultiplicationEquality
            prod = model.NewIntVar(1, max(1, size ** len(cells)), f"prod_{id(cage)}")
            model.AddMultiplicationEquality(prod, cells)
            model.Add(prod == target)

        elif op == "=":
            # 1 celda
            model.Add(cells[0] == target)

        elif op == "-":
            # Debe ser exactamente 2 celdas
            assert len(cells) == 2, "Resta solo permite 2 celdas"
            a, b = cells
            # |a - b| == target
            diff = model.NewIntVar(0, size - 1, f"diff_{id(cage)}")
            model.AddAbsEquality(diff, a - b)
            model.Add(diff == target)

        elif op == "÷":
            # Debe ser exactamente 2 celdas
            assert len(cells) == 2, "División solo permite 2 celdas"
            a, b = cells
            # a = b * target  OR  b = a * target
            tconst = model.NewConstant(target)
            b1 = model.NewBoolVar(f"d1_{id(cage)}")
            b2 = model.NewBoolVar(f"d2_{id(cage)}")

            # a == b * target
            ax = model.NewIntVar(1, size * target, f"ax_{id(cage)}")
            model.AddMultiplicationEquality(ax, [b, tconst])
            model.Add(a == ax).OnlyEnforceIf(b1)

            # b == a * target
            bx = model.NewIntVar(1, size * target, f"bx_{id(cage)}")
            model.AddMultiplicationEquality(bx, [a, tconst])
            model.Add(b == bx).OnlyEnforceIf(b2)

            model.AddBoolOr([b1, b2])
            # (puedes añadir exclusividad si quieres)
            # model.Add(b1 + b2 == 1)

        else:
            raise ValueError(f"Operación no soportada: {op}")

    # Prefills
    for r in range(size):
        for c in range(size):
            if values and values[r][c] != 0:
                model.Add(grid[r, c] == values[r][c])

    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return [[solver.Value(grid[r, c]) for c in range(size)] for r in range(size)]
    return None
