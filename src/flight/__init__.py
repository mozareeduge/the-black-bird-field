"""Flight: the templates of theblackbirdfield.com (see docs/FLIGHT_REDESIGN.md, docs/DESIGN_SYSTEM.md).

Import as top-level modules from src/ (src is on sys.path when build.py runs): `from flight import base, pages`.

    base     document shell, header + mobile menu, footer navigation, links, titles, JSON-LD, screen()
    art      the nine red etchings (aria-hidden inline SVG)
    pages    Practice, About, Contact, Missing page (404), redirect stub
    field    Home and the Works index
    work     the eight work pages
    reading  Writing (Ten Research Poems) and Research (Taroko Gorge Ecosystem) pages around the frozen edition/study

Each render_* function returns (output_path_under_dist, full_html_string).
"""
