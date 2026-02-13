"""Shared layout role keywords for template discovery.

Used by both init_project.py (returns layout names as strings for state.json)
and compile_deck.py (returns live layout objects for runtime use).
"""

ROLE_KEYWORDS: dict[str, list[str]] = {
    "cover": ["探索", "智能", "创新", "攀登"],
    "section": ["章节"],
    "content": ["标题和内容", "Title and Content"],
    "blank": ["空白", "Blank"],
    "title_only": ["仅标题", "Title Only"],
    "ending": ["结束", "End Page", "Ending", "Thank You"],
}

# Roles that can have multiple layouts (list), vs single layout (scalar)
MULTI_LAYOUT_ROLES = frozenset({"cover", "section"})
