import pptx
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml import parse_xml
import os

# Theme Colors
C_NAVY = RGBColor(0x0F, 0x2A, 0x43)        # Headers, primary titles (#0F2A43)
C_BODY = RGBColor(0x1F, 0x29, 0x37)        # High-contrast readable body text (#1F2937)
C_TEAL = RGBColor(0x0E, 0x7C, 0x86)        # Brand accent, icon badges (#0E7C86)
C_ORANGE = RGBColor(0xF5, 0x9E, 0x0B)      # Module badges, highlights (#F59E0B)
C_MUTED = RGBColor(0x4B, 0x55, 0x63)       # Subtitles, secondary info (#4B5563)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)       # Card background, white icons
C_LIGHT_TEAL = RGBColor(0xD9, 0xF0, 0xEF)  # Decorative circles, pills
C_BORDER = RGBColor(0xE2, 0xE8, 0xF0)      # Clean subtle card border (#E2E8F0)
C_GREEN = RGBColor(0x05, 0x96, 0x69)       # Pass status in tables (#059669)
C_ROW_ALT = RGBColor(0xF8, 0xFA, 0xFC)     # Alternating table row background

# Soft elevation drop-shadow
SHADOW_XML = (
    '<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
    '<a:outerShdw blurRad="101600" dist="25400" dir="5400000" algn="bl" rotWithShape="0">'
    '<a:srgbClr val="000000"><a:alpha val="12000"/></a:srgbClr>'
    '</a:outerShdw></a:effectLst>'
)

# Icon mapping
ICONS_DIR = 'extracted_icons'
ICON_MAP = {
    'gov': f'{ICONS_DIR}/img_2061.png',        # Bank / Schemes
    'exam': f'{ICONS_DIR}/img_3873.png',       # Graduation cap
    'ai': f'{ICONS_DIR}/img_3203.png',         # Bot
    'search': f'{ICONS_DIR}/img_4764.png',     # Magnifying glass
    'bell': f'{ICONS_DIR}/img_3167.png',       # Notification bell
    'wallet': f'{ICONS_DIR}/img_2567.png',     # Document / Folder
    'profile': f'{ICONS_DIR}/img_5482.png',    # User avatar
    'job': f'{ICONS_DIR}/img_1971.png',        # Briefcase
    'career': f'{ICONS_DIR}/img_5235.png',     # Compass
    'check': f'{ICONS_DIR}/img_4229.png',      # Checkmark circle
    'code': f'{ICONS_DIR}/img_4225.png',       # Code </>
    'gears': f'{ICONS_DIR}/img_6234.png',      # Gears / Backend
    'db': f'{ICONS_DIR}/img_5014.png',         # Database cylinder
    'mobile': f'{ICONS_DIR}/img_2330.png',     # Phone
    'design': f'{ICONS_DIR}/img_4611.png',     # Palette
    'book': f'{ICONS_DIR}/img_2753.png',       # Book / Docs
    'alert': f'{ICONS_DIR}/img_5312.png',      # Warning triangle
    'question': f'{ICONS_DIR}/img_7165.png',   # Question circle
    'layers': f'{ICONS_DIR}/img_6739.png',     # Layers / Scattered
    'clock': f'{ICONS_DIR}/img_6042.png',      # Clock / Tracking
    'guide': f'{ICONS_DIR}/img_6988.png',      # Compass / Guidance
}

SCREENSHOT_LOGIN = f'{ICONS_DIR}/img_104002.png'
SCREENSHOT_HOME = f'{ICONS_DIR}/img_127564.png'
SCREENSHOT_JOBS = f'{ICONS_DIR}/img_125274.png'
SCREENSHOT_SCHEMES = f'{ICONS_DIR}/img_120183.png'
SCREENSHOT_AI = f'{ICONS_DIR}/img_191701.png'
SCREENSHOT_WALLET = f'{ICONS_DIR}/img_67103.png'
SCREENSHOT_EXAMS = f'{ICONS_DIR}/img_123222.png'
LOGO_ROHINI = f'{ICONS_DIR}/slide1_pic_9.png'
LOGO_TEMPLE = f'{ICONS_DIR}/slide1_pic_3.png'

# ==============================================================================
# CORE HELPER FUNCTIONS WITH ACCURATE ALIGNMENT & PADDING
# ==============================================================================

def add_header(slide, title_text):
    """Clean, consistent header aligned with 0.6 inch (548640 EMU) left margin."""
    tb = slide.shapes.add_textbox(548640, 380000, 11094720, 750000)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_top = 0
    tf.margin_right = 0
    tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.name = "Times New Roman"
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = C_NAVY

def add_footer(slide, slide_num):
    """Subtle, perfectly aligned footer bar and slide number."""
    tb1 = slide.shapes.add_textbox(548640, 6420000, 8000000, 260000)
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    tf1.margin_left = 0
    tf1.margin_top = 0
    tf1.margin_right = 0
    tf1.margin_bottom = 0
    p1 = tf1.paragraphs[0]
    p1.text = "CIVORA  |  Smart Government Scheme & Career Guidance System"
    p1.font.name = "Times New Roman"
    p1.font.size = Pt(10)
    p1.font.bold = True
    p1.font.color.rgb = C_MUTED
    
    tb2 = slide.shapes.add_textbox(10643360, 6420000, 1000000, 260000)
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = 0
    tf2.margin_top = 0
    tf2.margin_right = 0
    tf2.margin_bottom = 0
    p2 = tf2.paragraphs[0]
    p2.text = str(slide_num)
    p2.alignment = PP_ALIGN.RIGHT
    p2.font.name = "Times New Roman"
    p2.font.size = Pt(10)
    p2.font.bold = True
    p2.font.color.rgb = C_MUTED

def create_card(slide, left, top, width, height, bg_color=C_WHITE, line_color=C_BORDER):
    """Creates a beautifully elevated rounded container card."""
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = bg_color
    card.line.color.rgb = line_color
    card.line.width = 12700
    card._element.spPr.append(parse_xml(SHADOW_XML))
    return card

def create_circle_icon(slide, cx, cy, size, icon_path=None, bg_color=C_TEAL):
    """Creates a circular icon badge with centered icon."""
    circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, cx, cy, size, size)
    circle.fill.solid()
    circle.fill.fore_color.rgb = bg_color
    circle.line.color.rgb = bg_color
    circle.line.width = 12700
    if icon_path and os.path.exists(icon_path):
        pad = int(size * 0.22)
        slide.shapes.add_picture(icon_path, cx + pad, cy + pad, size - 2 * pad, size - 2 * pad)
    return circle

def add_clean_bullet_list(tf, items, font_size=Pt(13.5), space_after=Pt(8), bold=False):
    """Renders crystal-clear bullet points without corrupting encoding."""
    for i, item in enumerate(items):
        p = tf.add_paragraph() if i > 0 or len(tf.paragraphs[0].text) > 0 else tf.paragraphs[0]
        p.text = chr(8226) + "  " + item
        p.font.name = "Times New Roman"
        p.font.size = font_size
        p.font.bold = bold
        p.font.color.rgb = C_BODY
        p.space_after = space_after

# ==============================================================================
# SLIDE BUILDERS (BEAUTIFULLY ALIGNED & FORMATTED)
# ==============================================================================

def build_title_slide(slide):
    """
    Slide 1: College Header, Dept, Project Title & Subtitle, Team & Guide in balanced cards.
    Fixes the massive whitespace string prefixes and messy overlapping labels.
    """
    # Background subtle decorative gradient-like circles
    c1 = slide.shapes.add_shape(MSO_SHAPE.OVAL, 8500000, -800000, 5000000, 5000000)
    c1.fill.solid()
    c1.fill.fore_color.rgb = C_LIGHT_TEAL
    c1.line.color.rgb = C_LIGHT_TEAL

    c2 = slide.shapes.add_shape(MSO_SHAPE.OVAL, 9600000, 3600000, 3800000, 3800000)
    c2.fill.solid()
    c2.fill.fore_color.rgb = RGBColor(0xFE, 0xF3, 0xC7) # Warm subtle accent
    c2.line.color.rgb = RGBColor(0xFE, 0xF3, 0xC7)

    # Rohini College Logo Header (Centered)
    logo_w = 6400000
    logo_h = 1536000
    logo_left = int((12192000 - logo_w) / 2)
    logo_top = 180000
    if os.path.exists(LOGO_ROHINI):
        slide.shapes.add_picture(LOGO_ROHINI, logo_left, logo_top, logo_w, logo_h)

    # Department Banner (Centered)
    tb_dept = slide.shapes.add_textbox(1000000, 1850000, 10192000, 380000)
    tf_dept = tb_dept.text_frame
    tf_dept.word_wrap = True
    tf_dept.margin_left = 0
    tf_dept.margin_top = 0
    tf_dept.margin_right = 0
    tf_dept.margin_bottom = 0
    p_dept = tf_dept.paragraphs[0]
    p_dept.text = "DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING"
    p_dept.alignment = PP_ALIGN.CENTER
    p_dept.font.name = "Times New Roman"
    p_dept.font.size = Pt(17)
    p_dept.font.bold = True
    p_dept.font.color.rgb = RGBColor(0x00, 0x20, 0x60)

    # Title Card (CIVORA with temple icon badge)
    create_card(slide, 1200000, 2380000, 9792000, 1880000)
    
    # Temple Icon badge on left of title card
    create_circle_icon(slide, 1500000, 2680000, 1280000, LOGO_TEMPLE, C_TEAL)

    # Main Project Title
    tb_title = slide.shapes.add_textbox(3000000, 2550000, 7700000, 800000)
    tf_title = tb_title.text_frame
    tf_title.word_wrap = True
    tf_title.margin_left = 0
    tf_title.margin_top = 0
    tf_title.margin_right = 0
    tf_title.margin_bottom = 0
    p_t = tf_title.paragraphs[0]
    p_t.text = "CIVORA"
    p_t.font.name = "Times New Roman"
    p_t.font.size = Pt(44)
    p_t.font.bold = True
    p_t.font.color.rgb = C_NAVY

    # Subtitle
    tb_sub = slide.shapes.add_textbox(3000000, 3400000, 7700000, 650000)
    tf_sub = tb_sub.text_frame
    tf_sub.word_wrap = True
    tf_sub.margin_left = 0
    tf_sub.margin_top = 0
    tf_sub.margin_right = 0
    tf_sub.margin_bottom = 0
    p_sub = tf_sub.paragraphs[0]
    p_sub.text = "Smart Government Scheme & Career Guidance System"
    p_sub.font.name = "Times New Roman"
    p_sub.font.size = Pt(21)
    p_sub.font.bold = True
    p_sub.font.color.rgb = C_TEAL

    # Bottom Grid: Left Card (Project Guide), Right Card (Presented By)
    card_w = 4750000
    card_h = 2050000
    y_cards = 4480000
    left_guide = 1200000
    left_team = 6242000

    # Project Guide Card
    create_card(slide, left_guide, y_cards, card_w, card_h)
    tb_guide = slide.shapes.add_textbox(left_guide + 280000, y_cards + 220000, card_w - 560000, card_h - 440000)
    tf_g = tb_guide.text_frame
    tf_g.word_wrap = True
    tf_g.margin_left = 0
    tf_g.margin_top = 0
    tf_g.margin_right = 0
    tf_g.margin_bottom = 0
    
    p_g_head = tf_g.paragraphs[0]
    p_g_head.text = "PROJECT GUIDE"
    p_g_head.font.name = "Times New Roman"
    p_g_head.font.size = Pt(13)
    p_g_head.font.bold = True
    p_g_head.font.color.rgb = C_ORANGE
    p_g_head.space_after = Pt(10)

    p_g_name = tf_g.add_paragraph()
    p_g_name.text = "Mrs. M. LOURDHU SHOBANA, M.E.,"
    p_g_name.font.name = "Times New Roman"
    p_g_name.font.size = Pt(16.5)
    p_g_name.font.bold = True
    p_g_name.font.color.rgb = C_NAVY
    p_g_name.space_after = Pt(4)

    p_g_desig = tf_g.add_paragraph()
    p_g_desig.text = "Assistant Professor\nDepartment of Computer Science and Engineering"
    p_g_desig.font.name = "Times New Roman"
    p_g_desig.font.size = Pt(12.5)
    p_g_desig.font.color.rgb = C_BODY

    # Team Members Card
    create_card(slide, left_team, y_cards, card_w, card_h)
    tb_team = slide.shapes.add_textbox(left_team + 280000, y_cards + 200000, card_w - 560000, card_h - 400000)
    tf_team = tb_team.text_frame
    tf_team.word_wrap = True
    tf_team.margin_left = 0
    tf_team.margin_top = 0
    tf_team.margin_right = 0
    tf_team.margin_bottom = 0

    p_t_head = tf_team.paragraphs[0]
    p_t_head.text = "PRESENTED BY"
    p_t_head.font.name = "Times New Roman"
    p_t_head.font.size = Pt(13)
    p_t_head.font.bold = True
    p_t_head.font.color.rgb = C_ORANGE
    p_t_head.space_after = Pt(6)

    members = [
        ("Sakthi Priya", "963324104102"),
        ("Sharuka Saraswathy", "963324104105"),
        ("Sri Mathumitha", "963324104111"),
        ("Subiksha", "963324104112")
    ]
    for m_name, m_reg in members:
        p_m = tf_team.add_paragraph()
        p_m.text = f"{m_name}  ({m_reg})"
        p_m.font.name = "Times New Roman"
        p_m.font.size = Pt(13)
        p_m.font.bold = True
        p_m.font.color.rgb = C_BODY
        p_m.space_after = Pt(3)


def build_split_overview_slide(slide, title, slide_num, paragraphs_or_bullets, right_cards):
    """
    Slide 2, 6, 10: Left Card (Content) + Right 3 Feature Cards (Properly Centered Text).
    Fixes the baseline misalignment between circular icons and card labels.
    """
    add_header(slide, title)
    add_footer(slide, slide_num)

    # Left Container Card
    create_card(slide, 548640, 1380000, 6949440, 4780000)
    tb = slide.shapes.add_textbox(914400, 1680000, 6217920, 4200000)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_top = 0
    tf.margin_right = 0
    tf.margin_bottom = 0

    if isinstance(paragraphs_or_bullets, list):
        for i, item in enumerate(paragraphs_or_bullets):
            p = tf.add_paragraph() if i > 0 else tf.paragraphs[0]
            if item.startswith("HEADING:"):
                p.text = item.replace("HEADING:", "").strip()
                p.font.name = "Times New Roman"
                p.font.size = Pt(15.5)
                p.font.bold = True
                p.font.color.rgb = C_NAVY
                p.space_after = Pt(14)
                p.line_spacing = 1.3
            else:
                p.text = chr(8226) + "  " + item
                p.font.name = "Times New Roman"
                p.font.size = Pt(14)
                p.font.bold = False
                p.font.color.rgb = C_BODY
                p.space_after = Pt(12)
                p.line_spacing = 1.25
    else:
        # Long text string
        paras = paragraphs_or_bullets.split("\n\n")
        for i, para in enumerate(paras):
            p = tf.add_paragraph() if i > 0 else tf.paragraphs[0]
            p.text = para.strip()
            p.alignment = PP_ALIGN.JUSTIFY
            p.font.name = "Times New Roman"
            p.font.size = Pt(15)
            p.font.bold = False
            p.font.color.rgb = C_BODY
            p.line_spacing = 1.35
            p.space_after = Pt(14)

    # Right 3 Feature Cards
    card_h = 1420000
    y_tops = [1380000, 3060000, 4740000]
    for i, (card_title, icon_path) in enumerate(right_cards[:3]):
        y = y_tops[i]
        create_card(slide, 7955280, y, 3685032, card_h)
        
        # Center circle icon vertically in card
        icon_size = 760000
        icon_top = y + int((card_h - icon_size) / 2)
        create_circle_icon(slide, 8250000, icon_top, icon_size, icon_path, C_TEAL)
        
        # Center title vertically in card
        tb_rc = slide.shapes.add_textbox(9220000, y, 2300000, card_h)
        tf_rc = tb_rc.text_frame
        tf_rc.word_wrap = True
        tf_rc.margin_left = 0
        tf_rc.margin_top = 0
        tf_rc.margin_right = 0
        tf_rc.margin_bottom = 0
        tf_rc.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_rc = tf_rc.paragraphs[0]
        p_rc.text = card_title
        p_rc.font.name = "Times New Roman"
        p_rc.font.size = Pt(17.5)
        p_rc.font.bold = True
        p_rc.font.color.rgb = C_NAVY


def build_horizontal_rows_slide(slide, title, slide_num, rows_data):
    """
    Slide 3, 5, 21, 23: 5 Distinct Rows with perfectly vertically centered icons and text.
    Eliminates awkward gaps and vertically aligns title + description columns.
    """
    add_header(slide, title)
    add_footer(slide, slide_num)
    
    row_h = 860000
    y_tops = [1350000, 2330000, 3310000, 4290000, 5270000]
    
    for i, item in enumerate(rows_data[:5]):
        y = y_tops[i]
        create_card(slide, 548640, y, 11091672, row_h)
        
        # Circle Icon centered vertically
        icon_size = 560000
        icon_top = y + int((row_h - icon_size) / 2)
        create_circle_icon(slide, 780000, icon_top, icon_size, item.get('icon'), C_TEAL)
        
        # Row Title Column (Middle aligned)
        tb_t = slide.shapes.add_textbox(1520000, y, 2900000, row_h)
        tf_t = tb_t.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = 0
        tf_t.margin_top = 0
        tf_t.margin_right = 0
        tf_t.margin_bottom = 0
        tf_t.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_t = tf_t.paragraphs[0]
        p_t.text = item.get('title', '')
        p_t.font.name = "Times New Roman"
        p_t.font.size = Pt(15.5)
        p_t.font.bold = True
        p_t.font.color.rgb = C_NAVY
        
        # Row Description Column (Middle aligned)
        tb_d = slide.shapes.add_textbox(4550000, y, 6800000, row_h)
        tf_d = tb_d.text_frame
        tf_d.word_wrap = True
        tf_d.margin_left = 0
        tf_d.margin_top = 0
        tf_d.margin_right = 0
        tf_d.margin_bottom = 0
        tf_d.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_d = tf_d.paragraphs[0]
        p_d.text = item.get('desc', '')
        p_d.font.name = "Times New Roman"
        p_d.font.size = Pt(13)
        p_d.font.bold = False
        p_d.font.color.rgb = C_BODY


def build_six_grid_slide(slide, title, slide_num, items_data):
    """
    Slide 4, 9, 28: 2 Rows x 3 Columns Cards.
    Properly padded card interior, generous space between icon and text.
    """
    add_header(slide, title)
    add_footer(slide, slide_num)
    
    xs = [548640, 4337304, 8125968]
    ys = [1420000, 3860000]
    w = 3514344
    h = 2260000
    
    for idx, item in enumerate(items_data[:6]):
        c_idx = idx % 3
        r_idx = idx // 3
        x = xs[c_idx]
        y = ys[r_idx]
        create_card(slide, x, y, w, h)
        
        # Circle Icon
        create_circle_icon(slide, x + 260000, y + 240000, 620000, item.get('icon'), C_TEAL)
        
        # Text Block
        tb = slide.shapes.add_textbox(x + 260000, y + 1020000, w - 520000, 1100000)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = 0
        tf.margin_top = 0
        tf.margin_right = 0
        tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = item.get('text', '')
        p.font.name = "Times New Roman"
        p.font.size = Pt(13.5)
        p.font.bold = False
        p.font.color.rgb = C_BODY
        p.line_spacing = 1.25


def build_three_column_cards(slide, title, slide_num, cols_data):
    """
    Slide 7, 8, 17: 3 Vertical Pillar Cards.
    Clean hierarchy: Top icon badge -> Title -> Clean bullet points with spacing.
    """
    add_header(slide, title)
    add_footer(slide, slide_num)
    
    xs = [548640, 4337304, 8125968]
    w = 3514344
    h = 4780000
    
    for idx, col in enumerate(cols_data[:3]):
        x = xs[idx]
        create_card(slide, x, 1380000, w, h)
        
        # Icon
        create_circle_icon(slide, x + 280000, 1680000, 750000, col.get('icon'), C_TEAL)
        
        # Pillar Title
        tb_t = slide.shapes.add_textbox(x + 280000, 2600000, w - 560000, 600000)
        tf_t = tb_t.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = 0
        tf_t.margin_top = 0
        tf_t.margin_right = 0
        tf_t.margin_bottom = 0
        p_t = tf_t.paragraphs[0]
        p_t.text = col.get('title', '')
        p_t.font.name = "Times New Roman"
        p_t.font.size = Pt(18)
        p_t.font.bold = True
        p_t.font.color.rgb = C_NAVY
        
        # Pillar Bullets
        tb_b = slide.shapes.add_textbox(x + 280000, 3280000, w - 560000, 2650000)
        tf_b = tb_b.text_frame
        tf_b.word_wrap = True
        tf_b.margin_left = 0
        tf_b.margin_top = 0
        tf_b.margin_right = 0
        tf_b.margin_bottom = 0
        add_clean_bullet_list(tf_b, col.get('bullets', []), font_size=Pt(13), space_after=Pt(8))


def build_two_column_cards(slide, title, slide_num, col1_data, col2_data):
    """
    Slide 12, 16, 18, 22: 2 Generous Side-by-Side Cards.
    Badge pill + Large title + Formatted bullet list.
    """
    add_header(slide, title)
    add_footer(slide, slide_num)
    
    card_w = 5362956
    card_h = 4780000
    y_card = 1380000
    
    # Left Card
    create_card(slide, 548640, y_card, card_w, card_h)
    create_circle_icon(slide, 900000, y_card + 360000, 780000, col1_data.get('icon'), C_TEAL)
    
    tb_badge1 = slide.shapes.add_textbox(1850000, y_card + 360000, 3800000, 300000)
    tf_b1 = tb_badge1.text_frame
    tf_b1.word_wrap = True
    tf_b1.margin_left = 0
    tf_b1.margin_top = 0
    tf_b1.margin_right = 0
    tf_b1.margin_bottom = 0
    p = tf_b1.paragraphs[0]
    p.text = col1_data.get('badge', 'MODULE')
    p.font.name = "Times New Roman"
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = C_ORANGE
    
    tb_t1 = slide.shapes.add_textbox(1850000, y_card + 700000, 3800000, 480000)
    tf_t1 = tb_t1.text_frame
    tf_t1.word_wrap = True
    tf_t1.margin_left = 0
    tf_t1.margin_top = 0
    tf_t1.margin_right = 0
    tf_t1.margin_bottom = 0
    p = tf_t1.paragraphs[0]
    p.text = col1_data.get('title', '')
    p.font.name = "Times New Roman"
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = C_NAVY
    
    tb_b1 = slide.shapes.add_textbox(900000, y_card + 1400000, card_w - 700000, 3100000)
    tf_list1 = tb_b1.text_frame
    tf_list1.word_wrap = True
    tf_list1.margin_left = 0
    tf_list1.margin_top = 0
    tf_list1.margin_right = 0
    tf_list1.margin_bottom = 0
    add_clean_bullet_list(tf_list1, col1_data.get('bullets', []), font_size=Pt(13.5), space_after=Pt(9))
    
    # Right Card
    create_card(slide, 6277356, y_card, card_w, card_h)
    create_circle_icon(slide, 6628716, y_card + 360000, 780000, col2_data.get('icon'), C_TEAL)
    
    tb_badge2 = slide.shapes.add_textbox(7578716, y_card + 360000, 3800000, 300000)
    tf_b2 = tb_badge2.text_frame
    tf_b2.word_wrap = True
    tf_b2.margin_left = 0
    tf_b2.margin_top = 0
    tf_b2.margin_right = 0
    tf_b2.margin_bottom = 0
    p = tf_b2.paragraphs[0]
    p.text = col2_data.get('badge', 'MODULE')
    p.font.name = "Times New Roman"
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = C_ORANGE
    
    tb_t2 = slide.shapes.add_textbox(7578716, y_card + 700000, 3800000, 480000)
    tf_t2 = tb_t2.text_frame
    tf_t2.word_wrap = True
    tf_t2.margin_left = 0
    tf_t2.margin_top = 0
    tf_t2.margin_right = 0
    tf_t2.margin_bottom = 0
    p = tf_t2.paragraphs[0]
    p.text = col2_data.get('title', '')
    p.font.name = "Times New Roman"
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = C_NAVY
    
    tb_b2 = slide.shapes.add_textbox(6628716, y_card + 1400000, card_w - 700000, 3100000)
    tf_list2 = tb_b2.text_frame
    tf_list2.word_wrap = True
    tf_list2.margin_left = 0
    tf_list2.margin_top = 0
    tf_list2.margin_right = 0
    tf_list2.margin_bottom = 0
    add_clean_bullet_list(tf_list2, col2_data.get('bullets', []), font_size=Pt(13.5), space_after=Pt(9))


def build_diagram_flow_slide(slide, title, slide_num, layers_data):
    """
    Slide 14, 20: 4 System Architecture / Data Flow horizontal cards.
    """
    add_header(slide, title)
    add_footer(slide, slide_num)
    
    row_h = 1080000
    y_tops = [1350000, 2580000, 3810000, 5040000]
    
    for idx, layer in enumerate(layers_data[:4]):
        y = y_tops[idx]
        create_card(slide, 548640, y, 11091672, row_h)
        
        # Center circle icon vertically in row
        icon_size = 680000
        icon_top = y + int((row_h - icon_size) / 2)
        create_circle_icon(slide, 780000, icon_top, icon_size, layer.get('icon'), C_TEAL)
        
        # Layer Title (Vertically centered)
        tb_t = slide.shapes.add_textbox(1620000, y, 3200000, row_h)
        tf_t = tb_t.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = 0
        tf_t.margin_top = 0
        tf_t.margin_right = 0
        tf_t.margin_bottom = 0
        tf_t.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_t = tf_t.paragraphs[0]
        p_t.text = layer.get('title', '')
        p_t.font.name = "Times New Roman"
        p_t.font.size = Pt(16)
        p_t.font.bold = True
        p_t.font.color.rgb = C_NAVY
        
        # Layer Description (Vertically centered)
        tb_d = slide.shapes.add_textbox(4950000, y, 6400000, row_h)
        tf_d = tb_d.text_frame
        tf_d.word_wrap = True
        tf_d.margin_left = 0
        tf_d.margin_top = 0
        tf_d.margin_right = 0
        tf_d.margin_bottom = 0
        tf_d.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_d = tf_d.paragraphs[0]
        p_d.text = layer.get('desc', '')
        p_d.font.name = "Times New Roman"
        p_d.font.size = Pt(13)
        p_d.font.bold = False
        p_d.font.color.rgb = C_BODY
        p_d.line_spacing = 1.25


def build_tech_stack_rows(slide, title, slide_num, tech_items):
    """
    Slide 13: 7 Tech Stack Layers.
    Perfect vertical centering, unified margins, crisp typography.
    """
    add_header(slide, title)
    add_footer(slide, slide_num)
    
    row_h = 630000
    y_tops = [1350000, 2050000, 2750000, 3450000, 4150000, 4850000, 5550000]
    
    for idx, item in enumerate(tech_items[:7]):
        y = y_tops[idx]
        create_card(slide, 548640, y, 11091672, row_h)
        
        # Center circle icon vertically in row
        icon_size = 440000
        icon_top = y + int((row_h - icon_size) / 2)
        create_circle_icon(slide, 750000, icon_top, icon_size, item.get('icon'), C_TEAL)
        
        # Category Column (Vertically centered)
        tb_cat = slide.shapes.add_textbox(1350000, y, 3200000, row_h)
        tf_cat = tb_cat.text_frame
        tf_cat.word_wrap = True
        tf_cat.margin_left = 0
        tf_cat.margin_top = 0
        tf_cat.margin_right = 0
        tf_cat.margin_bottom = 0
        tf_cat.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_cat = tf_cat.paragraphs[0]
        p_cat.text = item.get('category', '')
        p_cat.font.name = "Times New Roman"
        p_cat.font.size = Pt(15)
        p_cat.font.bold = True
        p_cat.font.color.rgb = C_NAVY
        
        # Technology Details (Vertically centered)
        tb_tech = slide.shapes.add_textbox(4700000, y, 6700000, row_h)
        tf_tech = tb_tech.text_frame
        tf_tech.word_wrap = True
        tf_tech.margin_left = 0
        tf_tech.margin_top = 0
        tf_tech.margin_right = 0
        tf_tech.margin_bottom = 0
        tf_tech.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_tech = tf_tech.paragraphs[0]
        p_tech.text = item.get('tech', '')
        p_tech.font.name = "Times New Roman"
        p_tech.font.size = Pt(13.5)
        p_tech.font.bold = False
        p_tech.font.color.rgb = C_BODY


def build_ten_feature_grid(slide, title, slide_num, items_data):
    """
    Slide 15: 2 Rows x 5 Columns System Modules Grid.
    Clean card proportion, icon centered horizontally, title and description legible.
    """
    add_header(slide, title)
    add_footer(slide, slide_num)
    
    xs = [548640, 2821838, 5095037, 7368235, 9641434]
    ys = [1420000, 3860000]
    w = 1998878
    h = 2260000
    
    for idx, item in enumerate(items_data[:10]):
        c_idx = idx % 5
        r_idx = idx // 5
        x = xs[c_idx]
        y = ys[r_idx]
        create_card(slide, x, y, w, h)
        
        # Center circle icon horizontally inside card
        icon_size = 620000
        icon_left = x + int((w - icon_size) / 2)
        create_circle_icon(slide, icon_left, y + 200000, icon_size, item.get('icon'), C_TEAL)
        
        # Title (Centered)
        tb_t = slide.shapes.add_textbox(x + 100000, y + 960000, w - 200000, 420000)
        tf_t = tb_t.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = 0
        tf_t.margin_top = 0
        tf_t.margin_right = 0
        tf_t.margin_bottom = 0
        p_t = tf_t.paragraphs[0]
        p_t.text = item.get('title', '')
        p_t.alignment = PP_ALIGN.CENTER
        p_t.font.name = "Times New Roman"
        p_t.font.size = Pt(13.5)
        p_t.font.bold = True
        p_t.font.color.rgb = C_NAVY
        
        # Description (Centered)
        tb_d = slide.shapes.add_textbox(x + 100000, y + 1420000, w - 200000, 720000)
        tf_d = tb_d.text_frame
        tf_d.word_wrap = True
        tf_d.margin_left = 0
        tf_d.margin_top = 0
        tf_d.margin_right = 0
        tf_d.margin_bottom = 0
        p_d = tf_d.paragraphs[0]
        p_d.text = item.get('desc', '')
        p_d.alignment = PP_ALIGN.CENTER
        p_d.font.name = "Times New Roman"
        p_d.font.size = Pt(11)
        p_d.font.bold = False
        p_d.font.color.rgb = C_MUTED


def build_table_slide(slide, title, slide_num, headers, rows):
    """
    Slide 26, 27: Executive Data Table with centered header cells and vertically centered data rows.
    """
    add_header(slide, title)
    add_footer(slide, slide_num)
    
    num_rows = len(rows) + 1
    num_cols = len(headers)
    tbl_shape = slide.shapes.add_table(num_rows, num_cols, 548640, 1420000, 11091672, 4700000)
    table = tbl_shape.table
    
    # Custom tuned column widths
    if num_cols == 5:
        if "Test ID" in headers[0]:
            col_widths = [1400000, 2200000, 3900000, 2200000, 1391672]
        else:
            col_widths = [2400000, 2400000, 2600000, 2200000, 1491672]
        for c_idx, w in enumerate(col_widths):
            table.columns[c_idx].width = w

    # Format Header Row
    for c_idx, h_text in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h_text
        p.alignment = PP_ALIGN.CENTER
        p.font.name = "Times New Roman"
        p.font.size = Pt(13.5)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
    
    # Format Data Rows
    for r_idx, row_data in enumerate(rows):
        bg = C_WHITE if r_idx % 2 == 0 else C_ROW_ALT
        for c_idx, val in enumerate(row_data):
            cell = table.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = str(val)
            p.font.name = "Times New Roman"
            p.font.size = Pt(12)
            
            # Alignments: ID and Status centered; descriptions left-aligned
            if c_idx in [0, len(row_data) - 1]:
                p.alignment = PP_ALIGN.CENTER
            else:
                p.alignment = PP_ALIGN.LEFT
            
            # Semantic highlight colors
            if "PASS" in str(val) or "EXCELLENT" in str(val):
                p.font.bold = True
                p.font.color.rgb = C_GREEN
            elif c_idx == 0:
                p.font.bold = True
                p.font.color.rgb = C_NAVY
            else:
                p.font.bold = False
                p.font.color.rgb = C_BODY


def build_references_grid(slide, title, slide_num, ref_items):
    """
    Slide 29: 4 Rows x 2 Columns Reference Cards.
    """
    add_header(slide, title)
    add_footer(slide, slide_num)
    
    card_w = 5362956
    card_h = 1000000
    xs = [548640, 6277356]
    y_tops = [1380000, 2580000, 3780000, 4980000]
    
    for idx, ref in enumerate(ref_items[:8]):
        c_idx = idx % 2
        r_idx = idx // 2
        x = xs[c_idx]
        y = y_tops[r_idx]
        create_card(slide, x, y, card_w, card_h)
        
        # Center circle icon vertically in card
        icon_size = 560000
        icon_top = y + int((card_h - icon_size) / 2)
        create_circle_icon(slide, x + 240000, icon_top, icon_size, ref.get('icon'), C_TEAL)
        
        # Text block (Title + Detail)
        tb = slide.shapes.add_textbox(x + 940000, y, card_w - 1100000, card_h)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = 0
        tf.margin_top = 0
        tf.margin_right = 0
        tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        
        p = tf.paragraphs[0]
        p.text = ref.get('title', '')
        p.font.name = "Times New Roman"
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = C_NAVY
        p.space_after = Pt(3)
        
        if ref.get('detail'):
            p2 = tf.add_paragraph()
            p2.text = ref.get('detail')
            p2.font.name = "Times New Roman"
            p2.font.size = Pt(11)
            p2.font.bold = False
            p2.font.color.rgb = C_MUTED


def build_screenshot_slide(slide, title, slide_num, img_paths):
    """
    Slide 24 & 25: Screenshots with pristine aspect ratios and balanced framing.
    """
    add_header(slide, title)
    add_footer(slide, slide_num)
    
    if len(img_paths) == 1:
        # 16:9 Web Application Screenshot
        card_w = 8900000
        card_h = 4780000
        card_x = int((12192000 - card_w) / 2)
        card_y = 1380000
        create_card(slide, card_x, card_y, card_w, card_h)
        
        if os.path.exists(img_paths[0]):
            img_w = 8600000
            img_h = 4500000
            img_x = int((12192000 - img_w) / 2)
            img_y = card_y + int((card_h - img_h) / 2)
            slide.shapes.add_picture(img_paths[0], img_x, img_y, img_w, img_h)

    elif len(img_paths) == 3:
        # 3 Mobile screens side by side
        img_w = 2450000
        img_h = 4650000
        y_img = 1420000
        xs = [1700000, 4871000, 8042000]
        
        for i, path in enumerate(img_paths):
            if os.path.exists(path):
                # Backing frame
                create_card(slide, xs[i] - 120000, y_img - 60000, img_w + 240000, img_h + 120000)
                slide.shapes.add_picture(path, xs[i], y_img, img_w, img_h)


def build_thank_you_slide(slide):
    """
    Slide 30: Executive Thank You slide with centered cards and decorative motifs.
    """
    # Background subtle decorative circles
    c1 = slide.shapes.add_shape(MSO_SHAPE.OVAL, 8778240, 2926080, 4572000, 4572000)
    c1.fill.solid()
    c1.fill.fore_color.rgb = C_LIGHT_TEAL
    c1.line.color.rgb = C_LIGHT_TEAL

    c2 = slide.shapes.add_shape(MSO_SHAPE.OVAL, -663575, -1236345, 4572000, 4572000)
    c2.fill.solid()
    c2.fill.fore_color.rgb = C_LIGHT_TEAL
    c2.line.color.rgb = C_LIGHT_TEAL

    # Center card
    card_w = 7600000
    card_h = 3200000
    card_x = int((12192000 - card_w) / 2)
    card_y = int((6858000 - card_h) / 2)
    create_card(slide, card_x, card_y, card_w, card_h)

    # Text Frame inside card
    tb = slide.shapes.add_textbox(card_x, card_y, card_w, card_h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_top = 0
    tf.margin_right = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE

    p1 = tf.paragraphs[0]
    p1.text = "THANK YOU"
    p1.alignment = PP_ALIGN.CENTER
    p1.font.name = "Times New Roman"
    p1.font.size = Pt(46)
    p1.font.bold = True
    p1.font.color.rgb = C_NAVY
    p1.space_after = Pt(12)

    p2 = tf.add_paragraph()
    p2.text = "CIVORA  |  Smart Government Scheme & Career Guidance System"
    p2.alignment = PP_ALIGN.CENTER
    p2.font.name = "Times New Roman"
    p2.font.size = Pt(16.5)
    p2.font.bold = True
    p2.font.color.rgb = C_TEAL
    p2.space_after = Pt(8)

    p3 = tf.add_paragraph()
    p3.text = "Questions & Feedback Welcome"
    p3.alignment = PP_ALIGN.CENTER
    p3.font.name = "Times New Roman"
    p3.font.size = Pt(14)
    p3.font.bold = False
    p3.font.color.rgb = C_MUTED
