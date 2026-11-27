# RowReduce — Linear System Solver

A clean desktop application built with **Python** and **PyQt5** to solve systems of linear equations step by step using **Gaussian Elimination (REF)** and **Gauss-Jordan Elimination (RREF)** with exact rational (`Fraction`) arithmetic.

## Features

- **Step-by-step visualization**: Inspect every row swap, row scaling, and elimination step with highlighted pivot rows, modified rows, and active columns.
- **Exact fraction arithmetic**: Uses Python's `fractions.Fraction` so there are zero floating-point rounding errors.
- **Two input modes**:
  - **Equations**: Type linear equations naturally (e.g. `2x + y - z = 8`, `x/2 + 0.5y = 3`, or terms on either side like `2x = 5 - 3y`).
  - **Matrix `[A | b]`**: Enter coefficients directly in an augmented matrix grid.
- **REF & RREF support**: Toggle between Row Echelon Form and Reduced Row Echelon Form.
- **Complete solution analysis**: Reports unique solutions, parametric equations for infinitely many solutions (in both REF and RREF), or inconsistency, along with `rank(A)`, `rank([A|b])`, and automatic solution verification.
- **Built-in presets & timeline**: Jump directly to any step from the step history panel or navigate with the **Left / Right** arrow keys.

## Project Structure

- `main.py` — PyQt5 graphical user interface and custom matrix renderer.
- `solver.py` — Equation/matrix parsing, REF/RREF elimination engine, parametric back-substitution, and solution verification.
- `test_solver.py` — Unit tests for parsing, elimination, and edge cases.
- `project_guide.html` — Visual Arabic guide explaining the codebase, functions, and program flow step by step.
- `requirements.txt` — Python package dependencies.

## Getting Started

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Run the application:

   ```bash
   python main.py
   ```

3. Run the unit tests:

   ```bash
   python -m unittest -v test_solver.py
   ```
