"""Flight spec data, copied verbatim from the owner's plan (Website-plan-and-copy.md).

Data only. Both the static and the browser tests import this, so the copy lives in one place.
Curly apostrophes, arrows and the middle dot are intentional: the spec asks for them verbatim.
"""

ORIGIN = 'https://theblackbirdfield.com'
SUFFIX = ' · The Black Bird Field'
HOME_TITLE = 'The Black Bird Field · Mozare'
ZW = '‌'  # zero-width non-joiner (half-space) used in Persian

# slug, title, kicker number, form (as the spec writes it), intro, live URL, image description (alt), description
WORKS = [
    dict(slug='the-black-bird', title='The Black Bird', num='01', form='HYPERGRAPH RESEARCH POEM',
         intro='A black bird appears beside a body. Follow a name or an object into the network of sources that gathers around them.',
         live='https://poem.theblackbirdfield.com/',
         alt='A network of names and objects beside a reading pane on a black screen.',
         desc='A black bird appears beside a body. Follow a name or an object into the network of sources that gathers around them.'),
    dict(slug='winter-road', title='Winter Road', num='02', form='DIGITAL HAIGA SPACE',
         intro='Nine English haiku inhabit a dark field. Move toward one poem and another begins to surface.',
         live='https://mozareeduge.github.io/winter-road/',
         alt='Scattered lines of haiku emerge against a dark background.',
         desc='Nine English haiku inhabit a dark field. Move toward one poem and another begins to surface.'),
    dict(slug='unhappy-scenario', title='Unhappy Scenario', num='03', form='INTERNET BLACKOUT POEM',
         intro='Software calls the route away from success an unhappy scenario. Here the reader waits for a connection to return.',
         live='https://unhappy.theblackbirdfield.com/',
         alt='The poem pauses while the connection tries to return.',
         desc='Software calls the route away from success an unhappy scenario. Here the reader waits for a connection to return.'),
    dict(slug='grave-machine', title='Grave-Machine', num='04', form='BILINGUAL GENERATIVE E-POEM',
         intro='Burial and paperwork share a screen. A quieter record follows the poem as it takes shape in two languages.',
         live='https://theblackbirdfield.com/works/grave-machine/run/',
         alt='The Grave-Machine screen: a small runtime record in the left column and four generated lines in English in the right, beginning “bodies remain.”',
         desc='Burial and paperwork share a screen. A quieter record follows the poem as it takes shape in two languages.'),
    dict(slug='taroko-remixer', title='Taroko Remixer', num='05', form='PROCEDURAL POETRY TOOL',
         intro='Change the word lists in a procedural poem. Watch a new landscape form inside the structure of Taroko Gorge.',
         live='https://taroko-remixer.theblackbirdfield.com/',
         alt='An editor for the word lists and rules of a generative poem.',
         desc='Change the word lists in a procedural poem. Watch a new landscape form inside the structure of Taroko Gorge.'),
    dict(slug='hamlet-pop-upper', title='Hamlet Pop-Upper', num='06', form='BROWSER ADAPTATION',
         intro='Father is dead before the first question appears. Each choice changes when the next window opens.',
         live='https://hamlet-popupper.theblackbirdfield.com/',
         alt='A question from Hamlet appears in a browser window.',
         desc='Father is dead before the first question appears. Each choice changes when the next window opens.'),
    dict(slug='power-outage', title='Power Outage', num='07', form='SELF-DRAWING CONCRETE POEM',
         intro='A handwritten sheet draws itself in the dark. Touch a word to send the drawing along another branch.',
         live='https://mozareeduge.github.io/outage/',
         alt='Branches of a handwritten Persian poem spread across the dark sheet.',
         desc='A handwritten sheet draws itself in the dark. Touch a word to send the drawing along another branch.'),
    dict(slug='deadsearch', title='DeadSearch', num='08', form='RELATIONAL SCULPTURE',
         intro='A public grave search in Tehran gives this work its name. Follow the relations that gather around a burial record.',
         live='https://mozareeduge.github.io/deadsearch/',
         alt='The DeadSearch screen: a diagram of boxes labelled in English and Persian and joined by arrows, with BURIAL near the centre.',
         desc='A public grave search in Tehran gives this work its name. Follow the relations that gather around a burial record.'),
]
for _i, _w in enumerate(WORKS):
    _w['route'] = f"/works/{_w['slug']}/"
    # footer: "← Works" on the left, the next work (or the field after the last one) on the right
    _w['next'] = (WORKS[_i + 1]['title'], f"/works/{WORKS[_i + 1]['slug']}/") if _i + 1 < len(WORKS) else ('Field', '/')

    _w['enter'] = 'Open the remixer' if _w['slug'] == 'taroko-remixer' else 'Enter the work'

WORK_SLUGS = [w['slug'] for w in WORKS]

WRITING = '/writing/ten-research-poems/'
RESEARCH = '/research/taroko-gorge-ecosystem/'

# The 15 canonical routes, in sitemap order
CANONICAL = ['/', '/works/', *[w['route'] for w in WORKS], '/practice/', '/about/', '/contact/', RESEARCH, WRITING]

# Pages whose "current section" is something other than themselves
CURRENT = {'/': None, '/works/': 'Works', '/practice/': 'Practice', '/about/': 'About', '/contact/': 'Contact',
           WRITING: 'Writing', RESEARCH: 'Research'}
for _w in WORKS:
    CURRENT[_w['route']] = 'Works'

NAV = [('Works', '/works/'), ('Writing', WRITING), ('Research', RESEARCH), ('Practice', '/practice/'),
       ('About', '/about/'), ('Contact', '/contact/')]

# Browser title and meta description of every canonical route
TITLES = {'/': HOME_TITLE, '/works/': 'Works' + SUFFIX, '/practice/': 'Practice' + SUFFIX, '/about/': 'About' + SUFFIX,
          '/contact/': 'Contact' + SUFFIX, WRITING: 'Ten Research Poems' + SUFFIX, RESEARCH: 'Taroko Gorge Ecosystem' + SUFFIX}
for _w in WORKS:
    TITLES[_w['route']] = _w['title'] + SUFFIX

DESCRIPTIONS = {
    '/': 'Explore writing, digital artworks and research by Mohammad Zare, who writes as Mozare.',
    '/works/': 'Choose a work by Mozare, from a handwritten poem that draws itself to a grave search in Tehran.',
    '/practice/': 'How a source becomes part of a poem in Ten Research Poems and The Black Bird.',
    '/about/': 'Meet Mohammad Zare, the Iranian poet and researcher who writes as Mozare.',
    '/contact/': 'Contact Mozare about readings, exhibitions, publications, collaborations or research.',
    RESEARCH: 'How writers remade Nick Montfort’s Taroko Gorge, and what the surviving archive can tell us about their choices.',
    WRITING: 'Read ten research poems by Mohammad Zare in Persian, with sources and an introductory note in English.',
}
for _w in WORKS:
    DESCRIPTIONS[_w['route']] = _w['desc']

HOME_MARKS = [('The Black Bird', '/works/the-black-bird/'), ('Power Outage', '/works/power-outage/'),
              ('Ten Research Poems', WRITING), ('Taroko Gorge Ecosystem', RESEARCH)]

# Persian copy (half-spaces are real U+200C characters)
GLASS_FROG_FA = f'قورباغه{ZW}ی شیشه{ZW}ای'
CONTENTS_FA = [
    GLASS_FROG_FA,
    f'جمجمه{ZW}ی فیل',
    'سرجوخه وُیتک؛ خون و عسل',
    'چند تابلو از کلاغ و تاریکی',
    'پزشکی قانونی',
    'چنبره',
    'هستیِ مشعشع',
    'زهدان',
    'اشاره',
    'میدانی خالی',
]
READING_FA = [
    f'قورباغه{ZW}های شیشه{ZW}ای هنگام استراحت نزدیک به ۸۹٪ از گلبول{ZW}های قرمز خون را از گردش خارج و در کبد انبار می{ZW}کنند تا شفافیت بدنشان دو تا سه برابر شود.',
    'اگر نور از من عبور کند',
    'امشب هم باقی خواهم ماند',
]
CONTENTS_INTRO = 'A glass frog, an elephant’s skull, an empty field. Each poem begins with a question about what might connect one thing to another.'
CITATION = dict(kicker='01 / SCIENCE · DEC 2022',
                title='Glassfrogs Conceal Blood in Their Liver to Maintain Transparency',
                authors='Carlos Taboada et al.', volume='378, 1315–1320',
                doi='https://doi.org/10.1126/science.abl6620')

PRACTICE = dict(kicker='PRACTICE / 01', h1='Research can return',
                body='A source grows too charged for a footnote.')
# the rest of the former Practice body now sits with its worked example
PRACTICE_EXAMPLES = {
    'research': ['Source', 'Line', 'In Ten Research Poems it sits beside a poem, separated by a red line. In The Black Bird, the reader can follow it out of the scene and back again.'],
    'generation': ['Rule', 'Output', '{pluralMass} {arrival:base}.', 'bodies remain.'],
    'interface': ['Notice', 'Consequence', 'Reconnecting…', 'Upload failed', 'Sending the message failed', 'Connection attempt failed'],
}
ABOUT = dict(kicker='ABOUT', h1='Mozare', byline='Mohammad Zare · poet and researcher',
             body='His work brings dramatic literature into the browser, where a reader’s actions can change the course of a poem.')
CONTACT = dict(kicker='CONTACT', h1='Write to Mozare',
               body='For a reading, exhibition or publication, please include the title of the work, the venue and any dates you have in mind. Questions about the research are welcome.',
               email='mozare1997@gmail.com', github='https://github.com/mozareeduge', linkedin='https://www.linkedin.com/in/mozare/')

HOME = dict(h1='The Black Bird Field', tagline='Writing, digital artworks, and research by Mozare.',
            select='Featured works, writing and research', all_works='Explore the field of works',
            title_list='All 8 works by title')
WORKS_PAGE = dict(h1='Works', index_label='All 8 works by title', index_control='Index')
PAUSE, RESUME = 'Pause motion', 'Resume motion'

RESEARCH_INTRO = dict(kicker='RESEARCH / V2.0.0',
                      body='In 2009 Nick Montfort published a short program that writes an endless nature poem. Other writers copied the page and changed its word lists. How does a procedure move into another language?')
ARCHIVE_NOTE = dict(kicker='ARCHIVE / HOSTING', heading='Whose index?',
                    body='Of 55 downloaded pages, 47 sit on Montfort’s site. The collection tells us as much about what he chose to host and link as it does about how other writers remixed the poem.')
METHOD = dict(heading='What counts as a work?',
              body1='A poem can live at two addresses. J. R. Carpenter’s GORGE appears twice in the archive and counts once. Change the word lists in the same program and a different poem begins.',
              body2='Two entries are collections. The public tables describe the word lists by name, size and hash. The words stay with their authors.',
              repo='https://github.com/mozareeduge/Taroko-Gorge-Ecosystem')

MISSING = dict(kicker='404 / THE BLACK BIRD FIELD', h1a='The page', h1b='is missing.',
               body='This address may have changed. Look for the title in Works or return to the field.')

# Legacy flat stubs -> canonical page they must point to
LEGACY_STUBS = {
    'works.html': '/works/', 'black-bird.html': '/works/the-black-bird/', 'winter-road.html': '/works/winter-road/',
    'unhappy-scenario.html': '/works/unhappy-scenario/', 'grave-machine.html': '/works/grave-machine/',
    'taroke-remixer.html': '/works/taroko-remixer/', 'works/taroke-remixer/index.html': '/works/taroko-remixer/',
    'practice.html': '/practice/', 'about.html': '/about/', 'contact.html': '/contact/',
}
REDIRECT_STUBS = {'writing/index.html': WRITING, 'research/index.html': RESEARCH}

CONTRAST = dict(paper='#F3F0E7', ink='#1B1C17', red='#A63320', dark_ink='#F6F2E7', dark_red='#FF9175',
                work_papers=['#11110F', '#14191C', '#F0DFCF', '#201F24', '#EFF1D5', '#E5DCC9', '#1F2024', '#E4E8E8'],
                dark_works=[1, 2, 4, 7])
