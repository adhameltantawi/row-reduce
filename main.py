"""RowReduce — A clean, step-by-step PyQt5 Linear System Solver (REF & RREF)."""

import sys
from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from solver import (
    format_number,
    get_variable_names,
    parse_cell,
    parse_equation,
    solve_linear_system,
)

PRESETS = [
    (
        "3x3 Unique Solution",
        3,
        3,
        ["2x + y - z = 8", "-3x - y + 2z = -11", "-2x + y + 2z = -3"],
    ),
    (
        "Row Swap Demo (Zero Pivot)",
        3,
        3,
        ["y + 2z = 5", "2x + 4y - 2z = 2", "x - y + z = 4"],
    ),
    (
        "Infinitely Many Solutions",
        3,
        3,
        ["x + y - z = 0", "2x + 2y - 2z = 0", "x - y + z = 2"],
    ),
    (
        "No Solution (Inconsistent)",
        3,
        2,
        ["x + y = 3", "2x + 2y = 7", "x - y = 1"],
    ),
]

STYLESHEET = """
QMainWindow, QWidget#Root {
    background-color: #F4F6F8;
    color: #111827;
    font-family: "Segoe UI";
    font-size: 13px;
}
QFrame#Card {
    background-color: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 14px;
}
QFrame#TopBar {
    background-color: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 14px;
}
QLabel#BrandTitle {
    font-size: 18px;
    font-weight: 700;
    color: #0F172A;
}
QLabel#BrandBadge {
    background-color: #CCFBF1;
    color: #0F766E;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 10px;
}
QLabel#SectionTitle {
    font-size: 14px;
    font-weight: 700;
    color: #0F172A;
}
QLabel#MutedLabel {
    color: #6B7280;
    font-size: 12px;
}
QLabel#ErrorBanner {
    background-color: #FEF2F2;
    color: #B91C1C;
    border: 1px solid #FECACA;
    border-radius: 8px;
    padding: 8px 10px;
    font-size: 12px;
    font-weight: 600;
}
QLineEdit {
    background-color: #F9FAFB;
    border: 1px solid #D1D5DB;
    border-radius: 8px;
    padding: 7px 10px;
    font-family: "Consolas";
    font-size: 13px;
    color: #111827;
}
QLineEdit:focus {
    border: 2px solid #0F766E;
    background-color: #FFFFFF;
}
QLineEdit[error="true"] {
    border: 2px solid #DC2626;
    background-color: #FEF2F2;
}
QSpinBox, QComboBox {
    background-color: #F9FAFB;
    border: 1px solid #D1D5DB;
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 13px;
    min-height: 24px;
}
QSpinBox:focus, QComboBox:focus {
    border: 1px solid #0F766E;
}
QPushButton#PrimaryBtn {
    background-color: #0F766E;
    color: #FFFFFF;
    border: none;
    border-radius: 9px;
    padding: 10px 18px;
    font-size: 13px;
    font-weight: 700;
}
QPushButton#PrimaryBtn:hover {
    background-color: #115E59;
}
QPushButton#PrimaryBtn:disabled {
    background-color: #99F6E4;
    color: #F0FDFA;
}
QPushButton#SecondaryBtn {
    background-color: #F3F4F6;
    color: #374151;
    border: 1px solid #E5E7EB;
    border-radius: 9px;
    padding: 8px 14px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#SecondaryBtn:hover {
    background-color: #E5E7EB;
}
QPushButton#SecondaryBtn:disabled {
    color: #9CA3AF;
    background-color: #F9FAFB;
}
QPushButton#SegmentBtn {
    background-color: #F3F4F6;
    color: #4B5563;
    border: 1px solid #E5E7EB;
    border-radius: 8px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#SegmentBtn:checked {
    background-color: #0F766E;
    color: #FFFFFF;
    border-color: #0F766E;
}
QListWidget#Timeline {
    background-color: #F9FAFB;
    border: 1px solid #E5E7EB;
    border-radius: 10px;
    padding: 4px;
    outline: none;
}
QListWidget#Timeline::item {
    padding: 7px 10px;
    border-radius: 7px;
    margin: 2px 0;
    color: #374151;
    font-size: 12px;
}
QListWidget#Timeline::item:selected {
    background-color: #CCFBF1;
    color: #0F766E;
    font-weight: 700;
}
QListWidget#Timeline::item:hover:!selected {
    background-color: #F3F4F6;
}
"""


def clear_qt_layout(layout):
    """Recursively remove and delete all widgets and nested layouts from a QLayout."""
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().deleteLater()
        elif item.layout():
            clear_qt_layout(item.layout())


def format_row_as_equation(row_values, var_names):
    """Convert a numeric augmented matrix row [a1, ..., am, b] into a readable equation string."""
    terms = []
    for idx, coef in enumerate(row_values[:-1]):
        if coef == 0:
            continue
        mag = format_number(abs(coef))
        unit = var_names[idx] if abs(coef) == 1 else f"{mag}{var_names[idx]}"
        if not terms:
            terms.append(f"-{unit}" if coef < 0 else unit)
        else:
            terms.append(f"- {unit}" if coef < 0 else f"+ {unit}")
    lhs = " ".join(terms) if terms else "0"
    return f"{lhs} = {format_number(row_values[-1])}"


class MatrixCanvas(QWidget):
    """Custom anti-aliased canvas widget that draws the augmented matrix and step highlights."""

    def __init__(self, parent=None):
        """Initialize an empty matrix canvas with sensible default sizing."""
        super().__init__(parent)
        self.step = None
        self.setMinimumSize(460, 220)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_step(self, step):
        """Assign the current step dictionary and trigger a canvas repaint."""
        self.step = step
        if step is not None:
            rows = len(step["matrix"])
            cols = len(step["matrix"][0])
            cell_w = max(56, min(86, 560 // max(cols, 1)))
            cell_h = max(36, min(48, 300 // max(rows, 1)))
            self.setMinimumSize(cols * cell_w + 130, rows * cell_h + 95)
        self.update()

    def _compute_grid_geometry(self, n_rows, n_cols):
        """Calculate adaptive cell sizes and centered origin coordinates (x0, y0) for the matrix."""
        avail_w = max(260, self.width() - 120)
        avail_h = max(140, self.height() - 80)
        cell_w = max(52, min(92, avail_w // n_cols))
        cell_h = max(34, min(50, avail_h // n_rows))
        grid_w = n_cols * cell_w
        grid_h = n_rows * cell_h
        x0 = (self.width() - grid_w) / 2 + 12
        y0 = (self.height() - grid_h) / 2 + 10
        return x0, y0, cell_w, cell_h, grid_w, grid_h

    def _draw_step_highlights(self, painter, geom, step):
        """Paint colored rounded highlights for the active column, target rows, pivot row, and pivots."""
        x0, y0, cell_w, cell_h, grid_w, grid_h = geom
        active_col = step.get("col")
        pivot_row = step.get("pivot_row")
        target_rows = set(step.get("target_rows", []))
        pivots = set(tuple(p) for p in step.get("pivots", []))

        if active_col is not None:
            col_rect = QRectF(x0 + active_col * cell_w + 3, y0 - 4, cell_w - 6, grid_h + 8)
            painter.setPen(QPen(QColor("#99F6E4"), 1))
            painter.setBrush(QColor("#F0FDFA"))
            painter.drawRoundedRect(col_rect, 10, 10)

        for tr in target_rows:
            row_rect = QRectF(x0 - 4, y0 + tr * cell_h + 3, grid_w + 8, cell_h - 6)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#FEF3C7"))
            painter.drawRoundedRect(row_rect, 9, 9)

        if pivot_row is not None:
            prow_rect = QRectF(x0 - 4, y0 + pivot_row * cell_h + 3, grid_w + 8, cell_h - 6)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#D1FAE5"))
            painter.drawRoundedRect(prow_rect, 9, 9)

        for pr, pc in pivots:
            is_active = pr == pivot_row and pc == active_col
            cell_rect = QRectF(x0 + pc * cell_w + 6, y0 + pr * cell_h + 5, cell_w - 12, cell_h - 10)
            if is_active:
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor("#0F766E"))
            else:
                painter.setPen(QPen(QColor("#5EEAD4"), 1.5))
                painter.setBrush(QColor("#ECFEFF"))
            painter.drawRoundedRect(cell_rect, 8, 8)

    def _draw_axis_labels(self, painter, geom, col_labels, n_rows, active_col):
        """Draw variable names (x, y, ..., b) above columns and row labels (R1, R2, ...) on the left."""
        x0, y0, cell_w, cell_h, _, _ = geom
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        for j, name in enumerate(col_labels):
            painter.setPen(QColor("#0F766E") if j == active_col else QColor("#6B7280"))
            painter.drawText(QRectF(x0 + j * cell_w, y0 - 28, cell_w, 22), Qt.AlignCenter, name)

        painter.setPen(QColor("#6B7280"))
        for i in range(n_rows):
            painter.drawText(QRectF(x0 - 48, y0 + i * cell_h, 32, cell_h), Qt.AlignVCenter | Qt.AlignRight, f"R{i + 1}")

    def _draw_matrix_brackets_and_divider(self, painter, geom, num_vars):
        """Draw the square matrix brackets and the dashed separator line before the constant column b."""
        x0, y0, cell_w, _, grid_w, grid_h = geom
        div_x = x0 + num_vars * cell_w
        painter.setPen(QPen(QColor("#9CA3AF"), 1.5, Qt.DashLine))
        painter.drawLine(int(div_x), int(y0 + 4), int(div_x), int(y0 + grid_h - 4))

        painter.setPen(QPen(QColor("#1F2937"), 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.setBrush(Qt.NoBrush)

        left_path = QPainterPath()
        left_path.moveTo(x0 - 4, y0 - 2)
        left_path.lineTo(x0 - 13, y0 - 2)
        left_path.lineTo(x0 - 13, y0 + grid_h + 2)
        left_path.lineTo(x0 - 4, y0 + grid_h + 2)
        painter.drawPath(left_path)

        right_path = QPainterPath()
        right_path.moveTo(x0 + grid_w + 4, y0 - 2)
        right_path.lineTo(x0 + grid_w + 13, y0 - 2)
        right_path.lineTo(x0 + grid_w + 13, y0 + grid_h + 2)
        right_path.lineTo(x0 + grid_w + 4, y0 + grid_h + 2)
        painter.drawPath(right_path)

    def _draw_matrix_entries(self, painter, geom, matrix, step):
        """Render every matrix number in monospace font with contrast styling for active pivots."""
        x0, y0, cell_w, cell_h, _, _ = geom
        active_col = step.get("col")
        pivot_row = step.get("pivot_row")
        pivots = set(tuple(p) for p in step.get("pivots", []))

        base_font = QFont("Consolas", 12)
        bold_font = QFont("Consolas", 12, QFont.Bold)

        for i, row in enumerate(matrix):
            for j, value in enumerate(row):
                is_active_pivot = i == pivot_row and j == active_col
                is_pivot = (i, j) in pivots
                text = format_number(value)
                painter.setFont(QFont("Consolas", 10, QFont.Bold if is_pivot else QFont.Normal) if len(text) > 7 else (bold_font if is_pivot else base_font))
                painter.setPen(QColor("#FFFFFF") if is_active_pivot else (QColor("#0F766E") if is_pivot else QColor("#111827")))
                painter.drawText(QRectF(x0 + j * cell_w, y0 + i * cell_h, cell_w, cell_h), Qt.AlignCenter, text)

    def paintEvent(self, event):
        """Render the current elimination step onto the canvas widget."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        if self.step is None:
            painter.setPen(QColor("#9CA3AF"))
            painter.setFont(QFont("Segoe UI", 12))
            painter.drawText(self.rect(), Qt.AlignCenter, "Enter a system on the left and click Solve.")
            return

        matrix = self.step["matrix"]
        n_rows = len(matrix)
        n_cols = len(matrix[0])
        num_vars = n_cols - 1
        col_labels = get_variable_names(num_vars) + ["b"]
        geom = self._compute_grid_geometry(n_rows, n_cols)

        self._draw_step_highlights(painter, geom, self.step)
        self._draw_axis_labels(painter, geom, col_labels, n_rows, self.step.get("col"))
        self._draw_matrix_brackets_and_divider(painter, geom, num_vars)
        self._draw_matrix_entries(painter, geom, matrix, self.step)


class LinearSolverWindow(QMainWindow):
    """Main application window coordinating system input, solver execution, and step playback."""

    def __init__(self):
        """Initialize application state, build all UI panels, and load the default example."""
        super().__init__()
        self.setWindowTitle("RowReduce — Linear System Studio")
        self.resize(1200, 760)
        self.setMinimumSize(1020, 680)

        self.num_eqs = 3
        self.num_vars = 3
        self.use_rref = True
        self.input_mode = "equations"
        self.steps = []
        self.solution = None
        self.step_index = 0
        self.eq_edits = []
        self.matrix_edits = []

        self._build_ui()
        self._load_preset(0)

    def _build_ui(self):
        """Assemble the top bar, left input sidebar, and right step visualizer workspace."""
        root = QWidget(objectName="Root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(18, 16, 18, 16)
        outer.setSpacing(14)

        outer.addWidget(self._build_top_bar())

        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(12)
        splitter.addWidget(self._build_input_panel())
        splitter.addWidget(self._build_visualizer_panel())
        splitter.setSizes([390, 810])
        outer.addWidget(splitter, 1)

        self._rebuild_input_fields()

    def _build_top_bar(self):
        """Create the header bar with branding, preset selector, and REF/RREF toggle."""
        top_bar = QFrame(objectName="TopBar")
        layout = QHBoxLayout(top_bar)
        layout.setContentsMargins(18, 10, 18, 10)

        layout.addWidget(QLabel("RowReduce", objectName="BrandTitle"))
        layout.addSpacing(8)
        layout.addWidget(QLabel("Linear Algebra", objectName="BrandBadge"))
        layout.addSpacing(12)
        layout.addWidget(QLabel("Gaussian & Gauss-Jordan Step Visualizer", objectName="MutedLabel"))
        layout.addStretch()

        self.preset_combo = QComboBox()
        for name, _, _, _ in PRESETS:
            self.preset_combo.addItem(name)
        self.preset_combo.currentIndexChanged.connect(self._load_preset)
        layout.addWidget(QLabel("Example:", objectName="MutedLabel"))
        layout.addWidget(self.preset_combo)
        layout.addSpacing(14)

        self.ref_btn = QPushButton("REF", objectName="SegmentBtn")
        self.rref_btn = QPushButton("RREF", objectName="SegmentBtn")
        self.ref_btn.setCheckable(True)
        self.rref_btn.setCheckable(True)
        self.rref_btn.setChecked(True)

        form_group = QButtonGroup(self)
        form_group.setExclusive(True)
        form_group.addButton(self.ref_btn)
        form_group.addButton(self.rref_btn)
        self.ref_btn.clicked.connect(lambda: self._set_form(False))
        self.rref_btn.clicked.connect(lambda: self._set_form(True))

        layout.addWidget(QLabel("Target Form:", objectName="MutedLabel"))
        layout.addWidget(self.ref_btn)
        layout.addWidget(self.rref_btn)
        return top_bar

    def _build_input_panel(self):
        """Create the left card containing dimension spinboxes, mode switcher, input grid, and Solve button."""
        left_card = QFrame(objectName="Card")
        left_card.setMinimumWidth(360)
        left_card.setMaximumWidth(460)
        layout = QVBoxLayout(left_card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        layout.addWidget(QLabel("System Setup", objectName="SectionTitle"))

        dim_row = QHBoxLayout()
        dim_row.setSpacing(10)
        self.eq_spin = QSpinBox()
        self.eq_spin.setRange(2, 9)
        self.eq_spin.setValue(self.num_eqs)
        self.eq_spin.valueChanged.connect(self._on_dimensions_changed)

        self.var_spin = QSpinBox()
        self.var_spin.setRange(2, 9)
        self.var_spin.setValue(self.num_vars)
        self.var_spin.valueChanged.connect(self._on_dimensions_changed)

        dim_row.addWidget(QLabel("Equations:"))
        dim_row.addWidget(self.eq_spin)
        dim_row.addSpacing(8)
        dim_row.addWidget(QLabel("Variables:"))
        dim_row.addWidget(self.var_spin)
        dim_row.addStretch()
        layout.addLayout(dim_row)

        mode_row = QHBoxLayout()
        self.eq_mode_btn = QPushButton("Equations", objectName="SegmentBtn")
        self.mat_mode_btn = QPushButton("Matrix [A | b]", objectName="SegmentBtn")
        self.eq_mode_btn.setCheckable(True)
        self.mat_mode_btn.setCheckable(True)
        self.eq_mode_btn.setChecked(True)

        mode_group = QButtonGroup(self)
        mode_group.setExclusive(True)
        mode_group.addButton(self.eq_mode_btn)
        mode_group.addButton(self.mat_mode_btn)
        self.eq_mode_btn.clicked.connect(lambda: self._switch_input_mode("equations"))
        self.mat_mode_btn.clicked.connect(lambda: self._switch_input_mode("matrix"))
        mode_row.addWidget(self.eq_mode_btn)
        mode_row.addWidget(self.mat_mode_btn)
        layout.addLayout(mode_row)

        self.hint_label = QLabel("", objectName="MutedLabel")
        self.hint_label.setWordWrap(True)
        layout.addWidget(self.hint_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background: transparent;")

        self.input_stack = QStackedWidget()
        self.eq_container = QWidget()
        self.eq_layout = QVBoxLayout(self.eq_container)
        self.eq_layout.setContentsMargins(0, 4, 4, 4)
        self.eq_layout.setSpacing(8)

        self.mat_container = QWidget()
        self.mat_layout = QGridLayout(self.mat_container)
        self.mat_layout.setContentsMargins(0, 4, 4, 4)
        self.mat_layout.setSpacing(6)

        self.input_stack.addWidget(self.eq_container)
        self.input_stack.addWidget(self.mat_container)
        scroll.setWidget(self.input_stack)
        layout.addWidget(scroll, 1)

        self.error_label = QLabel("", objectName="ErrorBanner")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        layout.addWidget(self.error_label)

        btn_row = QHBoxLayout()
        clear_btn = QPushButton("Clear", objectName="SecondaryBtn")
        clear_btn.clicked.connect(self._clear_inputs)
        solve_btn = QPushButton("Solve System", objectName="PrimaryBtn")
        solve_btn.clicked.connect(self._solve)
        btn_row.addWidget(clear_btn)
        btn_row.addWidget(solve_btn, 1)
        layout.addLayout(btn_row)
        return left_card

    def _build_solution_card(self):
        """Create the top-right summary card displaying system status, ranks, and final answer."""
        self.sol_card = QFrame(objectName="Card")
        sol_layout = QVBoxLayout(self.sol_card)
        sol_layout.setContentsMargins(18, 12, 18, 12)
        sol_layout.setSpacing(4)

        sol_header = QHBoxLayout()
        self.sol_badge = QLabel("Ready")
        self.sol_badge.setStyleSheet(
            "background:#F3F4F6; color:#374151; font-weight:700; padding:3px 10px; border-radius:8px;"
        )
        self.rank_label = QLabel("", objectName="MutedLabel")
        sol_header.addWidget(self.sol_badge)
        sol_header.addStretch()
        sol_header.addWidget(self.rank_label)
        sol_layout.addLayout(sol_header)

        self.sol_text = QLabel("Solve a system to view the solution and step-by-step elimination.")
        self.sol_text.setWordWrap(True)
        self.sol_text.setStyleSheet("font-family: 'Consolas'; font-size: 13px; color: #111827; padding-top: 4px;")
        sol_layout.addWidget(self.sol_text)
        return self.sol_card

    def _build_timeline_card(self):
        """Create the clickable Step History list card for jumping directly to any elimination step."""
        timeline_card = QFrame(objectName="Card")
        timeline_card.setMinimumWidth(220)
        timeline_card.setMaximumWidth(280)
        tl_layout = QVBoxLayout(timeline_card)
        tl_layout.setContentsMargins(14, 14, 14, 14)
        tl_layout.setSpacing(8)
        tl_layout.addWidget(QLabel("Step History", objectName="SectionTitle"))

        self.timeline = QListWidget(objectName="Timeline")
        self.timeline.currentRowChanged.connect(self._on_timeline_selected)
        tl_layout.addWidget(self.timeline, 1)
        return timeline_card

    def _build_visualizer_panel(self):
        """Create the right workspace combining the solution card, matrix canvas, controls, and timeline."""
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)
        right_layout.addWidget(self._build_solution_card())

        mid_row = QHBoxLayout()
        mid_row.setSpacing(12)

        canvas_card = QFrame(objectName="Card")
        canvas_layout = QVBoxLayout(canvas_card)
        canvas_layout.setContentsMargins(16, 14, 16, 14)
        canvas_layout.setSpacing(10)

        self.canvas = MatrixCanvas()
        canvas_layout.addWidget(self.canvas, 1)

        legend_row = QHBoxLayout()
        legend_row.setSpacing(14)
        legend_row.addStretch()
        for color, border, label in [
            ("#0F766E", "#0F766E", "Active Pivot"),
            ("#D1FAE5", "#A7F3D0", "Pivot Row"),
            ("#FEF3C7", "#FDE68A", "Modified Row"),
            ("#F0FDFA", "#99F6E4", "Working Column"),
        ]:
            swatch = QLabel()
            swatch.setFixedSize(12, 12)
            swatch.setStyleSheet(f"background:{color}; border:1px solid {border}; border-radius:3px;")
            legend_row.addWidget(swatch)
            legend_row.addWidget(QLabel(label, objectName="MutedLabel"))
        legend_row.addStretch()
        canvas_layout.addLayout(legend_row)

        step_info = QHBoxLayout()
        self.step_counter_lbl = QLabel("Step 0 / 0", objectName="SectionTitle")
        self.op_pill = QLabel("")
        self.op_pill.setStyleSheet(
            "background:#CCFBF1; color:#0F766E; font-family:'Consolas'; "
            "font-weight:700; padding:4px 10px; border-radius:8px;"
        )
        self.op_pill.hide()
        step_info.addWidget(self.step_counter_lbl)
        step_info.addSpacing(10)
        step_info.addWidget(self.op_pill)
        step_info.addStretch()
        canvas_layout.addLayout(step_info)

        self.step_desc_lbl = QLabel("", objectName="MutedLabel")
        self.step_desc_lbl.setWordWrap(True)
        self.step_desc_lbl.setStyleSheet("color:#374151; font-size:13px;")
        canvas_layout.addWidget(self.step_desc_lbl)

        nav_row = QHBoxLayout()
        self.first_btn = QPushButton("|< First", objectName="SecondaryBtn")
        self.prev_btn = QPushButton("< Prev", objectName="SecondaryBtn")
        self.next_btn = QPushButton("Next >", objectName="PrimaryBtn")
        self.last_btn = QPushButton("Last >|", objectName="SecondaryBtn")

        self.first_btn.clicked.connect(lambda: self._go_to_step(0))
        self.prev_btn.clicked.connect(lambda: self._go_to_step(self.step_index - 1))
        self.next_btn.clicked.connect(lambda: self._go_to_step(self.step_index + 1))
        self.last_btn.clicked.connect(lambda: self._go_to_step(len(self.steps) - 1))

        nav_row.addWidget(self.first_btn)
        nav_row.addWidget(self.prev_btn)
        nav_row.addWidget(self.next_btn)
        nav_row.addWidget(self.last_btn)
        canvas_layout.addLayout(nav_row)

        mid_row.addWidget(canvas_card, 3)
        mid_row.addWidget(self._build_timeline_card(), 1)
        right_layout.addLayout(mid_row, 1)
        return right_widget

    def _build_equation_rows(self, preserve_eq):
        """Populate the equation input list with E1..En text boxes."""
        self.eq_edits = []
        for i in range(self.num_eqs):
            row_layout = QHBoxLayout()
            row_layout.setSpacing(8)
            badge = QLabel(f"E{i + 1}")
            badge.setFixedWidth(30)
            badge.setAlignment(Qt.AlignCenter)
            badge.setStyleSheet(
                "background:#F0FDFA; color:#0F766E; border:1px solid #CCFBF1; "
                "border-radius:6px; font-weight:700; padding:5px 0;"
            )
            edit = QLineEdit()
            edit.setPlaceholderText("e.g. 2x + y - z = 8" if self.num_vars >= 3 else "e.g. 2x + 3y = 5")
            if preserve_eq and i < len(preserve_eq):
                edit.setText(preserve_eq[i])
            edit.textChanged.connect(lambda _, w=edit: self._clear_field_error(w))
            edit.returnPressed.connect(lambda idx=i: self._on_eq_return(idx))

            row_layout.addWidget(badge)
            row_layout.addWidget(edit)
            self.eq_layout.addLayout(row_layout)
            self.eq_edits.append(edit)
        self.eq_layout.addStretch()

    def _build_matrix_grid(self, var_names, preserve_mat):
        """Populate the editable [A | b] matrix cell grid with column headers."""
        headers = var_names + ["b"]
        for j, name in enumerate(headers):
            hdr = QLabel(name)
            hdr.setAlignment(Qt.AlignCenter)
            hdr.setStyleSheet("font-weight:700; color:#0F766E;" if name == "b" else "font-weight:700; color:#4B5563;")
            self.mat_layout.addWidget(hdr, 0, j)

        self.matrix_edits = []
        for i in range(self.num_eqs):
            row_edits = []
            for j in range(self.num_vars + 1):
                cell = QLineEdit()
                cell.setAlignment(Qt.AlignCenter)
                value_str = preserve_mat[i][j] if preserve_mat and i < len(preserve_mat) and j < len(preserve_mat[i]) else "0"
                cell.setText(value_str)
                cell.textChanged.connect(lambda _, w=cell: self._clear_field_error(w))
                cell.returnPressed.connect(self._solve)
                self.mat_layout.addWidget(cell, i + 1, j)
                row_edits.append(cell)
            self.matrix_edits.append(row_edits)
        self.mat_layout.setRowStretch(self.num_eqs + 1, 1)

    def _rebuild_input_fields(self, preserve_eq=None, preserve_mat=None):
        """Recreate both the equation rows and matrix grid when system dimensions change."""
        clear_qt_layout(self.eq_layout)
        clear_qt_layout(self.mat_layout)

        var_names = get_variable_names(self.num_vars)
        self.hint_label.setText(
            f"Variables: {', '.join(var_names)}  |  Supports fractions (3/4), decimals (0.5), and terms on either side."
        )
        self._build_equation_rows(preserve_eq)
        self._build_matrix_grid(var_names, preserve_mat)

    def _clear_field_error(self, widget):
        """Remove error highlighting from an input field and hide the error banner."""
        if widget.property("error"):
            widget.setProperty("error", False)
            widget.style().unpolish(widget)
            widget.style().polish(widget)
        self.error_label.hide()

    def _mark_field_error(self, widget, message):
        """Highlight an invalid input widget in red, focus it, and show the error message."""
        widget.setProperty("error", True)
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.setFocus()
        widget.selectAll()
        self.error_label.setText(message)
        self.error_label.show()

    def _on_eq_return(self, idx):
        """Move focus to the next equation on Enter, or solve on the final equation."""
        if idx < len(self.eq_edits) - 1:
            self.eq_edits[idx + 1].setFocus()
        else:
            self._solve()

    def _on_dimensions_changed(self):
        """Update equation/variable counts from spinboxes while preserving existing entries."""
        old_eqs = [e.text() for e in self.eq_edits]
        old_mat = [[c.text() for c in row] for row in self.matrix_edits]
        self.num_eqs = self.eq_spin.value()
        self.num_vars = self.var_spin.value()
        self._rebuild_input_fields(preserve_eq=old_eqs, preserve_mat=old_mat)

    def _sync_equations_to_matrix(self):
        """Copy valid parsed equations into the matrix grid cells before switching to Matrix mode."""
        try:
            rows = [parse_equation(e.text(), self.num_vars) for e in self.eq_edits]
        except ValueError:
            return
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                self.matrix_edits[i][j].setText(format_number(val))

    def _sync_matrix_to_equations(self):
        """Convert valid matrix grid rows back into equation strings before switching to Equations mode."""
        try:
            var_names = get_variable_names(self.num_vars)
            for i, row_edits in enumerate(self.matrix_edits):
                vals = [parse_cell(c.text()) for c in row_edits]
                self.eq_edits[i].setText(format_row_as_equation(vals, var_names))
        except ValueError:
            pass

    def _switch_input_mode(self, mode):
        """Toggle between Equations and Matrix [A | b] input views with live syncing."""
        if mode == self.input_mode:
            return
        self.error_label.hide()
        if mode == "matrix":
            self._sync_equations_to_matrix()
            self.input_stack.setCurrentIndex(1)
        else:
            self._sync_matrix_to_equations()
            self.input_stack.setCurrentIndex(0)
        self.input_mode = mode

    def _set_form(self, rref):
        """Switch between REF and RREF target forms and re-solve the current system."""
        self.use_rref = rref
        if self.steps:
            self._solve()

    def _load_preset(self, index):
        """Load a built-in example system into both input views and immediately solve it."""
        _, n_eqs, n_vars, equations = PRESETS[index]
        self.eq_spin.blockSignals(True)
        self.var_spin.blockSignals(True)
        self.eq_spin.setValue(n_eqs)
        self.var_spin.setValue(n_vars)
        self.eq_spin.blockSignals(False)
        self.var_spin.blockSignals(False)

        self.num_eqs = n_eqs
        self.num_vars = n_vars
        mat_strings = [[format_number(v) for v in parse_equation(eq, n_vars)] for eq in equations]
        self._rebuild_input_fields(preserve_eq=equations, preserve_mat=mat_strings)
        self._solve()

    def _clear_inputs(self):
        """Reset all equation fields to empty and all matrix cells to 0."""
        self.error_label.hide()
        for edit in self.eq_edits:
            edit.clear()
            self._clear_field_error(edit)
        for row in self.matrix_edits:
            for cell in row:
                cell.setText("0")
                self._clear_field_error(cell)

    def _read_matrix(self):
        """Validate and parse the active input view into an augmented matrix of Fractions."""
        self.error_label.hide()
        matrix = []
        if self.input_mode == "equations":
            for i, edit in enumerate(self.eq_edits):
                try:
                    matrix.append(parse_equation(edit.text(), self.num_vars))
                except ValueError as exc:
                    self._mark_field_error(edit, f"Equation {i + 1}: {exc}")
                    return None
        else:
            for i, row_edits in enumerate(self.matrix_edits):
                row = []
                for j, cell in enumerate(row_edits):
                    try:
                        row.append(parse_cell(cell.text()))
                    except ValueError as exc:
                        self._mark_field_error(cell, f"Row {i + 1}, Col {j + 1}: {exc}")
                        return None
                matrix.append(row)
        return matrix

    def _solve(self):
        """Parse inputs, run the solver, update the timeline and solution card, and show step 1."""
        matrix = self._read_matrix()
        if matrix is None:
            return

        self.steps, self.solution = solve_linear_system(matrix, rref=self.use_rref)
        self._populate_timeline()
        self._update_solution_card()
        self._go_to_step(0)

    def _populate_timeline(self):
        """Fill the Step History list widget with numbered step labels."""
        self.timeline.blockSignals(True)
        self.timeline.clear()
        for idx, step in enumerate(self.steps):
            label = step["operation"] if step["operation"] else step["kind"].capitalize()
            self.timeline.addItem(QListWidgetItem(f"{idx + 1}. {label}"))
        self.timeline.blockSignals(False)

    def _update_solution_card(self):
        """Display the final solution classification, rank(A), rank([A|b]), and equations."""
        sol = self.solution
        status = sol["status"]
        if status == "unique":
            badge_style = "background:#D1FAE5; color:#065F46; font-weight:700; padding:3px 10px; border-radius:8px;"
            body = sol["summary"]
        elif status == "infinite":
            badge_style = "background:#DBEAFE; color:#1E40AF; font-weight:700; padding:3px 10px; border-radius:8px;"
            body = f"{sol['summary']}\n" + "   |   ".join(sol["equations"])
        else:
            badge_style = "background:#FEE2E2; color:#991B1B; font-weight:700; padding:3px 10px; border-radius:8px;"
            body = sol["summary"]

        self.sol_badge.setText(sol["title"])
        self.sol_badge.setStyleSheet(badge_style)
        verified_tag = "Verified" if sol["verified"] else "Unverified"
        self.rank_label.setText(
            f"rank(A) = {sol['rank_a']}   |   rank([A|b]) = {sol['rank_ab']}   |   {verified_tag}"
        )
        self.sol_text.setText(body)

    def _on_timeline_selected(self, row):
        """Jump to the step clicked in the Step History list."""
        if row >= 0:
            self._go_to_step(row)

    def _go_to_step(self, index):
        """Display step `index` on the canvas and synchronize counter, operation pill, and nav buttons."""
        if not self.steps or index < 0 or index >= len(self.steps):
            return
        self.step_index = index
        step = self.steps[index]
        self.canvas.set_step(step)

        self.step_counter_lbl.setText(f"Step {index + 1} of {len(self.steps)}")
        self.step_desc_lbl.setText(step["description"])
        if step["operation"]:
            self.op_pill.setText(step["operation"])
            self.op_pill.show()
        else:
            self.op_pill.hide()

        self.timeline.blockSignals(True)
        self.timeline.setCurrentRow(index)
        self.timeline.blockSignals(False)

        self.first_btn.setEnabled(index > 0)
        self.prev_btn.setEnabled(index > 0)
        self.next_btn.setEnabled(index < len(self.steps) - 1)
        self.last_btn.setEnabled(index < len(self.steps) - 1)

    def keyPressEvent(self, event):
        """Allow Left/Right arrow keys to step backward and forward when not typing in an input box."""
        focused = QApplication.focusWidget()
        if not isinstance(focused, QLineEdit):
            if event.key() == Qt.Key_Left:
                self._go_to_step(self.step_index - 1)
                return
            if event.key() == Qt.Key_Right:
                self._go_to_step(self.step_index + 1)
                return
        super().keyPressEvent(event)


def main():
    """Configure high-DPI scaling, apply the stylesheet, and launch the PyQt5 event loop."""
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    window = LinearSolverWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
