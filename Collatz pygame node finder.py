import pygame
import sys

# Initialize Pygame
pygame.init()

# Window Configuration
SCREEN_WIDTH = 1300
SCREEN_HEIGHT = 750
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Collatz Complete Graph & Sequence Pipeline")
clock = pygame.time.Clock()

# Color Palette
COLOR_BG = (10, 15, 25)           # Deep space blue
COLOR_PANEL = (18, 24, 38)        # Darker contrast panel
COLOR_TEXT = (220, 220, 230)       # Clean white
COLOR_GRID = (35, 45, 65)          # Muted grid lines
COLOR_TREE_1 = (70, 80, 100)       # Muted unselected towers
COLOR_ACTIVE_PATH = (0, 255, 128)  # Neon Green (Reverse trace steps)
COLOR_ROOT_NODE = (255, 215, 0)    # Gold (The true start Root Node)

# Font Setup
font_small = pygame.font.SysFont("Courier", 12)
font_bold = pygame.font.SysFont("Courier", 15, bold=True)
font_title = pygame.font.SysFont("Courier", 22, bold=True)

# Application Navigation and Selection State
start_index = 1
selected_number = None
trace_path = []         # Ordered steps found during reverse tracking
trace_set = set()       # For constant time rendering lookup
found_root_node = None
unified_sequence_list = []  # Full path from the correct origin point down to 1

# Scroll state for the margin panel
margin_scroll_y = 0
ITEM_HEIGHT = 24
MARGIN_HEADER_OFFSET = 65

def find_true_root_node(target):
    """
    Executes the reverse algorithm logic step-by-step.
    Ensures it always finds the LOWEST ODD multiple of 3 in the sequence.
    """
    if target <= 0:
        return [], None
        
    n = target
    path = [n]
    
    iterations = 0
    while iterations < 200:
        iterations += 1
        
        # RULE A: If it's divisible by 3, drain evens down to find lowest odd root base
        if n % 3 == 0:
            if n % 2 == 0:
                n = n // 2
                path.append(n)
                continue
            else:
                return path, n
                
        # RULE B: Inverse odd path logic step
        if ((n - 1) % 3 == 0) and (((n - 1) // 3) % 2 != 0):
            n = (n - 1) // 3
            path.append(n)
        else:
            # RULE C: Climb the vertical column towers
            n = n * 2
            path.append(n)
            
    root_id = n
    while root_id % 2 == 0:
        root_id //= 2
    return path, root_id

def get_forward_sequence(n):
    """Returns the ordered list of numbers in the forward Collatz sequence to 1."""
    if n <= 0:
        return []
    seq = [n]
    current = n
    iterations = 0
    while current != 1 and iterations < 1000:
        if current % 2 == 0:
            current = current // 2
        else:
            current = 3 * current + 1
        seq.append(current)
        iterations += 1
    return seq

def determine_pipeline_origin(target, root_node):
    """
    Determines sequence origin using a strict dual-case logic filter:
    CASE 1: Target sits directly inside the root node's vertical tower -> Start from Target.
    CASE 2: Target is outside the root node's tower -> Start from Root Node.
    """
    if not root_node:
        return target
        
    # Check if target is in the root node's tower by draining trailing evens
    temp = target
    while temp > root_node and temp % 2 == 0:
        temp //= 2
        
    if temp == root_node:
        return target
    else:
        return root_node

def teleport_to_number(n):
    """Adjusts the grid view base-line index to bring the target number into view."""
    global start_index
    if n <= 0:
        return
    
    odd_base = n
    while odd_base % 2 == 0:
        odd_base //= 2
        
    target_start = odd_base - 8
    if target_start % 2 == 0:
        target_start -= 1
    start_index = max(1, target_start)

def draw_margin_panel(mouse_pos, clicked):
    """Renders the scrollable sequence path list in the left margin."""
    global selected_number, trace_path, trace_set, found_root_node, unified_sequence_list, margin_scroll_y
    
    panel_width = 260
    # Clear panel background area completely
    pygame.draw.rect(screen, COLOR_PANEL, (0, 0, panel_width, SCREEN_HEIGHT))
    
    if not unified_sequence_list:
        lbl_title = font_bold.render("PIPELINE MARGIN PATH", True, COLOR_TEXT)
        screen.blit(lbl_title, (15, 25))
        lbl_empty = font_small.render("Click a graph node", True, (100, 110, 130))
        screen.blit(lbl_empty, (15, 60))
        lbl_empty2 = font_small.render("to populate path...", True, (100, 110, 130))
        screen.blit(lbl_empty2, (15, 80))
        pygame.draw.line(screen, COLOR_GRID, (panel_width, 0), (panel_width, SCREEN_HEIGHT), 2)
        return

    # To keep items cleanly layered under the header, we utilize a subsurface or a clip area
    # Simple clip region restriction ensures numbers don't overlay into header space
    screen.set_clip(pygame.Rect(0, MARGIN_HEADER_OFFSET, panel_width, SCREEN_HEIGHT - MARGIN_HEADER_OFFSET))
    
    for idx, num in enumerate(unified_sequence_list):
        # Apply the tracking scrollwheel offset here
        item_y = MARGIN_HEADER_OFFSET + (idx * ITEM_HEIGHT) + margin_scroll_y
        
        # Performance optimization: skip rendering elements out of screen boundaries
        if item_y < MARGIN_HEADER_OFFSET - ITEM_HEIGHT:
            continue
        if item_y > SCREEN_HEIGHT:
            break
            
        item_rect = pygame.Rect(10, item_y, panel_width - 20, ITEM_HEIGHT - 4)
        is_hovered = item_rect.collidepoint(mouse_pos)
        
        if is_hovered:
            pygame.draw.rect(screen, (30, 50, 75), item_rect, 0, 4)
            if clicked:
                teleport_to_number(num)
                selected_number = num
                
                # Recalculate pipeline context for the newly targeted element
                trace_path, found_root_node = find_true_root_node(num)
                trace_set = set(trace_path)
                
                origin_anchor = determine_pipeline_origin(num, found_root_node)
                unified_sequence_list = get_forward_sequence(origin_anchor)
                margin_scroll_y = 0  # Reset scroll position for safety
                break
        elif num == selected_number:
            pygame.draw.rect(screen, (40, 55, 45), item_rect, 0, 4)
            pygame.draw.rect(screen, COLOR_ACTIVE_PATH, item_rect, 1, 4)
            
        # Index Label Counter
        step_lbl = font_small.render(f"[{idx}]", True, (120, 130, 150))
        screen.blit(step_lbl, (15, item_y + 2))
        
        # Color hierarchy labels
        if num == found_root_node:
            text_color = COLOR_ROOT_NODE
        elif num == selected_number:
            text_color = COLOR_ACTIVE_PATH
        else:
            text_color = COLOR_TEXT
            
        val_lbl = font_bold.render(str(num), True, text_color)
        screen.blit(val_lbl, (60, item_y + 1))
        
    # Reset clip to default fullscreen window scope
    screen.set_clip(None)
    
    # Redraw static clean solid header frame over everything
    pygame.draw.rect(screen, COLOR_PANEL, (0, 0, panel_width, MARGIN_HEADER_OFFSET))
    lbl_title = font_bold.render("PIPELINE MARGIN PATH", True, COLOR_TEXT)
    screen.blit(lbl_title, (15, 25))
    
    # Border pipeline separator line
    pygame.draw.line(screen, COLOR_GRID, (panel_width, 0), (panel_width, SCREEN_HEIGHT), 2)

def draw_header_bar():
    """Renders menu text and descriptors labels."""
    offset_x = 290
    title = font_title.render("COLLATZ UNIFIED NODE DETECTOR", True, COLOR_TEXT)
    screen.blit(title, (offset_x, 20))
    
    # Legends
    pygame.draw.rect(screen, COLOR_ACTIVE_PATH, (offset_x, 55, 12, 12))
    lbl_p = font_small.render("Sequence Element (Part of Root Stream)", True, COLOR_TEXT)
    screen.blit(lbl_p, (offset_x + 20, 53))
    
    pygame.draw.rect(screen, COLOR_ROOT_NODE, (offset_x + 280, 55, 12, 12))
    lbl_r = font_small.render("True Start Root Node (Lowest Odd Multiple of 3)", True, COLOR_TEXT)
    screen.blit(lbl_r, (offset_x + 300, 53))
    
    if selected_number:
        status = f"Target: {selected_number} | Pipeline Root Node: {found_root_node}"
        lbl_stat = font_bold.render(status, True, COLOR_ACTIVE_PATH)
        screen.blit(lbl_stat, (offset_x, 85))
        
    ctrls = "[Left/Right] Scroll Grid Base | [Mouse Wheel] Scroll Margin Panel | [Click] Select Node"
    lbl_ctrls = font_bold.render(ctrls, True, (110, 120, 145))
    screen.blit(lbl_ctrls, (offset_x, 112))

def main():
    global start_index, selected_number, trace_path, trace_set, found_root_node, unified_sequence_list, margin_scroll_y
    
    margin_left = 290
    base_y = 650
    column_width = 38
    spacing = 18
    max_columns = (SCREEN_WIDTH - margin_left - 30) // (column_width + spacing)
    
    running = True
    while running:
        screen.fill(COLOR_BG)
        mouse_pos = pygame.mouse.get_pos()
        clicked = False
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RIGHT:
                    start_index += 2
                elif event.key == pygame.K_LEFT and start_index > 1:
                    start_index -= 2
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    clicked = True
                # --- MOUSE WHEEL SCROLL EVENT HANDLERS ---
                elif event.button == 4: # Scroll Up Wheel
                    if mouse_pos[0] < margin_left:
                        margin_scroll_y = min(0, margin_scroll_y + ITEM_HEIGHT * 2)
                elif event.button == 5: # Scroll Down Wheel
                    if mouse_pos[0] < margin_left and unified_sequence_list:
                        # Max scroll bound calculated dynamically from overall path lengths
                        total_content_h = len(unified_sequence_list) * ITEM_HEIGHT
                        max_scroll = min(0, (SCREEN_HEIGHT - MARGIN_HEADER_OFFSET - 30) - total_content_h)
                        margin_scroll_y = max(max_scroll, margin_scroll_y - ITEM_HEIGHT * 2)

        # Render Interface Systems
        draw_margin_panel(mouse_pos, clicked)
        draw_header_bar()
        
        pygame.draw.line(screen, COLOR_GRID, (margin_left, base_y), (SCREEN_WIDTH - 30, base_y), 2)
        
        # Grid loop calculation passes
        for i in range(max_columns):
            odd_base = start_index + (i * 2)
            is_m3 = (odd_base % 3 == 0)
            col_x = margin_left + i * (column_width + spacing)
            
            # --- 1. BASE ODD NODE BOX ---
            node_rect = pygame.Rect(col_x, base_y + 5, column_width, 25)
            
            if clicked and node_rect.collidepoint(mouse_pos):
                selected_number = odd_base
                trace_path, found_root_node = find_true_root_node(odd_base)
                trace_set = set(trace_path)
                
                origin_anchor = determine_pipeline_origin(odd_base, found_root_node)
                unified_sequence_list = get_forward_sequence(origin_anchor)
                margin_scroll_y = 0  # Reset scroll for fresh selection
            
            is_in_pipeline = odd_base in unified_sequence_list or odd_base in trace_set
            is_this_root = (odd_base == found_root_node)
            
            if is_this_root:
                bg_color, border_color = (70, 60, 10), COLOR_ROOT_NODE
            elif is_in_pipeline:
                bg_color, border_color = (30, 60, 50), COLOR_ACTIVE_PATH
            else:
                bg_color, border_color = (20, 30, 50), COLOR_TREE_1
                
            pygame.draw.rect(screen, bg_color, node_rect)
            pygame.draw.rect(screen, border_color, node_rect, 3 if (is_in_pipeline or is_this_root) else 1)
            
            if is_m3:
                pygame.draw.line(screen, COLOR_ROOT_NODE if is_this_root else (120, 100, 30), 
                                 (col_x, base_y + 34), (col_x + column_width, base_y + 34), 3)
            if is_this_root:
                screen.blit(font_small.render("NODE", True, COLOR_ROOT_NODE), (col_x + 2, base_y + 38))
                
            txt_val = font_small.render(str(odd_base), True, COLOR_TEXT)
            screen.blit(txt_val, txt_val.get_rect(center=node_rect.center))
            
            # --- 2. EVEN VERTICAL TOWER COLUMNS ---
            current_even = odd_base * 2
            block_y = base_y - 21
            
            for tier in range(1, 24):
                if block_y < 150:
                    break
                    
                block_rect = pygame.Rect(col_x + 3, block_y, column_width - 6, 16)
                
                if clicked and block_rect.collidepoint(mouse_pos):
                    selected_number = current_even
                    trace_path, found_root_node = find_true_root_node(current_even)
                    trace_set = set(trace_path)
                    
                    origin_anchor = determine_pipeline_origin(current_even, found_root_node)
                    unified_sequence_list = get_forward_sequence(origin_anchor)
                    margin_scroll_y = 0  # Reset scroll for fresh selection
                        
                is_even_in_pipeline = current_even in unified_sequence_list or current_even in trace_set
                is_even_root = (current_even == found_root_node)
                
                if is_even_root:
                    block_color = COLOR_ROOT_NODE
                elif is_even_in_pipeline:
                    block_color = COLOR_ACTIVE_PATH
                else:
                    alpha = max(30, 160 - (tier * 6))
                    block_color = (alpha, alpha + 10, alpha + 25)
                    
                pygame.draw.rect(screen, block_color, block_rect)
                
                if current_even == selected_number:
                    pygame.draw.rect(screen, COLOR_TEXT, block_rect, 2)
                    
                if odd_base < 100 and tier <= 8:
                    text_display_color = COLOR_BG if (is_even_in_pipeline or is_even_root) else (130, 140, 160)
                    txt_even = font_small.render(str(current_even), True, text_display_color)
                    if block_rect.width >= txt_even.get_rect().width:
                        screen.blit(txt_even, txt_even.get_rect(center=block_rect.center))
                        
                current_even *= 2
                block_y -= 21
                
        pygame.display.flip()
        clock.tick(30)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
