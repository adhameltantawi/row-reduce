"""Core linear algebra solver using exact rational Gaussian / Gauss-Jordan elimination."""

from fractions import Fraction
import re

DEFAULT_VARS = ["x", "y", "z", "w", "v", "u", "t", "s", "r"]


def get_variable_names(count):
    """Return the ordered list of variable names (x, y, z, ...) for `count` unknowns."""
    if count < 1 or count > len(DEFAULT_VARS):
        raise ValueError(f"Number of variables must be between 1 and {len(DEFAULT_VARS)}.")
    return DEFAULT_VARS[:count]


def clone_matrix(matrix):
    """Create a deep copy of a 2D matrix so step snapshots never share row references."""
    return [row[:] for row in matrix]


def format_number(value):
    """Convert a Fraction into a clean string ('3' for whole numbers, '3/2' for fractions)."""
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def format_parenthesized(value):
    """Wrap negative or fractional numbers in parentheses for readable operation labels."""
    text = format_number(value)
    if value < 0 or value.denominator != 1:
        return f"({text})"
    return text


def format_term(coeff, var_name):
    """Format a positive coefficient multiplied by a variable (omitting '1*' when coeff == 1)."""
    if coeff == 1:
        return var_name
    return f"{format_parenthesized(coeff)}*{var_name}"


def format_row_elimination(target_row, factor, pivot_row):
    """Build a human-readable row operation string such as 'R2 = R2 - 3 * R1'."""
    if factor > 0:
        return f"R{target_row + 1} = R{target_row + 1} - {format_parenthesized(factor)} * R{pivot_row + 1}"
    return f"R{target_row + 1} = R{target_row + 1} + {format_parenthesized(-factor)} * R{pivot_row + 1}"


def parse_number(token):
    """Parse an integer, decimal, or fraction string into an exact Fraction."""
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
    """Validate and parse a single matrix grid cell string into a Fraction."""
    if text is None or text.strip() == "":
        raise ValueError("Cell cannot be empty.")
    return parse_number(text)


def parse_equation_side(expr, var_names):
    """Parse one side of a linear equation into (variable_coefficients, constant_sum)."""
    terms = re.findall(r"[+-]?[^+-]+", expr)
    if not terms or "".join(terms) != expr:
        raise ValueError("Invalid '+' or '-' placement in equation.")

    coeffs = [Fraction(0)] * len(var_names)
    constant = Fraction(0)

    for raw_term in terms:
        if not re.search(r"[a-z]", raw_term):
            constant += parse_number(raw_term)
            continue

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
    """Parse a full equation string into an augmented matrix row [a1, ..., am, b]."""
    var_names = get_variable_names(num_vars)
    normalized = re.sub(r"\s+", "", text).replace("\u2212", "-").lower()

    if not normalized:
        raise ValueError("Equation is empty.")
    if normalized.count("=") != 1:
        raise ValueError("Equation must contain exactly one '=' sign.")

    left, right = normalized.split("=")
    if not left or not right:
        raise ValueError("Both sides of '=' must be non-empty.")

    left_coeffs, left_const = parse_equation_side(left, var_names)
    right_coeffs, right_const = parse_equation_side(right, var_names)

    # Move variable terms to LHS and constant terms to RHS
    row = [l - r for l, r in zip(left_coeffs, right_coeffs)]
    row.append(right_const - left_const)
    return row


def create_step(
    matrix,
    description,
    operation="",
    kind="info",
    col=None,
    pivot_row=None,
    target_rows=None,
    pivots=None,
):
    """Package a single elimination step snapshot with its description and UI highlight metadata."""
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


def validate_augmented_matrix(matrix):
    """Ensure the augmented matrix is non-empty, rectangular, and has at least one variable column."""
    if not matrix or not matrix[0]:
        raise ValueError("Matrix cannot be empty.")

    num_cols = len(matrix[0])
    if num_cols < 2:
        raise ValueError("Augmented matrix must have at least 1 variable column and 1 constant column.")
    if any(len(row) != num_cols for row in matrix):
        raise ValueError("All rows in the matrix must have the same length.")


def find_pivot_row(matrix, start_row, col):
    """Find the first row at or below `start_row` with a nonzero entry in `col`, or return None."""
    for row_idx in range(start_row, len(matrix)):
        if matrix[row_idx][col] != 0:
            return row_idx
    return None


def swap_rows(matrix, row_a, row_b):
    """Swap two rows of the matrix in place."""
    matrix[row_a], matrix[row_b] = matrix[row_b], matrix[row_a]


def normalize_pivot_row(matrix, row_idx, col):
    """Divide `row_idx` by its pivot entry at `col` so the pivot becomes 1, returning the old pivot."""
    pivot = matrix[row_idx][col]
    if pivot != 1:
        matrix[row_idx] = [val / pivot for val in matrix[row_idx]]
    return pivot


def eliminate_entry(matrix, target_row, pivot_row, col):
    """Zero out `matrix[target_row][col]` using `pivot_row` (whose pivot is 1) and return the factor."""
    factor = matrix[target_row][col]
    if factor != 0:
        matrix[target_row] = [a - factor * b for a, b in zip(matrix[target_row], matrix[pivot_row])]
    return factor


def forward_elimination(matrix, var_names, steps):
    """Run forward elimination to reach Row Echelon Form (REF) and return the list of pivot positions."""
    num_rows = len(matrix)
    num_vars = len(var_names)
    pivots = []
    pivot_row = 0

    for col in range(num_vars):
        if pivot_row == num_rows:
            break

        found_row = find_pivot_row(matrix, pivot_row, col)
        if found_row is None:
            steps.append(
                create_step(
                    matrix,
                    f"Column {col + 1} ({var_names[col]}) has only zeros from row {pivot_row + 1} downward; skip.",
                    kind="skip",
                    col=col,
                    pivots=pivots,
                )
            )
            continue

        if found_row != pivot_row:
            swap_rows(matrix, pivot_row, found_row)
            steps.append(
                create_step(
                    matrix,
                    f"Swap R{pivot_row + 1} and R{found_row + 1} to place a nonzero pivot in row {pivot_row + 1}.",
                    operation=f"R{pivot_row + 1} <-> R{found_row + 1}",
                    kind="swap",
                    col=col,
                    pivot_row=pivot_row,
                    target_rows=[found_row],
                    pivots=pivots,
                )
            )

        old_pivot = normalize_pivot_row(matrix, pivot_row, col)
        active_pivots = pivots + [(pivot_row, col)]
        if old_pivot != 1:
            steps.append(
                create_step(
                    matrix,
                    f"Scale row {pivot_row + 1} by 1/{format_parenthesized(old_pivot)} so the leading pivot becomes 1.",
                    operation=f"R{pivot_row + 1} = R{pivot_row + 1} / {format_parenthesized(old_pivot)}",
                    kind="scale",
                    col=col,
                    pivot_row=pivot_row,
                    pivots=active_pivots,
                )
            )
        else:
            steps.append(
                create_step(
                    matrix,
                    f"Pivot at (R{pivot_row + 1}, {var_names[col]}) is already 1.",
                    kind="pivot",
                    col=col,
                    pivot_row=pivot_row,
                    pivots=active_pivots,
                )
            )

        for target_row in range(pivot_row + 1, num_rows):
            factor = eliminate_entry(matrix, target_row, pivot_row, col)
            if factor != 0:
                steps.append(
                    create_step(
                        matrix,
                        f"Eliminate entry below pivot in row {target_row + 1}.",
                        operation=format_row_elimination(target_row, factor, pivot_row),
                        kind="eliminate",
                        col=col,
                        pivot_row=pivot_row,
                        target_rows=[target_row],
                        pivots=active_pivots,
                    )
                )

        pivots = active_pivots
        pivot_row += 1

    return pivots


def backward_elimination(matrix, pivots, steps):
    """Clear all nonzero entries above every pivot to reach Reduced Row Echelon Form (RREF)."""
    for pivot_row, pivot_col in reversed(pivots):
        for target_row in range(pivot_row):
            factor = eliminate_entry(matrix, target_row, pivot_row, pivot_col)
            if factor != 0:
                steps.append(
                    create_step(
                        matrix,
                        f"Eliminate entry above pivot in row {target_row + 1}.",
                        operation=format_row_elimination(target_row, factor, pivot_row),
                        kind="eliminate",
                        col=pivot_col,
                        pivot_row=pivot_row,
                        target_rows=[target_row],
                        pivots=pivots,
                    )
                )


def find_inconsistent_row(matrix, num_vars):
    """Return the index of the first contradictory row (0 = nonzero), or None if consistent."""
    for idx, row in enumerate(matrix):
        if all(val == 0 for val in row[:num_vars]) and row[num_vars] != 0:
            return idx
    return None


def build_parametric_expressions(matrix, pivots, num_vars):
    """Compute exact affine expressions {None: const, free_col: coeff} for every variable via back-substitution."""
    pivot_cols = {col for _, col in pivots}
    free_cols = [col for col in range(num_vars) if col not in pivot_cols]

    expressions = {col: {col: Fraction(1)} for col in free_cols}
    for row_idx, col_idx in reversed(pivots):
        expr = {None: matrix[row_idx][num_vars]}
        for j in range(col_idx + 1, num_vars):
            coef = matrix[row_idx][j]
            if coef == 0:
                continue
            for key, sub_val in expressions[j].items():
                expr[key] = expr.get(key, Fraction(0)) - coef * sub_val
        expressions[col_idx] = expr

    return expressions, free_cols


def format_affine_expression(expr, var_names):
    """Format an affine variable expression cleanly without redundant '0 +' prefixes."""
    const = expr.get(None, Fraction(0))
    free_items = [
        (col, coef)
        for col, coef in sorted(expr.items(), key=lambda kv: (-1 if kv[0] is None else kv[0]))
        if col is not None and coef != 0
    ]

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


def verify_assignment(matrix, values):
    """Check whether a concrete variable vector `values` satisfies every row of `matrix`."""
    num_vars = len(values)
    for row in matrix:
        lhs = sum(row[j] * values[j] for j in range(num_vars))
        if lhs != row[num_vars]:
            return False
    return True


def verify_parametric_solution(original_matrix, expressions, num_vars):
    """Verify a parametric solution by testing sample free-variable assignments against the original matrix."""
    for sample_val in (Fraction(0), Fraction(1)):
        sample = [
            expressions[i].get(None, Fraction(0))
            + sum(val * sample_val for key, val in expressions[i].items() if key is not None)
            for i in range(num_vars)
        ]
        if not verify_assignment(original_matrix, sample):
            return False
    return True


def analyze_solution(final_matrix, pivots, num_vars, original_matrix=None):
    """Classify the system (unique, infinite, or inconsistent), compute ranks, and build the solution summary."""
    var_names = get_variable_names(num_vars)
    rank_a = len(pivots)
    inconsistent_row = find_inconsistent_row(final_matrix, num_vars)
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

    expressions, free_cols = build_parametric_expressions(final_matrix, pivots, num_vars)

    if not free_cols:
        values = [expressions[i].get(None, Fraction(0)) for i in range(num_vars)]
        verified = verify_assignment(original_matrix, values) if original_matrix is not None else True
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
    eq_lines = [
        f"{var_names[i]} is free" if i in free_cols else f"{var_names[i]} = {format_affine_expression(expressions[i], var_names)}"
        for i in range(num_vars)
    ]
    verified = (
        verify_parametric_solution(original_matrix, expressions, num_vars)
        if original_matrix is not None
        else True
    )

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


def solve_linear_system(matrix, rref=True):
    """Run REF or RREF elimination on an augmented matrix and return (steps, solution_summary)."""
    validate_augmented_matrix(matrix)

    num_vars = len(matrix[0]) - 1
    var_names = get_variable_names(num_vars)
    working_matrix = [[Fraction(val) for val in row] for row in matrix]
    original_matrix = clone_matrix(working_matrix)

    steps = [
        create_step(
            working_matrix,
            "Initial augmented matrix [A | b] built from the system.",
            kind="init",
        )
    ]

    pivots = forward_elimination(working_matrix, var_names, steps)
    if rref:
        backward_elimination(working_matrix, pivots, steps)

    solution = analyze_solution(working_matrix, pivots, num_vars, original_matrix=original_matrix)
    form_label = "RREF" if rref else "REF"
    steps.append(
        create_step(
            working_matrix,
            f"Finished reduction to {form_label}. {solution['title']}.",
            kind="done",
            pivots=pivots,
        )
    )
    return steps, solution
