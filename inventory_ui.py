# The debug menu and hotbar systems remain unchanged below this section.
import pygame
import inventory
from functools import lru_cache


BACKGROUND = (18, 23, 30)
PANEL_COLOR = (34, 42, 52)
SECTION_COLOR = (39, 49, 60)
ROW_COLOR = (51, 63, 75)
ROW_HOVER = (67, 82, 94)
BORDER_COLOR = (135, 151, 164)
WHITE = (240, 237, 218)
LIGHT_GRAY = (193, 203, 209)
MUTED_GRAY = (139, 153, 164)
ACCENT = (238, 195, 89)
CYAN = (115, 195, 207)
PLACE_BUTTON_COLOR = (66, 110, 101)
PLACE_BUTTON_HOVER_COLOR = (89, 145, 129)
PIN_BUTTON_COLOR = (65, 90, 114)
PIN_BUTTON_HOVER_COLOR = (87, 125, 151)

ROW_HEIGHT = 56
ROW_GAP = 7
_inventory_scroll = {"component": 0, "machine": 0}
_hover_animation = {}


@lru_cache(maxsize=32)
def _font(size, bold=False):
    """Reuse fonts instead of allocating several every rendered frame."""
    return pygame.font.SysFont("consolas", size, bold=bold)


def _color_mix(a, b, ratio):
    return tuple(int(x + (y - x) * ratio) for x, y in zip(a, b))


def _hover_level(key, active):
    """Subtle multi-frame hover animation (plus a pressed-in button effect)."""
    previous = _hover_animation.get(key, 0.0)
    level = previous + ((1.0 if active else 0.0) - previous) * 0.34
    _hover_animation[key] = level
    return level


def _fit_text(font, text, width):
    """Fit item names and descriptions without overlapping controls."""
    if width <= 0:
        return ""
    if font.size(text)[0] <= width:
        return text
    while text and font.size(text + "...")[0] > width:
        text = text[:-1]
    return text + "..." if text else ""


def _pixel_frame(screen, rect, fill, border=BORDER_COLOR, thickness=2,
                 shadow=True):
    """Hard rectangular edges, offset shadow and beveled pixel highlights."""
    if shadow:
        pygame.draw.rect(screen, (12, 15, 21), rect.move(4, 4))
    pygame.draw.rect(screen, fill, rect)
    pygame.draw.rect(screen, border, rect, thickness)
    inner = rect.inflate(-thickness * 2 - 2, -thickness * 2 - 2)
    if inner.width > 8 and inner.height > 8:
        pygame.draw.line(screen, (83, 101, 114), inner.topleft,
                         (inner.right, inner.top), 1)
        pygame.draw.line(screen, (83, 101, 114), inner.topleft,
                         (inner.left, inner.bottom), 1)
        pygame.draw.line(screen, (20, 27, 36),
                         (inner.left, inner.bottom), inner.bottomright, 1)
        pygame.draw.line(screen, (20, 27, 36),
                         (inner.right, inner.top), inner.bottomright, 1)


def _pixel_button(screen, rect, text, font, base, hover_color, key,
                  selected=False):
    mouse = pygame.mouse.get_pos()
    hovered = rect.collidepoint(mouse)
    pressed = hovered and pygame.mouse.get_pressed()[0]
    fade = _hover_level(key, hovered)
    current = _color_mix(base, hover_color, fade)
    if selected:
        current = _color_mix(current, (135, 108, 51), 0.65)

    pygame.draw.rect(screen, (13, 17, 23), rect.move(2, 3))
    pygame.draw.rect(screen, current, rect)
    pygame.draw.rect(screen, ACCENT if selected else BORDER_COLOR, rect, 2)
    if not pressed:
        pygame.draw.line(screen, (155, 174, 180),
                         (rect.x + 3, rect.y + 3),
                         (rect.right - 4, rect.y + 3), 1)
    else:
        pygame.draw.line(screen, (21, 28, 35),
                         (rect.x + 3, rect.y + 3),
                         (rect.right - 4, rect.y + 3), 2)
    text_surf = font.render(text, True, WHITE)
    screen.blit(text_surf, text_surf.get_rect(
        center=(rect.centerx, rect.centery + (2 if pressed else 0))))


def get_items_by_category(player_inventory, category):
    """Keep only currently owned valid items, in definition-file order."""
    owned = player_inventory.get_all_items()
    return [(key, owned[key], item)
            for key, item in inventory.item_definitions.items()
            if item.get("category") == category and owned.get(key, 0) > 0]


def get_inventory_layout(screen):
    """Panel and both section rectangles, shared by rendering and clicks."""
    width, height = screen if isinstance(screen, tuple) else screen.get_size()
    side_space = 28 if width < 900 else 80
    panel_width = min(1040, max(250, width - side_space))
    # Leave room below the window for the hotbar at all common resolutions.
    panel_height = min(690, max(240, height - 132))
    panel = pygame.Rect((width - panel_width) // 2,
                        max(8, (height - panel_height - 78) // 2),
                        panel_width, panel_height)
    margin = 16 if panel_width < 800 else 22
    gap = 12 if panel_width < 800 else 18
    section_width = (panel_width - 2 * margin - gap) // 2
    section_top = panel.y + 80
    section_height = max(95, panel.bottom - section_top - 54)
    components = pygame.Rect(panel.x + margin, section_top,
                             section_width, section_height)
    machines = pygame.Rect(components.right + gap, section_top,
                           section_width, section_height)
    return panel, components, machines


def _category_capacity(section_rect):
    top = section_rect.y + 56
    bottom = section_rect.bottom - 26
    return max(1, (max(0, bottom - top) + ROW_GAP) // (ROW_HEIGHT + ROW_GAP))


def get_category_rows(section_rect, player_inventory, category):
    """Visible item rows. Clamped scrolling applies to hitboxes and drawing."""
    items = get_items_by_category(player_inventory, category)
    capacity = _category_capacity(section_rect)
    max_scroll = max(0, len(items) - capacity)
    scroll = max(0, min(_inventory_scroll.get(category, 0), max_scroll))
    _inventory_scroll[category] = scroll
    left = section_rect.x + 9
    row_width = max(50, section_rect.width - 18)
    first_y = section_rect.y + 56
    return [(key, quantity, item,
             pygame.Rect(left, first_y + offset * (ROW_HEIGHT + ROW_GAP),
                         row_width, ROW_HEIGHT))
            for offset, (key, quantity, item) in enumerate(
                items[scroll:scroll + capacity])]


def scroll_inventory(screen, player_inventory, delta, mouse_pos):
    """Mouse wheel scrolls whichever category is under the pointer.

    Returns True only if the event was over a category panel.
    """
    _, components, machines = get_inventory_layout(screen)
    for area, category in ((components, "component"), (machines, "machine")):
        if not area.collidepoint(mouse_pos):
            continue
        count = len(get_items_by_category(player_inventory, category))
        capacity = _category_capacity(area)
        maximum = max(0, count - capacity)
        _inventory_scroll[category] = max(0, min(maximum,
            _inventory_scroll[category] - delta))
        return True
    return False


def get_place_button_rect(row_rect):
    width = 62 if row_rect.width < 300 else 72
    return pygame.Rect(row_rect.right - width - 7,
                       row_rect.centery - 16, width, 32)


def get_pin_button_rect(row_rect, has_place=False):
    width = 43 if row_rect.width < 300 else 52
    right = (get_place_button_rect(row_rect).left - 6
             if has_place else row_rect.right - 7)
    return pygame.Rect(right - width, row_rect.centery - 16, width, 32)


def handle_pin_click(screen, mouse_pos, player_inventory):
    _, components, machines = get_inventory_layout(screen)
    for section, category in ((components, "component"), (machines, "machine")):
        for item_key, quantity, _, row in get_category_rows(
                section, player_inventory, category):
            has_place = category == "machine" or item_key == "power_cable"
            if get_pin_button_rect(row, has_place).collidepoint(mouse_pos):
                return item_key
    return None


def handle_click(screen, mouse_pos, player_inventory):
    """Handle only existing placement controls (pinning is handled separately)."""
    _, components, machines = get_inventory_layout(screen)
    for section, category in ((machines, "machine"), (components, "component")):
        for item_key, _, _, row in get_category_rows(
                section, player_inventory, category):
            if (category == "machine" or item_key == "power_cable") and \
                    get_place_button_rect(row).collidepoint(mouse_pos):
                return item_key
    return None


def draw_item_row(screen, row_rect, item_key, item_info, quantity,
                  name_font, quantity_font, pinned_slots,
                  place_button_rect=None, button_font=None):
    mouse_pos = pygame.mouse.get_pos()
    hovered = row_rect.collidepoint(mouse_pos)
    fill = _color_mix(ROW_COLOR, ROW_HOVER,
                      _hover_level(("row", item_key), hovered))
    pygame.draw.rect(screen, (19, 25, 34), row_rect.move(2, 2))
    pygame.draw.rect(screen, fill, row_rect)
    pygame.draw.rect(screen, (90, 110, 121), row_rect, 1)
    if hovered:
        pygame.draw.rect(screen, CYAN, row_rect, 2)

    icon_size = 36 if row_rect.width < 300 else 40
    icon_rect = pygame.Rect(row_rect.x + 7,
                            row_rect.centery - icon_size // 2,
                            icon_size, icon_size)
    pygame.draw.rect(screen, (24, 32, 40), icon_rect)
    pygame.draw.rect(screen, (99, 121, 127), icon_rect, 1)
    draw_item_icon(screen, item_key, icon_rect.inflate(-6, -6))

    pin_rect = get_pin_button_rect(row_rect, place_button_rect is not None)
    is_pinned = item_key in pinned_slots
    _pixel_button(screen, pin_rect, "ON" if is_pinned and pin_rect.width < 50 else
                  "UNPIN" if is_pinned else "PIN",
                  _font(11 if pin_rect.width < 50 else 12, True),
                  PIN_BUTTON_COLOR, PIN_BUTTON_HOVER_COLOR,
                  ("pin", item_key), is_pinned)

    if place_button_rect is not None:
        _pixel_button(screen, place_button_rect,
                      "USE" if place_button_rect.width < 70 else "PLACE",
                      _font(12, True), PLACE_BUTTON_COLOR,
                      PLACE_BUTTON_HOVER_COLOR, ("place", item_key))

    text_left = icon_rect.right + 8
    available = max(0, pin_rect.left - text_left - 5)
    name = _fit_text(name_font, item_info.get("name", item_key), available)
    screen.blit(name_font.render(name, True, WHITE),
                (text_left, row_rect.y + 9))
    qty_label = _fit_text(quantity_font, f"x{quantity}", available)
    screen.blit(quantity_font.render(qty_label, True, ACCENT),
                (text_left, row_rect.y + 31))


def draw_category_section(screen, section_rect, title, category,
                          player_inventory, title_font, item_font,
                          quantity_font, small_font, button_font,
                          pinned_slots=()):
    _pixel_frame(screen, section_rect, SECTION_COLOR,
                 (116, 134, 149), 2, False)
    band = pygame.Rect(section_rect.x + 3, section_rect.y + 3,
                       section_rect.width - 6, 43)
    pygame.draw.rect(screen, (30, 39, 49), band)
    pygame.draw.line(screen, (108, 128, 139),
                     (band.left, band.bottom), (band.right, band.bottom), 2)
    label = title_font.render(title.upper(), True, WHITE)
    screen.blit(label, label.get_rect(midleft=(section_rect.x + 13,
                                             section_rect.y + 24)))
    items = get_items_by_category(player_inventory, category)
    count = len(items)
    count_surf = small_font.render(str(count), True, ACCENT)
    screen.blit(count_surf, count_surf.get_rect(midright=(
        section_rect.right - 14, section_rect.y + 24)))

    rows = get_category_rows(section_rect, player_inventory, category)
    if not rows:
        empty = small_font.render("NO ITEMS", True, MUTED_GRAY)
        screen.blit(empty, empty.get_rect(center=(section_rect.centerx,
                                                  section_rect.y + 106)))
        hint = small_font.render("F3: ADD TEST ITEMS", True, MUTED_GRAY)
        if hint.get_width() < section_rect.width - 10:
            screen.blit(hint, hint.get_rect(center=(section_rect.centerx,
                                                    section_rect.y + 132)))
    else:
        for item_key, quantity, item, row in rows:
            place = (get_place_button_rect(row)
                     if category == "machine" or item_key == "power_cable"
                     else None)
            draw_item_row(screen, row, item_key, item, quantity,
                          item_font, quantity_font, pinned_slots,
                          place, button_font)

    if count > _category_capacity(section_rect):
        start = _inventory_scroll[category] + 1
        end = min(count, _inventory_scroll[category] + len(rows))
        scroll_text = f"WHEEL  {start}-{end} / {count}"
    else:
        scroll_text = f"{count} ITEM" + ("S" if count != 1 else "")
    footer = small_font.render(scroll_text, True, MUTED_GRAY)
    screen.blit(footer, footer.get_rect(midbottom=(
        section_rect.centerx, section_rect.bottom - 5)))


def draw(screen, player_inventory, pinned_slots=()):
    """Draw a retro industrial inventory over the world; hotbar stays visible."""
    width, height = screen.get_size()
    overlay = pygame.Surface((width, height), pygame.SRCALPHA)
    overlay.fill((8, 13, 20, 182))
    screen.blit(overlay, (0, 0))

    panel, components, machines = get_inventory_layout(screen)
    _pixel_frame(screen, panel, PANEL_COLOR, BORDER_COLOR, 3)
    # Two-tone header with pixel rivets and an industrial underline.
    heading = pygame.Rect(panel.x + 5, panel.y + 5,
                          panel.width - 10, 67)
    pygame.draw.rect(screen, (24, 32, 42), heading)
    pygame.draw.line(screen, ACCENT, (panel.x + 18, panel.y + 71),
                     (panel.right - 18, panel.y + 71), 3)
    for x in (panel.x + 12, panel.right - 18):
        pygame.draw.rect(screen, (125, 145, 157), (x, panel.y + 12, 6, 6))
        pygame.draw.rect(screen, (125, 145, 157), (x, panel.bottom - 16, 6, 6))

    big = _font(32, True)
    text = big.render("INVENTORY", True, ACCENT)
    screen.blit(text, (panel.x + 27, panel.y + 19))
    helper_font = _font(13)
    keys = helper_font.render("[I] CLOSE    [1-8] HOTBAR", True, LIGHT_GRAY)
    if keys.get_width() < panel.width - text.get_width() - 80:
        screen.blit(keys, keys.get_rect(midright=(
            panel.right - 29, panel.y + 36)))

    narrow = components.width < 290
    header_font = _font(17 if narrow else 21, True)
    item_font = _font(14 if narrow else 17, True)
    qty_font = _font(12 if narrow else 14, True)
    small_font = _font(11 if narrow else 13)
    btn_font = _font(12, True)
    draw_category_section(screen, components, "Components", "component",
                          player_inventory, header_font, item_font, qty_font,
                          small_font, btn_font, pinned_slots)
    draw_category_section(screen, machines, "Machines", "machine",
                          player_inventory, header_font, item_font, qty_font,
                          small_font, btn_font, pinned_slots)

    # Show the hovered item's description in the window footer.
    hovered_info = None
    for section, category in ((components, "component"), (machines, "machine")):
        for _, _, item, row in get_category_rows(section, player_inventory, category):
            if row.collidepoint(pygame.mouse.get_pos()):
                hovered_info = item
                break
        if hovered_info:
            break
    help_text = (hovered_info.get("description", "") if hovered_info
                 else "PIN: ASSIGN TO HOTBAR    |    CLICK HOTBAR SLOT: CHOOSE DESTINATION")
    hint = _fit_text(_font(13), help_text, panel.width - 46)
    hint_surf = _font(13).render(hint, True,
                                 LIGHT_GRAY if hovered_info else MUTED_GRAY)
    screen.blit(hint_surf, (panel.x + 23, panel.bottom - 33))


# DEBUG INVENTORY MENU
# Temporary testing tools. The main game can disable these using
# ENABLE_DEBUG_INVENTORY in world_generation.py.

DEBUG_ROW_HEIGHT = 40
DEBUG_BUTTON_DELTAS = (-10, -1, 1, 10)


def new_debug_state():
    """Create per-world selection and scroll state for the developer menu."""
    return {
        "selected_item": next(iter(inventory.item_definitions), None),
        "scroll": 0,
        "message": "Select an item and adjust its quantity.",
    }


def get_debug_layout(screen):
    """Return consistent positions for rendering and click detection."""
    width, height = screen if isinstance(screen, tuple) else screen.get_size()
    panel_width = min(650, max(320, width - 24))
    panel_height = min(660, max(360, height - 24))
    panel = pygame.Rect(
        (width - panel_width) // 2,
        (height - panel_height) // 2,
        panel_width,
        panel_height,
    )
    item_area = pygame.Rect(
        panel.x + 22,
        panel.y + 89,
        panel.width - 44,
        max(40, panel.height - 250),
    )
    close = pygame.Rect(panel.right - 107, panel.y + 16, 85, 31)
    button_y = panel.bottom - 78
    button_gap = 10
    button_width = (panel.width - 44 - button_gap * 3) // 4
    buttons = [
        pygame.Rect(panel.x + 22 + index * (button_width + button_gap),
                    button_y, button_width, 43)
        for index in range(4)
    ]
    return panel, item_area, close, buttons


def get_debug_rows(screen, state):
    """Compute visible entries using the same layout for click and draw."""
    _, area, _, _ = get_debug_layout(screen)
    items = list(inventory.item_definitions.items())
    visible_count = max(1, area.height // DEBUG_ROW_HEIGHT)
    max_scroll = max(0, len(items) - visible_count)
    scroll = max(0, min(int(state.get("scroll", 0)), max_scroll))
    rows = []
    for index in range(scroll, min(len(items), scroll + visible_count)):
        item_key, info = items[index]
        row = pygame.Rect(
            area.x, area.y + (index - scroll) * DEBUG_ROW_HEIGHT,
            area.width, DEBUG_ROW_HEIGHT - 3
        )
        rows.append((item_key, info, row))
    return rows


def scroll_debug_list(screen, state, wheel_delta):
    """Scroll all defined items, including items not currently owned."""
    _, area, _, _ = get_debug_layout(screen)
    count = len(inventory.item_definitions)
    visible = max(1, area.height // DEBUG_ROW_HEIGHT)
    maximum = max(0, count - visible)
    state["scroll"] = max(0, min(maximum, state.get("scroll", 0) - wheel_delta))


def handle_debug_click(screen, position, player_inventory, state):
    """Handle debug-menu actions. Return 'close' for the close button."""
    _, _, close, buttons = get_debug_layout(screen)
    if close.collidepoint(position):
        return "close"

    for item_key, _, row in get_debug_rows(screen, state):
        if row.collidepoint(position):
            state["selected_item"] = item_key
            state["message"] = "Item selected. Use + or - to change its amount."
            return None

    selected = state.get("selected_item")
    if selected not in inventory.item_definitions:
        return None

    for button, delta in zip(buttons, DEBUG_BUTTON_DELTAS):
        if not button.collidepoint(position):
            continue

        if delta > 0:
            if player_inventory.add_item(selected, delta):
                state["message"] = f"Added {delta} {inventory.item_definitions[selected]['name']}."
        else:
            available = player_inventory.get_quantity(selected)
            remove_count = min(available, -delta)
            if remove_count == 0:
                state["message"] = "No items to remove."
            elif player_inventory.remove_item(selected, remove_count):
                state["message"] = f"Removed {remove_count} {inventory.item_definitions[selected]['name']}."
        return None
    return None


def draw_debug(screen, player_inventory, state):
    """Render the F3 inventory debugger above the current gameplay view."""
    screen_width, screen_height = screen.get_size()
    overlay = pygame.Surface((screen_width, screen_height), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 185))
    screen.blit(overlay, (0, 0))

    panel, area, close, buttons = get_debug_layout(screen)
    background = (29, 33, 39)
    border = (143, 155, 169)
    panel_inner = (45, 51, 60)
    accent = (236, 195, 84)
    text_color = (237, 237, 232)
    muted = (180, 192, 204)

    # Rectangular borders give a simple pixel-style appearance.
    pygame.draw.rect(screen, background, panel)
    pygame.draw.rect(screen, border, panel, 3)
    pygame.draw.rect(screen, (82, 95, 109), panel.inflate(-12, -12), 1)

    header_font = pygame.font.SysFont("consolas", 27, bold=True)
    item_font = pygame.font.SysFont("consolas", 18, bold=True)
    small_font = pygame.font.SysFont("consolas", 15)
    button_font = pygame.font.SysFont("consolas", 21, bold=True)

    screen.blit(header_font.render("DEBUG INVENTORY", True, accent),
                (panel.x + 22, panel.y + 18))
    screen.blit(small_font.render("F3 / ESC: close    |    Mouse wheel: scroll", True, muted),
                (panel.x + 22, panel.y + 57))

    pygame.draw.rect(screen, (21, 24, 30), area)
    pygame.draw.rect(screen, (106, 117, 130), area, 2)
    rows = get_debug_rows(screen, state)
    selected = state.get("selected_item")
    mouse_pos = pygame.mouse.get_pos()
    for item_key, info, row in rows:
        is_selected = item_key == selected
        is_hovered = row.collidepoint(mouse_pos)
        row_color = ((88, 77, 51) if is_selected
                     else (69, 78, 88) if is_hovered
                     else panel_inner)
        pygame.draw.rect(screen, row_color, row)
        if is_selected:
            pygame.draw.rect(screen, accent, row, 2)
        name_surface = item_font.render(info.get("name", item_key), True, text_color)
        screen.blit(name_surface, (row.x + 13, row.y + 8))
        count_text = item_font.render(
            f"x{player_inventory.get_quantity(item_key)}", True,
            accent if is_selected else muted,
        )
        screen.blit(count_text, count_text.get_rect(
            midright=(row.right - 13, row.centery)))

    item_info = inventory.item_definitions.get(selected, {})
    display_name = item_info.get("name", "No item")
    count = player_inventory.get_quantity(selected) if selected else 0
    info_y = area.bottom + 15
    screen.blit(item_font.render(f"{display_name}  |  Owned: {count}", True, text_color),
                (panel.x + 22, info_y))
    message = state.get("message", "")
    screen.blit(small_font.render(message[:66], True, muted),
                (panel.x + 22, info_y + 27))

    for button, delta in zip(buttons, DEBUG_BUTTON_DELTAS):
        disabled = delta < 0 and count == 0
        hover = button.collidepoint(mouse_pos)
        color = ((75, 78, 83) if disabled else
                 (91, 125, 105) if delta > 0 and hover else
                 (64, 103, 83) if delta > 0 else
                 (143, 94, 89) if hover else (107, 69, 69))
        pygame.draw.rect(screen, color, button)
        pygame.draw.rect(screen, border, button, 2)
        label = button_font.render(f"{delta:+d}", True, text_color)
        screen.blit(label, label.get_rect(center=button.center))

    pygame.draw.rect(screen, (80, 86, 97) if close.collidepoint(mouse_pos)
                     else panel_inner, close)
    pygame.draw.rect(screen, border, close, 2)
    close_label = small_font.render("CLOSE", True, text_color)
    screen.blit(close_label, close_label.get_rect(center=close.center))

# HOTBAR
# Item IDs are pinned here. Actual quantities always come from Inventory.
HOTBAR_SLOTS = 8


def normalize_hotbar_slots(saved):
    """Load pins safely, including saves made before hotbars existed."""
    result = [None] * HOTBAR_SLOTS
    if not isinstance(saved, (list, tuple)):
        return result
    seen = set()
    for index, item_key in enumerate(saved[:HOTBAR_SLOTS]):
        if (isinstance(item_key, str)
                and item_key in inventory.item_definitions
                and item_key not in seen):
            result[index] = item_key
            seen.add(item_key)
    return result


def get_hotbar_layout(screen):
    """Return eight aligned slots at the bottom of the display."""
    width, height = screen if isinstance(screen, tuple) else screen.get_size()
    gap = 6
    slot_size = min(62, max(32, (width - 32 - 7 * gap) // HOTBAR_SLOTS))
    total_width = slot_size * HOTBAR_SLOTS + 7 * gap
    start_x = (width - total_width) // 2
    start_y = height - slot_size - 12
    return [pygame.Rect(start_x + i * (slot_size + gap),
                        start_y, slot_size, slot_size)
            for i in range(HOTBAR_SLOTS)]


def hotbar_slot_at(screen, mouse_pos):
    for index, rect in enumerate(get_hotbar_layout(screen)):
        if rect.collidepoint(mouse_pos):
            return index
    return None


def draw_item_icon(screen, item_key, rect):
    """Draw a tiny blocky icon without new asset dependencies."""
    icon = pygame.Surface((24, 24), pygame.SRCALPHA)
    grey = (179, 185, 185)
    dark = (67, 78, 87)
    gold = (230, 186, 82)
    orange = (224, 133, 70)
    green = (100, 196, 122)
    blue = (103, 171, 218)
    def block(color, x, y, width, height):
        pygame.draw.rect(icon, color, (x, y, width, height))

    if item_key == "miner":
        block(gold, 10, 5, 4, 16)
        block(grey, 4, 4, 16, 4)
        block(grey, 4, 8, 4, 4)
        block(dark, 8, 11, 8, 3)
    elif item_key == "assembler":
        block(grey, 3, 5, 18, 15)
        block(dark, 6, 8, 12, 8)
        block(green, 10, 10, 4, 4)
        for x in (6, 17):
            block(gold, x, 20, 2, 3)
    elif item_key == "conveyor":
        block(dark, 2, 7, 20, 12)
        block(grey, 4, 8, 16, 10)
        for x in (6, 11, 16):
            block(gold, x, 10, 3, 5)
        block(dark, 2, 19, 20, 2)
    elif item_key == "power_pole":
        block(grey, 10, 4, 4, 17)
        block(gold, 4, 7, 16, 3)
        block(blue, 3, 5, 4, 4)
        block(blue, 17, 5, 4, 4)
        block(grey, 5, 21, 14, 2)
    elif item_key == "wind_turbine":
        block(grey, 11, 11, 3, 12)
        block(blue, 3, 9, 18, 4)
        block(blue, 10, 2, 4, 18)
        block(gold, 10, 9, 5, 5)
    elif item_key == "power_cable":
        block(gold, 1, 15, 6, 3)
        block(orange, 6, 9, 4, 9)
        block(orange, 9, 9, 7, 3)
        block(orange, 14, 5, 4, 7)
        block(gold, 17, 5, 6, 3)
    elif item_key == "copper_wire":
        block(orange, 3, 6, 4, 12)
        block(orange, 7, 6, 10, 3)
        block(orange, 14, 9, 3, 9)
        block(gold, 17, 15, 5, 4)
    elif item_key == "resistor":
        block(grey, 1, 11, 22, 3)
        block(orange, 6, 7, 12, 11)
        block(gold, 9, 7, 2, 11)
        block(dark, 14, 7, 2, 11)
    elif item_key == "circuit_board":
        block(green, 3, 3, 18, 18)
        block(dark, 6, 6, 8, 8)
        block(gold, 17, 6, 2, 10)
        block(gold, 7, 17, 10, 2)
    else:
        block(grey, 5, 5, 14, 14)

    scaled = pygame.transform.scale(icon, (max(1, rect.width), max(1, rect.height)))
    screen.blit(scaled, rect.topleft)


def draw_hotbar(screen, player_inventory, slots, selected=0, target=None):
    """Show pinned items and their current inventory quantities."""
    slots = normalize_hotbar_slots(slots)
    rects = get_hotbar_layout(screen)
    mouse_pos = pygame.mouse.get_pos()
    font_number = pygame.font.SysFont("consolas", 14, bold=True)
    font_quantity = pygame.font.SysFont("consolas", 15, bold=True)
    font_label = pygame.font.SysFont("consolas", 16, bold=True)
    hovered = hotbar_slot_at(screen, mouse_pos)

    for index, rect in enumerate(rects):
        active = index == selected
        aimed = index == target
        background = ((70, 78, 84) if active else
                      (56, 65, 74) if index == hovered else
                      (36, 42, 50))
        pygame.draw.rect(screen, (17, 20, 23), rect.inflate(6, 6))
        pygame.draw.rect(screen, background, rect)
        pygame.draw.rect(screen, (233, 187, 69) if active else
                         (109, 192, 211) if aimed else (139, 149, 157),
                         rect, 3 if active or aimed else 2)
        screen.blit(font_number.render(str(index + 1), True, (206, 216, 221)),
                    (rect.x + 5, rect.y + 3))
        item_key = slots[index]
        if item_key is not None:
            size = max(14, round(rect.width * 0.52))
            draw_item_icon(screen, item_key, pygame.Rect(
                rect.centerx - size // 2, rect.centery - size // 2 + 1,
                size, size))
            count = player_inventory.get_quantity(item_key)
            amount = font_quantity.render(str(count), True,
                                           (250, 221, 135) if count else (240, 115, 105))
            screen.blit(amount, amount.get_rect(
                bottomright=(rect.right - 4, rect.bottom - 3)))

    if hovered is not None and slots[hovered] is not None:
        name = inventory.item_definitions[slots[hovered]]["name"]
        label = font_label.render(name, True, (246, 245, 231))
        label_rect = label.get_rect(midbottom=(rects[hovered].centerx,
                                               rects[hovered].top - 9))
        bg = label_rect.inflate(16, 9)
        pygame.draw.rect(screen, (29, 34, 40), bg)
        pygame.draw.rect(screen, (130, 138, 147), bg, 1)
        screen.blit(label, label_rect)

