"""Palette und Style-Sheets für die klassische und neon Design-Varianten."""

from PySide6.QtWidgets import QWidget

THEME_CLASSIC = 'classic'
THEME_NEON = 'neon'

# Exactly the AI-monitor palette from the brief.
NEON_WINDOW_BG = '#080817'
NEON_CARD_BG = '#11152b'
NEON_CARD_BG_2 = '#17172d'
NEON_BORDER = '#514078'
NEON_ACCENT = '#00f5ff'
NEON_ACCENT_VIOLET = '#da4bff'
NEON_ACCENT_MAGENTA = '#ff45d4'
NEON_ACCENT_LIME = '#42ff78'
NEON_ACCENT_ORANGE = '#ffad42'
NEON_TEXT = '#f3f0ff'

# Classic design: unchanged look for apply_theme("classic").
CLASSIC_BG = '#ffffff'
CLASSIC_TEXT = '#4a5568'
CLASSIC_TEXT_MUTED = '#718096'
CLASSIC_BORDER = '#e2e8f0'
CLASSIC_ACCENT = '#667eea'
CLASSIC_ACCENT_2 = '#764ba2'
CLASSIC_GREEN = '#48bb78'
CLASSIC_RED = '#ed8936'
CLASSIC_VIOLET = '#ed64a6'
CLASSIC_GREY = '#718096'
CLASSIC_LIGHT_BORDER = '#cbd5e0'

# Every widget that needs a style sheet when the classic theme is applied.
CLASSIC_STYLESHEET = (
    'QMainWindow { background: ' + CLASSIC_BG + '; color: ' + CLASSIC_TEXT + '; }'
    'QWidget { background: ' + CLASSIC_BG + '; }'
    'QWidget:nth-child(2n) { background: #e2e8f0; }'
    'QWidget:nth-child(3n) { background: ' + CLASSIC_BG + '; }'
    'QPushButton { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); '
    'color: white; border: none; border-radius: 8px; padding: 8px 20px; }'
    'QPushButton:hover { background: linear-gradient(135deg, #5a67d8 0%, #6b46c1 100%); }'
    'QPushButton:pressed { background: linear-gradient(135deg, #5a67d8 0%, #6b46c1 100%); }'
    'QPushButton:disabled { background: #e2e8f0; color: ' + CLASSIC_TEXT_MUTED + '; }'
    'QPushButton:focus { border: 1px solid ' + CLASSIC_ACCENT + '; }'
    'QLabel { color: ' + CLASSIC_TEXT + '; }'
    'QLineEdit { background: #f7fafc; color: ' + CLASSIC_TEXT + '; '
    'border: 2px solid ' + CLASSIC_BORDER + '; border-radius: 6px; padding: 6px 12px; }'
    'QLineEdit:focus { border-color: ' + CLASSIC_ACCENT + '; }'
    'QPlainTextEdit { font-size: 12px; color: ' + CLASSIC_TEXT + '; background: #f5f7fa; border: none; }'
    'QProgressBar { background: ' + CLASSIC_BORDER + '; border: none; border-radius: 6px; }'
    'QProgressBar::chunk { background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); border-radius: 6px; }'
    'QDialog { background: ' + CLASSIC_BG + '; }'
    'QMessageBox { background: #f5f7fa; border: 1px solid ' + CLASSIC_BORDER + '; color: ' + CLASSIC_TEXT + '; }'
    'QTreeWidget { background: #ffffff; border: none; alternate-background-color: #fafbfc; '
    'gridline-color: #e2e8f0; }'
    'QTreeWidget::item:hover { background: #ebf4ff; }'
    'QTreeWidget::item:selected { background: #dbeafe; color: #1e40af; }'
)

# Exact neon design, no white or light-grey surfaces.
NEON_STYLE = (
    'QMainWindow { background: ' + NEON_WINDOW_BG + '; color: ' + NEON_TEXT + '; }'
    'QWidget { background: ' + NEON_CARD_BG + '; }'
    'QWidget:nth-child(2n) { background: ' + NEON_CARD_BG_2 + '; }'
    'QWidget:nth-child(3n) { background: ' + NEON_CARD_BG + '; }'
    'QWidget:nth-child(4n) { background: ' + NEON_CARD_BG_2 + '; }'
    'QPushButton { background: ' + NEON_CARD_BG + '; color: ' + NEON_TEXT + '; '
    'border: 1.5px solid ' + NEON_BORDER + '; border-radius: 10px; padding: 6px 20px; }'
    'QPushButton:hover { background: ' + NEON_CARD_BG_2 + '; border: 1.5px solid ' + NEON_ACCENT + '; }'
    'QPushButton:pressed { background: ' + NEON_CARD_BG + '; }'
    'QPushButton:focus { border: 1.5px solid ' + NEON_ACCENT + '; }'
    'QPushButton:disabled { background: #2a3542; color: #5c6b80; }'
    'QLabel { color: ' + NEON_TEXT + '; }'
    'QLineEdit { background: ' + NEON_CARD_BG_2 + '; color: ' + NEON_TEXT + '; '
    'border: 1.5px solid ' + NEON_BORDER + '; border-radius: 10px; padding: 6px 12px; }'
    'QLineEdit:focus { border-color: ' + NEON_ACCENT + '; }'
    'QPlainTextEdit { background: ' + NEON_CARD_BG_2 + '; color: ' + NEON_TEXT + '; '
    'border: 1.5px solid ' + NEON_BORDER + '; border-radius: 10px; }'
    'QProgressBar { background: ' + NEON_CARD_BG_2 + '; border: 1.5px solid ' + NEON_BORDER + '; }'
    'QProgressBar::chunk { background: linear-gradient(90deg, ' + NEON_ACCENT + ' 0%, '
    + NEON_ACCENT_VIOLET + ' 100%); }'
    'QDialog { background: ' + NEON_CARD_BG + '; }'
    'QMessageBox { background: ' + NEON_CARD_BG_2 + '; border: 1.5px solid ' + NEON_BORDER + '; '
    'color: ' + NEON_TEXT + '; }'
    'QTreeWidget { background: ' + NEON_CARD_BG_2 + '; border: 1.5px solid ' + NEON_ACCENT + '; '
    'border-radius: 14px; }'
    'QTreeWidget::item { color: ' + NEON_TEXT + '; }'
    'QTreeWidget::item:hover { background: #20283f; }'
    'QTreeWidget::item:selected { background: #1e293b; color: ' + NEON_TEXT + '; }'
    'QDialogButtonBox { background: transparent; }'
)


def neon_widget_style_sheet():
    """Style sheet applied to widgets that would otherwise keep light styling."""
    return (
        'QPushButton { background: ' + NEON_CARD_BG + '; color: ' + NEON_TEXT + '; '
        'border: 1.5px solid ' + NEON_BORDER + '; border-radius: 10px; }'
        'QPushButton:hover { background: ' + NEON_CARD_BG_2 + '; border: 1.5px solid ' + NEON_ACCENT + '; }'
        'QLabel { color: ' + NEON_TEXT + '; }'
        'QLineEdit { background: ' + NEON_CARD_BG_2 + '; border: 1.5px solid ' + NEON_BORDER + '; color: ' + NEON_TEXT + '; }'
        'QPlainTextEdit { background: ' + NEON_CARD_BG_2 + '; border: 1.5px solid ' + NEON_BORDER + '; color: ' + NEON_TEXT + '; }'
        'QProgressBar { background: ' + NEON_CARD_BG_2 + '; border: 1.5px solid ' + NEON_BORDER + '; }'
        'QProgressBar::chunk { background: linear-gradient(90deg, ' + NEON_ACCENT + ' 0%, ' + NEON_ACCENT_VIOLET + ' 100%); }'
        'QDialog { background: ' + NEON_CARD_BG + '; }'
        'QMessageBox { background: ' + NEON_CARD_BG_2 + '; border: 1.5px solid ' + NEON_BORDER + '; color: ' + NEON_TEXT + '; }'
        'QTreeWidget { background: ' + NEON_CARD_BG_2 + '; border: 1.5px solid ' + NEON_ACCENT + '; border-radius: 14px; }'
        'QTreeWidget::item { color: ' + NEON_TEXT + '; }'
        'QTreeWidget::item:selected { background: #1e293b; color: ' + NEON_TEXT + '; }'
    )


def save_classic_stylesheets(window):
    """Store classic style sheets for every widget, so apply_theme('classic') restores the original look."""
    for widget in window.findChildren(QWidget):
        widget.setStyleSheet(CLASSIC_STYLESHEET)
