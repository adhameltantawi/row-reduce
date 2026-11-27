"""Core linear algebra solver using exact rational Gaussian / Gauss-Jordan elimination."""

from fractions import Fraction
import re

DEFAULT_VARS = ["x", "y", "z", "w", "v", "u", "t", "s", "r"]


def get_variable_names(count):
    """Return variable names for `count` unknowns."""
    if count < 1 or count > len(DEFAULT_VARS):
        raise ValueError(f"Number of variables must be between 1 and {len(DEFAULT_VARS)}.")
    return DEFAULT_VARS[:count]


def clone_matrix(matrix):
    """Return a deep copy of a 2D list."""
    return [row[:] for row in matrix]


def format_number(value):
    """Format a Fraction cleanly for display."""
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def format_parenthesized(value):
    """Wrap negative or fractional values in parentheses for formulas."""
    text = format_number(value)
    if value < 0 or value.denominator != 1:
        return f"({text})"
    return text


def format_term(coeff, var_name):
    """Format a positive coefficient * variable term."""
    if coeff == 1:
        return var_name
    return f"{format_parenthesized(coeff)}*{var_name}"


def format_row_elimination(target_row, factor, pivot_row):
    """Return a readable row operation label like R2 = R2 - 3 * R1."""
    if factor > 0:
        return f"R{target_row + 1} = R{target_row + 1} - {format_parenthesized(factor)} * R{pivot_row + 1}"
    return f"R{target_row + 1} = R{target_row + 1} + {format_parenthesized(-factor)} * R{pivot_row + 1}"


def parse_number(token):
    """Parse an integer, decimal, or fraction string into a Fraction."""
    cleaned = token.strip().replace("\u2212", "-")
    if not cleaned:
        raise ValueError("Missing numeric value.")
    if cleaned.count("/") > 1:
        raise ValueError(f"'{token}' is not a valid number.")
    try:
        if "/" in cleaned:
            num_str, den_str = cleaned.split("/")
            if not num_str or not den_str:
                raise ValueError(f"'{token}' is not a valid fraction.")
            num = Fraction(num_str)
            den = Fraction(den_str)
            if den == 0:
                raise ValueError("Division by zero is not allowed.")
            return num / den
        return Fraction(cleaned)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"'{token}' is not a valid number.") from exc


def parse_cell(text):
    """Parse a single matrix cell entry into a Fraction."""
    if text is None or text.strip() == "":
        raise ValueError("Cell cannot be empty.")
    return parse_number(text)


def _parse_side(expr, var_names):
    """Parse one side of an equation into (variable_coeffs, constant_term)."""
    terms = re.findall(r"[+-]?[^+-]+", expr)
    if not terms or "".join(terms) != expr:
        raise ValueError("Invalid '+' or '-' placement in equation.")

    coeffs = [Fraction(0)] * len(var_names)
    constant = Fraction(0)

    for raw_term in terms:
        # Case 1: pure numeric constant (e.g. 5, -3/2, +0.5)
        if not re.search(r"[a-z]", raw_term):
            constant += parse_number(raw_term)
            continue

        # Case 2: variable divided by constant (e.g. x/2, -y/3.5)
        div_match = re.fullmatch(r"([+-]?)([a-z])/([\d.]+)", raw_term)
        if div_match:
            sign, letter, denom_str = div_match.groups()
            if letter not in var_names:
                raise ValueError(f"Unknown variable '{letter}'. Allowed: {', '.join(var_names)}.")
            denom = parse_number(denom_str)
            if denom == 0:
                raise ValueError("Division by zero is not allowed.")
            coef = Fraction(1) / denom
            if sign == "-":
                coef = -coef
            coeffs[var_names.index(letter)] += coef
            continue

        # Case 3: optional coefficient followed by variable (e.g. 2x, -y, 3/4*z, 0.5w)
        var_match = re.fullmatch(r"([+-]?)([\d./]*)\*?([a-z])", raw_term)
        if var_match:
            sign, num_str, letter = var_match.groups()
            if letter not in var_names:
                raise ValueError(f"Unknown variable '{letter}'. Allowed: {', '.join(var_names)}.")
            coef = parse_number(num_str) if num_str else Fraction(1)
            if sign == "-":
                coef = -coef
            coeffs[var_names.index(letter)] += coef
            continue

        raise ValueError(f"Cannot understand term '{raw_term}'. Example: 2x, -y, or 3/4z.")

    return coeffs, constant


def parse_equation(text, num_vars):
    """
    Parse a linear equation string into an augmented matrix row [a1, ..., am, b].

    Supports variables and constants on either side of '=', fractions, decimals,
    and terms like x/2 or 0.5*y.
    """
    var_names = get_variable_names(num_vars)
    normalized = re.sub(r"\s+", "", text).replace("\u2212", "-").lower()

    if not normalized:
        raise ValueError("Equation is empty.")
    if normalized.count("=") != 1:
        raise ValueError("Equation must contain exactly one '=' sign.")

    left, right = normalized.split("=")
    if not left or not right:
        raise ValueError("Both sides of '=' must be non-empty.")

    left_coeffs, left_const = _parse_side(left, var_names)
    right_coeffs, right_const = _parse_side(right, var_names)

    # Move all variables to LHS and constants to RHS: (left_coeffs - right_coeffs) * x = right_const - left_const
    row = [l - r for l, r in zip(left_coeffs, right_coeffs)]
    row.append(right_const - left_const)
    return row


def _make_step(
    matrix,
    description,
    operation="",
    kind="info",
    col=None,
    pivot_row=None,
    target_rows=None,
    pivots=None,
):
    return {
        "matrix": clone_matrix(matrix),
        "description": description,
        "operation": operation,
        "kind": kind,
        "col": col,
        "pivot_row": pivot_row,
        "target_rows": list(target_rows) if target_rows else [],
        "pivots": list(pivots) if pivots else [],
    }


def _format_affine_expression(expr, var_names):
    """Format {None: const, col_idx: coeff} cleanly without redundant '0 +'."""
    const = expr.get(None, Fraction(0))
    free_items = [(col, coef) for col, coef in sorted(expr.items(), key=lambda kv: (-1 if kv[0] is None else kv[0])) if col is not None and coef != 0]

    parts = []
    if const != 0 or not free_items:
        parts.append(format_number(const))

    for col, coef in free_items:
        if not parts:
            parts.append(format_term(coef, var_names[col]) if coef > 0 else f"-{format_term(-coef, var_names[col])}")
        elif coef > 0:
            parts.append(f"+ {format_term(coef, var_names[col])}")
        else:
            parts.append(f"- {format_term(-coef, var_names[col])}")

    return " ".join(parts)


def analyze_solution(final_matrix, pivots, num_vars, original_matrix=None):
    """
    Determine system consistency, rank, and exact solution (unique or parametric).

    Works identically for both REF and RREF matrices.
    """
    var_names = get_variable_names(num_vars)
    rank_a = len(pivots)
    inconsistent_row = None

    for idx, row in enumerate(final_matrix):
        if all(val == 0 for val in row[:num_vars]) and row[num_vars] != 0:
            inconsistent_row = idx
            break

    rank_ab = rank_a + (1 if inconsistent_row is not None else 0)

    if inconsistent_row is not None:
        return {
            "status": "inconsistent",
            "title": "No Solution (Inconsistent System)",
            "summary": (
                f"Row {inconsistent_row + 1} reduces to 0 = {format_number(final_matrix[inconsistent_row][num_vars])}, "
                "which is a contradiction."
            ),
            "equations": [],
            "values": None,
            "free_vars": [],
            "rank_a": rank_a,
            "rank_ab": rank_ab,
            "verified": True,
        }

    pivot_cols = {c for _, c in pivots}
    free_cols = [c for c in range(num_vars) if c not in pivot_cols]

    # Build exact affine expressions for every variable using back-substitution
    expressions = {}
    for col in free_cols:
        expressions[col] = {col: Fraction(1)}

    for r, c in reversed(pivots):
        expr = {None: final_matrix[r][num_vars]}
        for j in range(c + 1, num_vars):
            coef = final_matrix[r][j]
            if coef == 0:
                continue
            sub_expr = expressions[j]
            for key, sub_val in sub_expr.items():
                expr[key] = expr.get(key, Fraction(0)) - coef * sub_val
        expressions[c] = expr

    if not free_cols:
        values = [expressions[i].get(None, Fraction(0)) for i in range(num_vars)]
        verified = _verify_assignment(original_matrix, values) if original_matrix is not None else True
        eq_lines = [f"{var_names[i]} = {format_number(values[i])}" for i in range(num_vars)]
        return {
            "status": "unique",
            "title": "Unique Solution",
            "summary": ",   ".join(eq_lines),
            "equations": eq_lines,
            "values": values,
            "free_vars": [],
            "rank_a": rank_a,
            "rank_ab": rank_ab,
            "verified": verified,
        }

    free_names = [var_names[c] for c in free_cols]
    eq_lines = []
    for i in range(num_vars):
        if i in free_cols:
            eq_lines.append(f"{var_names[i]} is free")
        else:
            eq_lines.append(f"{var_names[i]} = {_format_affine_expression(expressions[i], var_names)}")

    verified = True
    if original_matrix is not None:
        # Sanity-check two sample assignments (all free=0 and all free=1)
        for sample_val in (Fraction(0), Fraction(1)):
            sample = [
                expressions[i].get(None, Fraction(0))
                + sum(v * sample_val for k, v in expressions[i].items() if k is not None)
                for i in range(num_vars)
            ]
            if not _verify_assignment(original_matrix, sample):
                verified = False
                break

    return {
        "status": "infinite",
        "title": "Infinitely Many Solutions",
        "summary": f"Free variable(s): {', '.join(free_names)}",
        "equations": eq_lines,
        "values": None,
        "free_vars": free_names,
        "rank_a": rank_a,
        "rank_ab": rank_ab,
        "verified": verified,
    }


def _verify_assignment(matrix, values):
    """Return True if `values` satisfies every row of augmented `matrix`."""
    m = len(values)
    for row in matrix:
        lhs = sum(row[j] * values[j] for j in range(m))
        if lhs != row[m]:
            return False
    return True


def solve_linear_system(matrix, rref=True):
    """
    Perform Gaussian (REF) or Gauss-Jordan (RREF) elimination on an augmented matrix.

    Returns (steps, solution) where `steps` is a list of step dicts and `solution`
    is the structured result from `analyze_solution`.
    """
    if not matrix or not matrix[0]:
        raise ValueError("Matrix cannot be empty.")

    num_rows = len(matrix)
    num_cols = len(matrix[0])
    if num_cols < 2:
        raise ValueError("Augmented matrix must have at least 1 variable column and 1 constant column.")
    if any(len(row) != num_cols for row in matrix):
        raise ValueError("All rows in the matrix must have the same length.")

    num_vars = num_cols - 1
    var_names = get_variable_names(num_vars)
    A = [[Fraction(val) for val in row] for row in matrix]
    original = clone_matrix(A)

    steps = [
        _make_step(
            A,
            "Initial augmented matrix [A | b] built from the system.",
            kind="init",
        )
    ]

    pivots = []
    r = 0

    # Forward elimination -> REF
    for c in range(num_vars):
        if r == num_rows:
            break

        found = next((i for i in range(r, num_rows) if A[i][c] != 0), None)
        if found is None:
            steps.append(
                _make_step(
                    A,
                    f"Column {c + 1} ({var_names[c]}) has only zeros from row {r + 1} downward; skip.",
                    kind="skip",
                    col=c,
                    pivots=pivots,
                )
            )
            continue

        if found != r:
            A[r], A[found] = A[found], A[r]
            steps.append(
                _make_step(
                    A,
                    f"Swap R{r + 1} and R{found + 1} to place a nonzero pivot in row {r + 1}.",
                    operation=f"R{r + 1} <-> R{found + 1}",
                    kind="swap",
                    col=c,
                    pivot_row=r,
                    target_rows=[found],
                    pivots=pivots,
                )
            )

        pivot = A[r][c]
        if pivot != 1:
            A[r] = [val / pivot for val in A[r]]
            steps.append(
                _make_step(
                    A,
                    f"Scale row {r + 1} by 1/{format_parenthesized(pivot)} so the leading pivot becomes 1.",
                    operation=f"R{r + 1} = R{r + 1} / {format_parenthesized(pivot)}",
                    kind="scale",
                    col=c,
                    pivot_row=r,
                    pivots=pivots + [(r, c)],
                )
            )
        else:
            steps.append(
                _make_step(
                    A,
                    f"Pivot at (R{r + 1}, {var_names[c]}) is already 1.",
                    kind="pivot",
                    col=c,
                    pivot_row=r,
                    pivots=pivots + [(r, c)],
                )
            )

        for i in range(r + 1, num_rows):
            factor = A[i][c]
            if factor != 0:
                A[i] = [a - factor * b for a, b in zip(A[i], A[r])]
                steps.append(
                    _make_step(
                        A,
                        f"Eliminate entry below pivot in row {i + 1}.",
                        operation=format_row_elimination(i, factor, r),
                        kind="eliminate",
                        col=c,
                        pivot_row=r,
                        target_rows=[i],
                        pivots=pivots + [(r, c)],
                    )
                )

        pivots.append((r, c))
        r += 1

    # Backward elimination -> RREF
    if rref:
        for pr, pc in reversed(pivots):
            for i in range(pr):
                factor = A[i][pc]
                if factor != 0:
                    A[i] = [a - factor * b for a, b in zip(A[i], A[pr])]
                    steps.append(
                        _make_step(
                            A,
                            f"Eliminate entry above pivot in row {i + 1}.",
                            operation=format_row_elimination(i, factor, pr),
                            kind="eliminate",
                            col=pc,
                            pivot_row=pr,
                            target_rows=[i],
                            pivots=pivots,
                        )
                    )

    solution = analyze_solution(A, pivots, num_vars, original_matrix=original)
    form_label = "RREF" if rref else "REF"
    steps.append(
        _make_step(
            A,
            f"Finished reduction to {form_label}. {solution['title']}.",
            kind="done",
            pivots=pivots,
        )
    )
    return steps, solution
